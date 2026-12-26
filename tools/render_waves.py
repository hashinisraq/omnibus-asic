"""Render a pin waveform for every supported protocol from the golden model.

Each picture is recorded from the model test (or example) that verifies the protocol: the
model is the one the RTL is checked against every clock, so these are the chip's pin
levels, clock by clock, in that test. Writes docs/images/waves/*.svg and docs/waveforms.md.

    python3 tools/render_waves.py

Pin levels: ui pins as driven by the test, uo pins as driven by the chip, uio pins as driven
by the chip while its output enable is on, otherwise the level the test (device model) puts
on the line, so open-drain buses show the wired-AND level.
"""
import contextlib
import io
import os
import runpy
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "model"))
import sim  # noqa: E402

OUT_DIR = os.path.join(ROOT, "docs", "images", "waves")
F_CLK = 30e6

PIN_NAMES = ["ui3", "ui4", "ui5", "ui6", "ui7", "uo0", "uo1", "uo2", "uo3", "uo4", "uo5", "uo6",
             "uio0", "uio1", "uio2", "uio3", "uio4", "uio5", "uio6", "uio7"]

# protocol, programs, source (test module:function or example path), chip index,
# {pin: signal name}, max cycles shown (None: whole activity)
ROWS = [
    ("UART TX 8N1", "uart_tx.asm", "test_model:test_uart_tx", 0, {5: 'TX'}, None),
    ("UART RX 8N1", "uart_rx.asm", "test_model:test_uart_rx", 0, {0: 'RX'}, None),
    ("UART 8E1 / 8O1 TX + RX", "uart_tx_parity.asm, uart_rx_parity.asm", "test_model:test_uart_parity_tx_rx", 0, {5: 'TX', 0: 'RX (looped)'}, None),
    ("UART + RS-485 driver enable", "uart_tx_rs485.asm", "test_model:test_uart_rs485_direction", 0, {5: 'TX', 6: 'DE'}, None),
    ("SPI controller mode 0, streaming", "spi_mode0.asm", "test_model:test_spi_mode0_loopback", 0, {6: 'SCK', 7: 'MOSI', 0: 'MISO'}, None),
    ("SPI controller mode 0 + CS", "spi_mode0_cs.asm", "test_model:test_spi_modes_with_cs", 0, {6: 'SCK', 7: 'MOSI', 8: 'CS', 0: 'MISO'}, None),
    ("SPI controller mode 1 + CS", "spi_mode1_cs.asm", "test_model:test_spi_modes_with_cs", 1, {6: 'SCK', 7: 'MOSI', 8: 'CS', 0: 'MISO'}, None),
    ("SPI controller mode 2 + CS", "spi_mode2_cs.asm", "test_model:test_spi_modes_with_cs", 2, {6: 'SCK', 7: 'MOSI', 8: 'CS', 0: 'MISO'}, None),
    ("SPI controller mode 3 + CS", "spi_mode3_cs.asm", "test_model:test_spi_modes_with_cs", 3, {6: 'SCK', 7: 'MOSI', 8: 'CS', 0: 'MISO'}, None),
    ("SPI target", "spi_target.asm", "test_model:test_spi_target", 0, {0: 'MOSI', 1: 'SCK', 2: 'CS_N', 5: 'MISO'}, None),
    ("SPI 3-wire, half duplex, with CS", "spi_3wire.asm", "test_batch_c:test_spi_3wire_write_and_read", 0, {6: 'SCK', 7: 'CS', 12: 'SDIO'}, 4000),
    ("I2C controller (write, then read with repeated START)", "i2c_controller.asm", "test_model:test_i2c_write_then_read", 0, {12: 'SDA', 13: 'SCL'}, None),
    ("SMBus with hardware PEC", "i2c_controller_pec.asm", "test_model:test_smbus_pec", 0, {12: 'SDA', 13: 'SCL'}, None),
    ("I2C target", "i2c_target.asm", "test_model:test_i2c_target", 0, {12: 'SDA', 13: 'SCL'}, None),
    ("SWD (ARM debug)", "bidir_shift.asm", "test_model:test_swd", 0, {6: 'SWCLK', 13: 'SWDIO'}, None),
    ("MDIO (Ethernet PHY)", "bidir_shift.asm", "test_model:test_mdio", 0, {6: 'MDC', 13: 'MDIO'}, None),
    ("JTAG (IDCODE read)", "jtag.asm", "test_model:test_jtag_idcode", 0, {6: 'TCK', 7: 'TDI', 8: 'TMS', 0: 'TDO'}, None),
    ("1-Wire (reset, presence, READ ROM)", "onewire.asm", "test_model:test_onewire_read_rom", 0, {12: 'DQ'}, None),
    ("PS/2 device to host", "ps2_rx.asm", "test_model:test_ps2_rx", 0, {0: 'DATA', 1: 'CLK'}, None),
    ("PS/2 host to device", "ps2_tx.asm", "test_batch_c:test_ps2_host_to_device", 0, {12: 'DATA', 13: 'CLK'}, None),
    ("NEC infrared TX + pulse capture RX", "ir_tx.asm, pulse_capture.asm", "test_model:test_nec_ir_loopback", 0, {5: 'IR TX', 0: 'IR RX'}, None),
    ("RC-5 infrared", "ir_tx.asm, pulse_capture.asm", "test_model:test_rc5_on_ir_tx", 0, {5: 'IR TX', 0: 'IR RX'}, None),
    ("Manchester TX + RX", "manchester_tx.asm, manchester_rx.asm", "test_model:test_manchester_loopback", 0, {5: 'TX', 0: 'RX (looped)'}, None),
    ("Manchester TX by the line coder (f_clk / 2)", "manchester_tx_lc.asm", "test_model:test_manchester_lc_tx", 0, {5: 'TX', 0: 'RX (looped)'}, None),
    ("WS2812 / NeoPixel", "ws2812.asm", "test_model:test_ws2812", 0, {6: 'DOUT'}, None),
    ("USB low speed TX", "usb_ls_tx.asm", "test_model:test_usb_ls_tx", 0, {5: 'D+', 6: 'D-'}, None),
    ("USB low speed TX (line coder) + RX", "usb_ls_tx_lc.asm, usb_ls_rx.asm", "test_model:test_usb_lc_tx_and_rx", 0, {5: 'D+', 6: 'D-', 0: 'D+ (RX)'}, None),
    ("CAN 2.0 TX with ACK + bus monitor", "can_tx.asm, can_rx.asm", "test_model:test_can_tx_ack_and_monitor", 0, {5: 'TXD', 0: 'RXD (bus)'}, None),
    ("CAN monitor with hardware destuffing", "can_rx_lc.asm", "test_model:test_can_rx_destuffed", 0, {5: 'TXD', 0: 'RXD (bus)'}, None),
    ("HDLC / SDLC TX + RX", "hdlc_tx.asm, hdlc_rx.asm", "test_model:test_hdlc_tx_rx", 0, {5: 'TXD', 0: 'RXD (looped)'}, None),
    ("DMX512-A TX", "dmx512_tx.asm", "test_model:test_dmx512", 0, {5: 'TX'}, None),
    ("DMX512-A RX", "dmx512_rx.asm", "test_batch_c:test_dmx512_rx_reference_wave", 0, {0: 'RX'}, None),
    ("LIN 2.x master", "lin_master.asm", "test_model:test_lin_master", 0, {5: 'LIN TX'}, None),
    ("MIDI (UART at 31,250 baud)", "uart_tx.asm", "test_model:test_midi_on_uart_tx", 0, {5: 'MIDI OUT'}, None),
    ("Modbus RTU (CRC-16 by the engine)", "modbus_rtu_tx.asm", "test_model:test_modbus_rtu_crc_appended", 0, {5: 'TX'}, None),
    ("Wiegand 26 TX", "wiegand_tx.asm", "test_model:test_wiegand26", 0, {5: 'D0', 6: 'D1'}, None),
    ("Wiegand RX (timestamped bits)", "wiegand_rx.asm", "test_batch_c:test_wiegand_rx_reference_wave", 0, {0: 'D0', 1: 'D1'}, None),
    ("DALI forward frame", "dali_tx.asm", "test_model:test_dali_forward_frame", 0, {5: 'DALI TX'}, None),
    ("I2S stereo TX", "i2s_tx.asm", "test_model:test_i2s_stereo", 0, {5: 'SD', 6: 'BCLK', 7: 'WS'}, None),
    ("I2S RX (loopback from I2S TX)", "i2s_tx.asm, i2s_rx.asm", "test_batch_c:test_i2s_tx_to_rx_loopback", 0, {5: 'SD', 6: 'BCLK', 7: 'WS'}, None),
    ("Quadrature encoder", "quadrature.asm", "test_model:test_quadrature_decoder", 0, {0: 'A', 1: 'B'}, None),
    ("PWM / servo", "pwm.asm", "test_model:test_pwm_servo", 0, {5: 'PWM'}, None),
    ("DShot600", "dshot.asm", "test_model:test_dshot600", 0, {5: 'DSHOT'}, None),
    ("Microwire (93C46 EEPROM)", "microwire.asm", "test_model:test_microwire_93c46", 0, {6: 'SK', 7: 'SI', 8: 'CS', 0: 'SO'}, None),
    ("Biphase-mark code TX + RX", "bmc_tx.asm, bmc_rx.asm", "test_batch_c:test_bmc_loopback", 0, {5: 'BMC'}, None),
    ("UART 9-bit multidrop TX + RX", "uart9_tx.asm, uart9_rx.asm", "test_batch_c:test_uart9_tx_to_rx_loopback", 0, {5: 'TX'}, None),
    ("GPIO expander: 74HC595 + 74HC165 chains", "shift_io.asm", "test_batch_c:test_shift_io_595_165_chains", 0, {5: 'SCK', 6: 'DS (595)', 7: 'PL (165)', 8: 'RCLK (595)', 0: 'Q7 (165)'}, None),
    ("Logic analyzer (captures a UART frame from another engine)", "logic_analyzer.asm", "examples/05_logic_analyzer.py", 0, {5: 'UART TX'}, None),
]


class Recorder:
    def __init__(self):
        self.chips = []

    def install(self):
        rec = self
        orig = sim.Chip.step

        def step(chip, ui_in=0, uio_in=0, commit=True):
            out = orig(chip, ui_in, uio_in, commit)
            if not hasattr(chip, "_trace"):
                chip._trace = []
                rec.chips.append(chip)
            uo, uio_out, uio_oe = out
            uio = (uio_out & uio_oe) | (uio_in & ~uio_oe & 0xFF)
            chip._trace.append(((ui_in >> 3) & 0x1F) | (uo & 0x7F) << 5 | uio << 12)
            return out
        sim.Chip.step = step
        self.orig = orig

    def remove(self):
        sim.Chip.step = self.orig


def run_source(src):
    rec = Recorder()
    rec.install()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            if src.endswith(".py"):
                sys.path.insert(0, os.path.dirname(os.path.join(ROOT, src)))
                runpy.run_path(os.path.join(ROOT, src), run_name="__main__")
            else:
                mod, fn = src.split(":")
                m = __import__(mod)
                getattr(m, fn)()
    finally:
        rec.remove()
    return [c._trace for c in rec.chips]


def active_span(tr, pins):
    first, last = None, None
    for i in range(1, len(tr)):
        if (tr[i] ^ tr[i - 1]) & pins:
            first = i if first is None else first
            last = i
    return first, last


def svg(title, trace, names, limit):
    toggling = 0
    for i in range(1, len(trace)):
        toggling |= trace[i] ^ trace[i - 1]
    pins = [p for p in range(20) if toggling >> p & 1]
    first, last = active_span(trace, toggling)
    if first is None:
        return None, 0
    a = max(0, first - max(10, (last - first) // 40))
    b = min(len(trace), last + max(10, (last - first) // 40) + 1)
    if limit and b - a > limit:
        b = a + limit
    seg = trace[a:b]
    n = len(seg)
    W, left, lane, hi = 1100, 92, 34, 20
    H = 30 + lane * len(pins) + 26
    sx = (W - left - 12) / n
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
           f'<text x="12" y="20" font-size="14" font-weight="bold" fill="#1f2328">{esc(title)}</text>']
    for j, p in enumerate(pins):
        y0 = 30 + j * lane
        yh, yl = y0 + 6, y0 + 6 + hi
        label = names.get(p, PIN_NAMES[p])
        sub = PIN_NAMES[p] if p in names else ""
        out.append(f'<text x="12" y="{y0 + 18}" font-size="12" fill="#1f2328">{esc(label)}</text>')
        if sub:
            out.append(f'<text x="12" y="{y0 + 30}" font-size="9" fill="#656d76">{sub}</text>')
        out.append(f'<line x1="{left}" y1="{y0 + lane - 2}" x2="{W - 12}" y2="{y0 + lane - 2}" '
                   'stroke="#eaeef2" stroke-width="1"/>')
        pts, prev = [], None
        for i, v in enumerate(seg):
            bit = v >> p & 1
            x = left + i * sx
            y = yh if bit else yl
            if prev is None:
                pts.append(f"{x:.1f},{y}")
            elif bit != prev:
                pts.append(f"{x:.1f},{yh if prev else yl}")
                pts.append(f"{x:.1f},{y}")
            prev = bit
        pts.append(f"{left + n * sx:.1f},{yh if prev else yl}")
        color = "#0969da" if p >= 5 and p < 12 else ("#8250df" if p >= 12 else "#1a7f37")
        out.append(f'<polyline fill="none" stroke="{color}" stroke-width="1.4" points="{" ".join(pts)}"/>')
    yt = 30 + lane * len(pins) + 14
    t_us = n / F_CLK * 1e6
    out.append(f'<text x="{left}" y="{yt}" font-size="10" fill="#656d76">cycle {a}</text>')
    out.append(f'<text x="{W - 12}" y="{yt}" font-size="10" fill="#656d76" text-anchor="end">'
               f'cycle {b}  ({n:,} clocks = {fmt_t(t_us)} at 30 MHz)</text>')
    out.append("</svg>")
    return "\n".join(out), n


def fmt_t(us):
    return f"{us / 1000:.2f} ms" if us >= 1000 else f"{us:.1f} us"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def slug(s):
    return "".join(c if c.isalnum() else "_" for c in s.lower()).strip("_").replace("__", "_")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cache = {}
    md = ["# Protocol waveforms", "",
          "One picture per supported protocol, recorded clock by clock from the golden model in the",
          "test that verifies it (the model the RTL is checked against every clock). Green: inputs",
          "(`ui`), blue: outputs (`uo`), purple: bidirectional (`uio`; while the chip does not drive",
          "a line it shows the level the device model puts there, so open-drain buses show the bus).",
          "Only pins that change are drawn. Regenerate with `python3 tools/render_waves.py`.", ""]
    done = []
    for title, progs, src, idx, names, limit in ROWS:
        if src not in cache:
            cache[src] = run_source(src)
        traces = [t for t in cache[src] if len(t) > 1]
        if idx >= len(traces):
            print("no trace", title)
            continue
        body, n = svg(title, traces[idx], names, limit)
        if body is None:
            print("no pin activity", title)
            continue
        fn = slug(title) + ".svg"
        with open(os.path.join(OUT_DIR, fn), "w") as f:
            f.write(body + "\n")
        test = src.split(":")[-1]
        md += [f"## {title}", "", f"Program: {', '.join('`' + p.strip() + '`' for p in progs.split(','))}. "
               f"Recorded from `{test}`.", "", f"![{title}](images/waves/{fn})", ""]
        print(f"{n:9d}  {title}")
        done.append(title)
    head = md.index("## " + done[0]) if done else len(md)
    md[head:head] = [f"- [{t}](#{anchor(t)})" for t in done] + [""]
    md += ["CRC-8/16 streaming (`crc_stream.asm`) has no pin activity: it computes a CRC over FIFO",
           "data inside the engine, so it has no waveform.", ""]
    with open(os.path.join(ROOT, "docs", "waveforms.md"), "w") as f:
        f.write("\n".join(md))


def anchor(title):
    """GitHub heading anchor: lower case, punctuation dropped, spaces to hyphens."""
    return "".join(c for c in title.lower() if c.isalnum() or c in " -_").replace(" ", "-")


if __name__ == "__main__":
    main()
