# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Model tests for the timestamp (Step 3b, docs/isa.md section 9.6). Expected values come from
the spec text, not from the model: with no TS_DIV write since reset, the pre-edge TS of cycle
t is floor(t / (TS_DIV + 1)) mod 2^16; after a TS_DIV write in cycle w it is
floor((t - w - 1) / (TS_DIV + 1)) for t > w. Cycle t = one Chip.cycle; reads return the
value before the edge of their cycle.

verif/test_core.py (test_ts_scenarios) replays every test here against the RTL, cycle for
cycle, so every scenario touches the chip only through Chip.cycle.

    cd model && python3 test_ts.py      (or python3 -m pytest -q)
"""
import math

from asm import assemble
from sim import (Chip, WR_IMEM, WR_CFG, WR_TXF, RD_RXF, CTRL, EXEC, RD_DBG, WR_GLB, RD_GLB,
                 G_TS, G_TS_DIV, G_ERR, CFG_FIELDS)

N = 3
BAD_CMD = 1 << 7


def run(chip, op=None, n=1, ui=0):
    r = None
    for _ in range(n):
        _, r = chip.cycle(ui_in=ui, op=op)
        op = None
    return r


def cfg(chip, eng, **fields):
    regs = list(chip.eng[eng].regs)
    for name, v in fields.items():
        r, lsb, w = CFG_FIELDS[name]
        regs[r] = (regs[r] & ~(((1 << w) - 1) << lsb)) | ((v & ((1 << w) - 1)) << lsb)
    for r, v in enumerate(regs):
        if v != chip.eng[eng].regs[r]:
            run(chip, (WR_CFG, eng, r, v))


def load(chip, eng, src, **fields):
    p = assemble(src)
    for i, w in enumerate(p.words):
        run(chip, (WR_IMEM, eng, i, w))
    cfg(chip, eng, wrap_bottom=p.wrap_bottom, wrap_top=p.wrap_top, **fields)


def glb(chip, a):
    return run(chip, (RD_GLB, 0, a, 0))


def write_div(chip, d):
    """TS_DIV write; returns its cycle w."""
    w = chip.ncycle
    run(chip, (WR_GLB, 0, G_TS_DIV, d))
    return w


def ts_expected(t, w, d):
    """Spec: pre-edge TS of cycle t after a TS_DIV = d write in cycle w (w = -1: reset)."""
    return ((t - w - 1) // (d + 1)) & 0xFFFF


def read_ts(chip):
    t = chip.ncycle
    return t, glb(chip, G_TS)


def test_reset_rate_and_readback():
    chip = Chip(N)
    for _ in range(20):                                   # TS_DIV = 0 from reset: +1 per clock
        t, v = read_ts(chip)
        assert v == ts_expected(t, -1, 0), (t, v)
    assert glb(chip, G_TS_DIV) == 0
    for d in (0, 1, 29, 255):
        w = write_div(chip, d | 0xAB00)                   # bits 15:8 ignored, no BAD_CMD
        assert glb(chip, G_TS_DIV) == d
        for k in range(12):
            run(chip, n=(k * 7) % (d + 3))
            t, v = read_ts(chip)
            assert v == ts_expected(t, w, d), (d, t, v)
        run(chip, n=3 * (d + 1))
        t, v = read_ts(chip)
        assert v == ts_expected(t, w, d) and v >= 2, (d, t, v)
    assert glb(chip, G_ERR) == 0


def test_ts_write_is_bad_cmd_and_changes_nothing():
    chip = Chip(N)
    w = write_div(chip, 4)
    run(chip, n=13)
    run(chip, (WR_GLB, 0, G_TS, 0x1234))                  # TS is read-only
    assert glb(chip, G_ERR) & BAD_CMD
    t, v = read_ts(chip)
    assert v == ts_expected(t, w, 4)                      # sequence unchanged
    run(chip, (WR_GLB, 0, G_ERR, 0xFFFF))


def test_wrap_at_ffff():
    chip = Chip(N)
    w = write_div(chip, 0)
    run(chip, n=0xFFFF - 3)
    seen = []
    for _ in range(6):
        t, v = read_ts(chip)
        assert v == ts_expected(t, w, 0)
        seen.append(v)
    assert 0xFFFF in seen and 0 in seen, seen             # wraps to 0, no flag
    assert glb(chip, G_ERR) == 0


def test_div_write_in_tick_cycle_wins():
    chip = Chip(N)
    w0 = write_div(chip, 3)
    # cycles after w0 with presc == 3 (a tick at their edge): t = w0 + 4k
    run(chip, n=(w0 + 8) - chip.ncycle)                   # now at t = w0 + 8 ... + 1: align
    while (chip.ncycle - w0 - 1) % 4 != 3:
        run(chip)
    t_tick = chip.ncycle
    assert ts_expected(t_tick + 1, w0, 3) == ts_expected(t_tick, w0, 3) + 1   # a tick is due
    w = write_div(chip, 5)                                # write in the tick cycle: write wins
    assert w == t_tick
    vals = [(read_ts(chip)) for _ in range(14)]
    for t, v in vals:
        assert v == ts_expected(t, w, 5), (t, v)          # TS = 0, first increment 6 clocks later
    first_one = [t for t, v in vals if v == 1][0]
    assert first_one == w + 1 + 6


def test_engine_restart_and_ctrl_leave_ts_alone():
    chip = Chip(N)
    w = write_div(chip, 2)
    load(chip, 0, ".wrap_target\n in ts, 16\n.wrap", clkdiv_int=1, autopush=1)
    for data in (0x0071, 0x0000, 0x0071, 0x0700, 0x0001):
        run(chip, (CTRL, 0, 0, data))                     # enable, restart, release, disable
        t, v = read_ts(chip)
        assert v == ts_expected(t, w, 2), (hex(data), t, v)
    run(chip, (CTRL, 0, 0, 0))


def test_exec_in_ts_samples_exec_cycle():
    chip = Chip(N)
    w = write_div(chip, 0)
    run(chip, n=37)
    t = chip.ncycle
    run(chip, (EXEC, 1, 0, assemble("in ts, 16").words[0]))   # engine 1 disabled
    assert run(chip, (RD_DBG, 1, 4, 0)) == ts_expected(t, w, 0)
    t2 = chip.ncycle
    run(chip, (EXEC, 1, 0, assemble("in ts, 5").words[0]))    # 5 more bits shift in
    isr = run(chip, (RD_DBG, 1, 4, 0))
    assert isr == ((ts_expected(t, w, 0) << 5) | (ts_expected(t2, w, 0) & 31)) & 0xFFFF
    assert glb(chip, G_ERR) == 0


def _capture_words(chip, eng, k):
    return [run(chip, (RD_RXF, eng, 0, 0)) for _ in range(k)]


def test_in_ts_in_div_write_cycle_reads_old_ts():
    chip = Chip(N)
    w0 = write_div(chip, 0)
    # clkdiv 1: after the CTRL edge the engine ticks every clock (§3: first tick one clock
    # after enable). One capture per clock, pushed at once: captures in cycles c+1 .. c+4.
    load(chip, 0, ".wrap_target\n in ts, 16\n.wrap", clkdiv_int=1, autopush=1, push_thresh=16)
    c = chip.ncycle
    run(chip, (CTRL, 0, 0, 0x0011))
    w = write_div(chip, 0)                                # the write cycle is c + 1
    assert w == c + 1
    run(chip, n=10)
    words = _capture_words(chip, 0, 4)
    assert words == [ts_expected(w, w0, 0), 0, 1, 2], words   # old TS, then the cleared counter
    run(chip, (CTRL, 0, 0, 0))


def test_stalled_in_ts_samples_on_completion():
    chip = Chip(N)
    w = write_div(chip, 0)
    load(chip, 0, ".wrap_target\n in ts, 16\n.wrap", clkdiv_int=1, autopush=1, push_thresh=16)
    run(chip, (CTRL, 0, 0, 0x0011))
    run(chip, n=30)                                       # FIFO full: the next IN stalls
    p = chip.ncycle
    first = _capture_words(chip, 0, 4)                    # pops in cycles p .. p+3
    assert first == list(range(first[0], first[0] + 4)) and first[3] < ts_expected(p, w, 0)
    # an RD_RXF pop frees space for an engine push in the same cycle (§9): the stalled IN
    # completes in the pop cycle and samples TS there, not at its first attempt
    later = _capture_words(chip, 0, 4)
    assert later == [ts_expected(p + k, w, 0) for k in range(4)], (later, p)
    run(chip, (CTRL, 0, 0, 0))


def test_packing_shift_dirs_and_crc_snoop():
    for shr in (0, 1):                                    # 1 bit, then 15 bits of TS
        chip = Chip(N)
        w = write_div(chip, 0)
        cfg(chip, 2, in_shr=shr)
        run(chip, n=40)
        run(chip, (EXEC, 2, 0, assemble("set x, 1").words[0]))
        run(chip, (EXEC, 2, 0, assemble("in x, 1").words[0]))      # a 1 bit (stand-in for a pin)
        t = chip.ncycle
        run(chip, (EXEC, 2, 0, assemble("in ts, 15").words[0]))
        isr = run(chip, (RD_DBG, 2, 4, 0))
        ts15 = ts_expected(t, w, 0) & 0x7FFF
        exp = ((1 << 15) | ts15) if shr == 0 else ((1 << 0) | (ts15 << 1))   # spec §4.3
        assert isr == exp, (shr, hex(isr), hex(exp))
    # CRC snoop of a TS word equals the CRC of the same 16 bits shifted in from X
    crcs = []
    for src in ("ts", "x"):
        chip = Chip(N)
        w = write_div(chip, 0)
        cfg(chip, 0, crc_width=16, crc_snoop_in=1)
        run(chip, (WR_CFG, 0, 7, 0x1021))
        run(chip, (WR_CFG, 0, 8, 0xFFFF))
        run(chip, (EXEC, 0, 0, assemble("crc reset").words[0]))
        run(chip, (EXEC, 0, 0, assemble("crc on").words[0]))
        if src == "x":                                    # X = the TS value the other run reads
            run(chip, (WR_TXF, 0, 0, crcs[0][1]))
            run(chip, (EXEC, 0, 0, assemble("pull").words[0]))
            run(chip, (EXEC, 0, 0, assemble("out x, 16").words[0]))
            run(chip, (EXEC, 0, 0, assemble("in x, 16").words[0]))
            v = crcs[0][1]
        else:
            run(chip, n=300)
            t = chip.ncycle
            run(chip, (EXEC, 0, 0, assemble("in ts, 16").words[0]))
            v = ts_expected(t, w, 0)
        run(chip, n=2)                                    # CRC pipeline: absorbed next clock
        crcs.append((run(chip, (RD_DBG, 0, 5, 0)), v))
    assert crcs[0] == crcs[1], crcs
    assert crcs[0][1] > 255                               # a wide value, not a trivial one


def _edge_capture(divs, starts, edge_at, w_div=0):
    """Engines e run 'wait 1 pin 0 / in ts, 16 / push' at divider divs[e] (in 1/256), started
    (restart + enable) at cycle offsets starts[e]; pin 0 (ui_in bit 3) rises in cycle edge_at.
    Returns [(captured TS, capture cycle derived from the spec formula)], plus e."""
    chip = Chip(N)
    w = write_div(chip, w_div)
    prog = "wait 1 pin 0\nin ts, 16\npush\nend:\njmp end"
    for e, div in enumerate(divs):
        load(chip, e, prog, clkdiv_int=div >> 8, clkdiv_frac=div & 255, in_base=0)
    t0 = chip.ncycle
    groups = {}
    for e, s in enumerate(starts):
        groups.setdefault(s, []).append(e)
    for s in sorted(groups):
        run(chip, n=max(0, t0 + s - chip.ncycle))
        m = sum(1 << e for e in groups[s])
        run(chip, (CTRL, 0, 0, m | m << 4 | sum(1 << e for e in range(N) if chip.eng[e].enabled)))
    e_cycle = t0 + edge_at
    run(chip, n=max(0, e_cycle - chip.ncycle))
    assert chip.ncycle == e_cycle
    run(chip, n=400, ui=1 << 3)
    out = []
    for e in range(len(divs)):
        v = run(chip, (RD_RXF, e, 0, 0), ui=1 << 3)
        c = v + w + 1                                    # TS_DIV = 0: TS(c) = c - w - 1
        out.append((v, c - e_cycle))
    return out


def test_three_engines_one_ctrl_capture_identical():
    for div in (256, 384, 640, 2047):
        caps = _edge_capture([div] * 3, [0, 0, 0], 77)
        assert len({v for v, _ in caps}) == 1, (div, caps)


def test_capture_window_fractional_dividers():
    # D = 1.5, 2.5, 1 + 1/256, 1 + 255/256, 7 + 255/256, and integers 1, 3
    divs = [384, 640, 257, 511, 2047, 256, 768]
    seen = {}
    for div in divs:
        D = div / 256
        lo, hi = 2 + math.floor(D), 1 + 2 * math.ceil(D)
        for phase in range(0, 3 * math.ceil(D) + 3):
            caps = _edge_capture([div, div, div], [0, phase % 5, (2 * phase) % 7], 60 + phase)
            for v, lat in caps:
                assert lo <= lat <= hi, (div, phase, lat, lo, hi)
                seen.setdefault(div, set()).add(lat)
    for div in divs:
        assert seen[div], div
    return {d: (min(v), max(v)) for d, v in seen.items()}


if __name__ == "__main__":
    import sys
    names = [n for n in dir() if n.startswith("test_")]
    for n in names:
        globals()[n]()
        print("PASS ", n)
    sys.exit(0)
