# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Batch C protocols on the golden model, each checked against an independent reference in
protocols.py (written from the protocol definition, not from the program).

    cd model && python3 -m pytest -q test_batch_c.py      (or: python3 test_batch_c.py)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from asm import assemble                                      # noqa: E402
from sim import Chip, WR_TXF, RD_RXF, RD_STATUS, WR_GLB, G_TS_DIV  # noqa: E402
import protocols as P                                         # noqa: E402

PROG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "programs")


def prog(name):
    with open(os.path.join(PROG_DIR, name)) as fh:
        return assemble(fh.read())


def run(chip, cycles, feed=(), dev=None, rx_eng=(0,)):
    """feed: [(cycle, engine, word)]; dev(chip) -> (ui_in, uio_in) for this clock.
    Returns ({engine: [rx words]}, [uo per clock])."""
    feed, rx, uo_log = sorted(feed, key=lambda f: f[0]), {e: [] for e in rx_eng}, []
    for cyc in range(cycles):
        while feed and feed[0][0] <= cyc and len(chip.eng[feed[0][1]].txf) < 4:
            _, e, w = feed.pop(0)
            chip.host(WR_TXF, e, 0, w)
        ui, uio = dev(chip) if dev else (0, 0)
        uo, _, _ = chip.step(ui, uio)
        uo_log.append(uo)
        for e in rx_eng:
            while chip.eng[e].rxf:
                rx[e].append(chip.host(RD_RXF, e))
    return rx, uo_log


def bit(levels, k):
    return [(v >> k) & 1 for v in levels]


BMC_TX = dict(out_base=5, out_count=1, in_base=5, out_shr=1, autopull=1, pull_thresh=16)
BMC_RX = dict(in_shr=1, autopush=1, push_thresh=16)
WORDS = [0xA5C3, 0x0001, 0xFFFF, 0x0000, 0x1234]


def test_bmc_tx_waveform():
    chip = Chip()
    chip.load(0, prog("bmc_tx.asm"), **BMC_TX)
    chip.enable(1, 1)
    _, uo = run(chip, 1700, [(0, 0, w) for w in WORDS])
    assert P.bmc_decode(bit(uo, 0), 8, 80) == P.words_to_bits(WORDS)


def test_bmc_rx_reference_wave_with_clock_error():
    for half in (7, 8, 9):                                # receiver expects 8: -12 % .. +12 %
        chip = Chip()
        chip.load(0, prog("bmc_rx.asm"), in_base=0, jmp_pin=0, **BMC_RX)
        chip.enable(1, 1)
        wave = iter(P.bmc_wave(P.words_to_bits(WORDS), half))
        rx, _ = run(chip, 90 * 2 * half + 200, dev=lambda c: (next(wave, 0) << 3, 0))
        assert rx[0] == WORDS, (half, [hex(x) for x in rx[0]])


def test_bmc_loopback():
    chip = Chip()
    chip.load(0, prog("bmc_tx.asm"), **BMC_TX)
    chip.load(1, prog("bmc_rx.asm"), in_base=5, jmp_pin=5, **BMC_RX)
    chip.enable(3, 3)
    rx, _ = run(chip, 1700, [(0, 0, w) for w in WORDS], rx_eng=(1,))
    assert rx[1] == WORDS


I2S_SMP = [0x1234, 0xABCD, 0x8001, 0x7FFE, 0x0F0F, 0xF0F0]


def test_i2s_rx_reference_wave():
    for half in (3, 4, 7):
        chip = Chip()
        chip.load(0, prog("i2s_rx.asm"), in_base=0, in_shr=0, autopush=1, push_thresh=16)
        chip.enable(1, 1)
        wave = iter(P.i2s_wave(I2S_SMP, half))

        def dev(c):
            b, ws, sd = next(wave, (0, 0, 0))
            return (sd << 3) | (b << 4) | (ws << 5), 0
        rx, _ = run(chip, (6 * 16 + 10) * 2 * half, dev=dev)
        assert rx[0] == I2S_SMP, (half, [hex(x) for x in rx[0]])


def test_i2s_tx_to_rx_loopback():
    chip = Chip()
    chip.load(0, prog("i2s_tx.asm"), clkdiv_int=4, out_base=5, out_count=1, side_base=6,
              autopull=1, pull_thresh=16)
    chip.load(1, prog("i2s_rx.asm"), in_base=5, in_shr=0, autopush=1, push_thresh=16)
    chip.enable(3, 3)
    rx, _ = run(chip, 1400, [(0, 0, w) for w in [0] + I2S_SMP + [0, 0]], rx_eng=(1,))
    assert rx[1][:6] == I2S_SMP


TRAFFIC = [0x105, 0x11, 0x22, 0x107, 0x33, 0x105, 0x44, 0x1FF, 0x55, 0x105, 0x100, 0x0FF]


def test_uart9_tx_frames():
    chip = Chip()
    chip.load(0, prog("uart9_tx.asm"), out_base=5, out_count=1, side_base=5, out_shr=1)
    chip.enable(1, 1)
    _, uo = run(chip, 1400, [(0, 0, w) for w in TRAFFIC])
    assert [b for b, _ in P.uart_frames(bit(uo, 0), 8, nbits=9)] == TRAFFIC


def test_uart9_rx_address_match():
    for own in (5, 7, 0x42):
        chip = Chip()
        chip.load(0, prog("uart9_rx.asm"), in_base=0, jmp_pin=0, in_shr=1)
        chip.enable(1, 1)
        chip.host(WR_TXF, 0, 0, 0x100 | own)
        wave = iter(P.uart9_wave(TRAFFIC, 8))
        rx, _ = run(chip, len(TRAFFIC) * 100 + 200, dev=lambda c: (next(wave, 1) << 3, 0))
        assert rx[0] == P.multidrop_filter(TRAFFIC, own), (own, [hex(x) for x in rx[0]])


def test_uart9_tx_to_rx_loopback():
    chip = Chip()
    chip.load(0, prog("uart9_tx.asm"), out_base=5, out_count=1, side_base=5, out_shr=1)
    chip.load(1, prog("uart9_rx.asm"), in_base=5, jmp_pin=5, in_shr=1)
    chip.enable(3, 3)
    chip.host(WR_TXF, 1, 0, 0x107)
    rx, _ = run(chip, 1400, [(0, 0, w) for w in TRAFFIC], rx_eng=(1,))
    assert rx[1] == P.multidrop_filter(TRAFFIC, 7) == [0x107, 0x33]


PS2_CFG = dict(clkdiv_int=4, set_base=12, set_count=2, out_base=12, out_count=1, in_base=12,
               out_shr=1, in_shr=1, crc_width=1, crc_poly=1)


def ps2_run(cmds, crc_init=0, cycles=30000):
    chip = Chip()
    chip.load(0, prog("ps2_tx.asm"), crc_init=crc_init, **PS2_CFG)
    chip.enable(1, 1)
    dev = P.PS2Device(half=12, inhibit_min=80)
    drv = [1, 1]

    def bus(c):
        _, uio, oe = c.outputs()
        hd = 0 if (oe & 1) and not (uio & 1) else 1
        hc = 0 if (oe & 2) and not (uio & 2) else 1
        drv[0], drv[1] = dev.step(hc & drv[0], hd & drv[1])
        return 0, (hd & drv[1]) | ((hc & drv[0]) << 1)
    rx, _ = run(chip, cycles, [(0, 0, w) for w in cmds], dev=bus)
    return dev, rx[0]


def test_ps2_host_to_device():
    cmds = [0xED, 0x02, 0xFF, 0x00, 0xF4]                   # set LEDs, reset, enable
    dev, acks = ps2_run(cmds)
    assert dev.received == cmds and dev.errors == 0
    assert acks == [0] * len(cmds)                          # every byte acknowledged


def test_ps2_bad_parity_not_acked():
    dev, acks = ps2_run([0xED, 0x55], crc_init=1, cycles=14000)   # even parity: wrong
    assert dev.received == [] and dev.errors == 2
    assert acks == [1, 1]


SPI3_CFG = dict(clkdiv_int=2, side_base=6, out_base=12, out_count=1, in_base=12, set_base=12,
                set_count=1, out_shr=0, in_shr=0, autopull=1, pull_thresh=16)


def spi3_bus(dev):
    st = [False, 1]

    def step(c):
        uo, uio, oe = c.outputs()
        sck, cs = (uo >> 1) & 1, (uo >> 2) & 1
        host = (uio & 1) if oe & 1 else None
        line = host if host is not None else (st[1] if st[0] else 1)
        assert not (host is not None and st[0]), "SDIO driven by both sides"
        st[0], st[1] = dev.step(cs, sck, line)
        line = host if host is not None else (st[1] if st[0] else 1)
        return 0, line
    return step


def test_spi_3wire_write_and_read():
    dev = P.SPI3WireTarget({0x10: 0xA5, 0x11: 0x3C})
    chip = Chip()
    chip.load(0, prog("spi_3wire.asm"), **SPI3_CFG)
    chip.enable(1, 1)
    words = P.spi3_write(0x20, [0xDE, 0xAD, 0xBE]) + P.spi3_read(0x10, 2) + P.spi3_read(0x20, 3)
    rx, uo = run(chip, 4000, [(0, 0, w) for w in words], dev=spi3_bus(dev))
    assert {k: dev.regs[k] for k in (0x20, 0x21, 0x22)} == {0x20: 0xDE, 0x21: 0xAD, 0x22: 0xBE}
    assert rx[0] == [0xA5, 0x3C, 0xDE, 0xAD, 0xBE]
    cs = bit(uo, 2)
    assert sum(1 for a, b in zip(cs, cs[1:]) if a == 1 and b == 0) == 3   # 3 transactions


DMX_PK = [[0, 10, 20, 255, 0x55, 0xAA], [0, 1, 2], [0x17] + list(range(5))]


def dmx_split(words):
    out = []
    for w in words:
        if w == 0xFFFF:
            out.append([])
        else:
            out[-1].append(w)
    return out


def dmx_rx_run(mtbf):
    chip = Chip()
    chip.load(0, prog("dmx512_rx.asm"), in_base=0, jmp_pin=0, in_shr=1)
    chip.enable(1, 1)
    w = P.dmx_wave(DMX_PK, 8, mtbf=mtbf)
    wave = iter(w)
    rx, _ = run(chip, len(w) + 50, dev=lambda c: (next(wave, 1) << 3, 0))
    return dmx_split(rx[0])


def test_dmx512_rx_reference_wave():
    assert dmx_rx_run(0) == DMX_PK                       # slots back to back


def test_dmx512_rx_mark_between_slots():
    assert dmx_rx_run(13) == DMX_PK                      # 1.6 bits of mark between slots


def test_dmx512_tx_to_rx_loopback():
    chip = Chip()
    chip.load(0, prog("dmx512_tx.asm"), clkdiv_int=2, out_base=5, out_count=1, set_base=5,
              set_count=1, out_shr=1)
    chip.load(1, prog("dmx512_rx.asm"), in_base=5, jmp_pin=5, in_shr=1)
    chip.enable(3, 3)
    feed = [(0, 0, b) for b in DMX_PK[0]] + [(3000, 0, b) for b in DMX_PK[1]]
    rx, _ = run(chip, 5000, feed, rx_eng=(1,))
    assert dmx_split(rx[1]) == DMX_PK[:2]


def test_shift_io_595_165_chains():
    chip = Chip()
    chip.load(0, prog("shift_io.asm"), side_base=5, out_base=6, out_count=1, in_base=0,
              set_base=7, set_count=2, out_shr=0, in_shr=0)
    chip.enable(1, 1)
    outs, ins = P.HC595Chain(2), P.HC165Chain([0x3C, 0xA1])
    latched = []

    def dev(c):
        uo = c.outputs()[0]
        sck, ds, pl, rclk = uo & 1, (uo >> 1) & 1, (uo >> 2) & 1, (uo >> 3) & 1
        outs.step(sck, ds, rclk)
        ins.step(sck, pl)
        if not latched or latched[-1] != outs.out:
            latched.append(list(outs.out))
        return ins.qh << 3, 0
    feed = [(0, 0, 0xC3 << 8), (0, 0, (0x5A << 8) | 1), (300, 0, (0x81 << 8) | 1)]

    def swap_inputs(c):
        if len(rx_seen) == 2:
            ins.inputs = [0x0F, 0xF0]
        return dev(c)
    rx_seen = []
    rx = {0: rx_seen}
    for cyc in range(500):
        while feed and feed[0][0] <= cyc and len(chip.eng[0].txf) < 4:
            chip.host(WR_TXF, 0, 0, feed.pop(0)[2])
        ui, uio = swap_inputs(chip)
        chip.step(ui, uio)
        while chip.eng[0].rxf:
            rx_seen.append(chip.host(RD_RXF, 0))
    assert rx[0] == [0x3C, 0xA1, 0x0F]                        # chip 0 first, new load per group
    assert latched == [[0, 0], [0x5A, 0xC3], [0x81, 0x5A]]    # outputs change only at RCLK


WG = [P.wiegand26(0x12, 0xBEEF), P.wiegand26(0xFF, 0x0001), P.wiegand26(0, 0)]


def test_wiegand_rx_reference_wave():
    chip = Chip()
    chip.load(0, prog("wiegand_rx.asm"), clkdiv_int=2, in_base=0, jmp_pin=0, in_shr=0,
              out_shr=1)
    chip.enable(1, 1)
    chip.host(WR_GLB, 0, G_TS_DIV, 9)
    wave = iter(P.wiegand_wave(WG, 10, 100, 1000))

    def dev(c):
        d0, d1 = next(wave, (1, 1))
        return (d0 << 3) | (d1 << 4), 0
    rx, _ = run(chip, len(P.wiegand_wave(WG, 10, 100, 1000)), dev=dev)
    frames = P.wiegand_split(rx[0], 30)
    assert frames == WG
    assert [P.wiegand26_check(f) for f in frames] == [(0x12, 0xBEEF), (0xFF, 1), (0, 0)]


def test_wiegand_tx_to_rx_loopback():
    chip = Chip()
    chip.load(0, prog("wiegand_tx.asm"), clkdiv_int=1, set_base=5, set_count=2, autopull=1,
              pull_thresh=16)
    chip.load(1, prog("wiegand_rx.asm"), clkdiv_int=1, in_base=5, jmp_pin=5, in_shr=0,
              out_shr=1)
    chip.enable(3, 3)
    chip.host(WR_GLB, 0, G_TS_DIV, 9)
    rx, _ = run(chip, 12000, [(0, 0, w) for w in P.wiegand_words(WG[0])], rx_eng=(1,))
    assert P.wiegand_split(rx[1], 300) == [WG[0]]


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
    print("batch C model tests passed: %d" % n)
