"""GTKWave screenshots of the RTL: one per protocol test of the lockstep suite.

For each test: run the cocotb lockstep test on the RTL (pe_core with its engines, Icarus) with
WAVES=1, which dumps the RTL signals to an FST file; write a GTKWave save file that shows the
pins the test toggles, under their protocol names; open it in GTKWave and take a screenshot.

    python3 tools/gtkwave_shots.py                 # all tests (needs iverilog, cocotb, gtkwave,
                                                   # Xvfb and ImageMagick `import` for the shots)
    python3 tools/gtkwave_shots.py --no-shots      # only the FST and .gtkw files, then open
                                                   # them yourself: cd build/gtkwave && gtkwave <test>.gtkw

Output: build/gtkwave/<test>.fst and .gtkw (not committed), docs/images/gtkwave/<test>.png.
"""
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build", "gtkwave")
SHOTS = os.path.join(ROOT, "docs", "images", "gtkwave")

# test, title, {pin: name}; pins 0-4 = ui3-ui7, 5-11 = uo0-uo6, 12-19 = uio0-uio7
TESTS = [
    ("test_uart_tx", "UART TX 8N1", {5: "TX"}),
    ("test_uart_rx", "UART RX 8N1", {0: "RX"}),
    ("test_uart_parity_and_rs485", "UART 8E1 / 8O1 and RS-485 driver enable", {5: "TX", 6: "DE"}),
    ("test_spi_mode0_loopback", "SPI controller mode 0, loopback", {6: "SCK", 7: "MOSI", 0: "MISO"}),
    ("test_spi_modes_with_cs", "SPI controller modes 0-3 with CS", {6: "SCK", 7: "MOSI", 8: "CS", 0: "MISO"}),
    ("test_spi_target", "SPI target", {0: "MOSI", 1: "SCK", 2: "CS_N", 5: "MISO"}),
    ("test_i2c_controller", "I2C controller", {12: "SDA", 13: "SCL"}),
    ("test_smbus_pec", "SMBus with hardware PEC", {12: "SDA", 13: "SCL"}),
    ("test_i2c_target", "I2C target", {12: "SDA", 13: "SCL"}),
    ("test_jtag_idcode", "JTAG IDCODE read", {6: "TCK", 7: "TDI", 8: "TMS", 0: "TDO"}),
    ("test_swd", "SWD", {6: "SWCLK", 13: "SWDIO"}),
    ("test_mdio", "MDIO", {6: "MDC", 13: "MDIO"}),
    ("test_onewire_read_rom", "1-Wire READ ROM", {12: "DQ"}),
    ("test_ps2_rx", "PS/2 device to host", {0: "DATA", 1: "CLK"}),
    ("test_nec_ir_loopback", "NEC infrared TX and capture", {5: "IR TX", 0: "IR RX"}),
    ("test_manchester_loopback", "Manchester TX and RX", {5: "TX", 0: "RX"}),
    ("test_ws2812", "WS2812", {6: "DOUT"}),
    ("test_usb_ls_tx", "USB low speed TX", {5: "D+", 6: "D-"}),
    ("test_can", "CAN TX, ACK, arbitration, monitor", {5: "TXD", 0: "RXD"}),
    ("test_linecode_usb_hdlc_manchester", "Line coder: USB, HDLC, Manchester", {}),
    ("test_linecode_can_tx_stuff", "Line coder: CAN TX bit stuffing", {5: "TXD"}),
    ("test_linecode_can_destuff", "Line coder: CAN RX destuffing", {}),
    ("test_concurrent_uart_and_i2c", "UART and I2C on two engines at once", {5: "UART TX", 12: "SDA", 13: "SCL"}),
    ("test_phase3_protocols", "DMX512, LIN, Modbus, Wiegand, DALI, I2S, quadrature, PWM, DShot, microwire", {}),
    ("test_batch_c_protocols", "Batch C: BMC, I2S RX, UART 9-bit, PS/2 TX, SPI 3-wire, DMX RX, 595/165, Wiegand RX", {}),
]
PIN = (["ui%d" % (3 + k) for k in range(5)] + ["uo%d" % k for k in range(7)]
       + ["uio%d" % k for k in range(8)])


def run_test(test):
    fst = os.path.join(BUILD, "omnibus", test + ".fst")
    os.makedirs(os.path.dirname(fst), exist_ok=True)
    sb = os.path.join(BUILD, "sim_" + test)
    shutil.rmtree(sb, ignore_errors=True)
    p = subprocess.run(["make", "-s", "N=3", "WAVES=1", "SIM_BUILD=" + sb, "TESTCASE=" + test,
                        "SRC_DIR=" + os.path.join(ROOT, "src"),
                        "COCOTB_RESULTS_FILE=" + os.path.join(sb, "results.xml")],
                       cwd=os.path.join(ROOT, "verif"), capture_output=True, text=True,
                       env=dict(os.environ, PWD=os.path.join(ROOT, "verif")))
    m = re.search(r"TESTS=(\d+) PASS=(\d+) FAIL=(\d+)", p.stdout + p.stderr)
    # Display only: the dump's top scope (the simulated top, pe_core) is named "omnibus" so
    # that GTKWave shows the project name in its hierarchy; signal names are unchanged.
    vcd = subprocess.run(["fst2vcd", os.path.join(sb, "pe_core.fst")], capture_output=True, text=True).stdout
    vcd = vcd.replace("$scope module pe_core $end", "$scope module omnibus $end", 1)
    with open(os.path.join(sb, "omnibus.vcd"), "w") as f:
        f.write(vcd)
    subprocess.run(["vcd2fst", os.path.join(sb, "omnibus.vcd"), fst], capture_output=True)
    shutil.rmtree(sb, ignore_errors=True)
    return fst, m.group(0) if m else "no result"


def toggling_pins(fst):
    """Pins whose level changes in the dump (uo_pins, pin_in_lo, uio_in / uio_out)."""
    vcd = subprocess.run(["fst2vcd", fst], capture_output=True, text=True).stdout
    ids = {}
    for m in re.finditer(r"\$var \S+ (\d+) (\S+) (\S+) ", vcd):
        if m.group(3) in ("uo_pins", "pin_in_lo", "uio_in", "uio_out", "uio_oe") and m.group(2) not in ids:
            ids[m.group(2)] = (m.group(3), int(m.group(1)))
    last, tog = {}, {}
    for m in re.finditer(r"^b([01xz]+) (\S+)$", vcd.split("$enddefinitions")[1], re.M):
        if m.group(2) in ids:
            name, w = ids[m.group(2)]
            v = m.group(1).rjust(w, "0")
            if name in last:
                tog[name] = tog.get(name, 0) | (int(v.replace("x", "0").replace("z", "0"), 2)
                                                ^ int(last[name].replace("x", "0").replace("z", "0"), 2))
            last[name] = v
    pins = [k for k in range(5) if tog.get("pin_in_lo", 0) >> k & 1]
    pins += [5 + k for k in range(7) if tog.get("uo_pins", 0) >> k & 1]
    pins += [12 + k for k in range(8) if (tog.get("uio_in", 0) | tog.get("uio_out", 0)) >> k & 1]
    return pins


def gtkw(test, title, fst, pins, names):
    lines = [f"[*] {title}", f'[dumpfile] "omnibus/{os.path.basename(fst)}"', "[size] 1600 760",
             "[sst_width] 200", "[signals_width] 190", "[sst_expanded] 1", "@200", f"-{title}", "@28"]
    for p in pins:
        label = f"{names[p]} ({PIN[p]})" if p in names else PIN[p]
        if p < 5:
            lines.append(f"+{{{label}}} ({4 - p})omnibus.pin_in_lo[4:0]")
        elif p < 12:
            lines.append(f"+{{{label}}} ({6 - (p - 5)})omnibus.uo_pins[6:0]")
        else:
            k = p - 12
            lines.append(f"+{{{label} drive}} ({7 - k})omnibus.uio_oe[7:0]")
            lines.append(f"+{{{label} line}} ({7 - k})omnibus.uio_in[7:0]")
    lines += ["@22", "omnibus.h_cmd[3:0]", "@28", "omnibus.rst_n"]
    path = os.path.join(BUILD, test + ".gtkw")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return path


def shot(gtkw_path, png):
    disp = ":77"
    xv = subprocess.Popen(["Xvfb", disp, "-screen", "0", "1600x760x24"], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)
    time.sleep(1)
    tcl = os.path.join(BUILD, "zoom.tcl")
    with open(tcl, "w") as f:
        f.write("gtkwave::/Time/Zoom/Zoom_Full\n")
    # force X11 onto the Xvfb display: under WSLg GTK would pick Wayland and open a real window
    env = dict(os.environ, DISPLAY=disp, GDK_BACKEND="x11")
    env.pop("WAYLAND_DISPLAY", None)
    gw = subprocess.Popen(["gtkwave", "-S", tcl, os.path.basename(gtkw_path)], env=env, cwd=BUILD, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)
    time.sleep(6)
    subprocess.run(["import", "-window", "root", png], env=env)
    crop(png)
    gw.kill()
    xv.kill()
    gw.wait()
    xv.wait()


def crop(png):
    """Cut the empty black area below the last trace."""
    from PIL import Image
    im = Image.open(png).convert("RGB")
    w, h = im.size
    px = im.load()
    last = 120
    for y in range(120, h):
        for x in range(w // 3, w - 30, 3):
            r, g, b = px[x, y]
            if g > 150 and r < 120:
                last = y
                break
    im.crop((0, 0, w, min(h, last + 24))).save(png)


def main():
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(SHOTS, exist_ok=True)
    shots = "--no-shots" not in sys.argv
    only = [a for a in sys.argv[1:] if a.startswith("test_")]
    for test, title, names in TESTS:
        if only and test not in only:
            continue
        fst, res = run_test(test)
        pins = toggling_pins(fst)
        path = gtkw(test, title, fst, pins, names)
        if shots:
            shot(path, os.path.join(SHOTS, test + ".png"))
        print(f"{test:38s} {res:28s} pins {' '.join(PIN[p] for p in pins)}", flush=True)


if __name__ == "__main__":
    main()
