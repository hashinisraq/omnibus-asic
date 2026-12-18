# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Classify the pulses of a gate-level SDF run (M3; rule agreed for the M3 closure).

Every pulse narrower than one clock that the glitch monitor of tb_sdf.v printed (PULSE lines)
is listed. A pulse is FUNCTIONAL only when the RTL run of the same tests (same order, same
clock, so the same timeline) has the same output bit at the same level for exactly one clock
period, and the gate-level pulse starts and ends 0..TOL ps after the RTL edges (clock-to-output
delay of the routed netlist). Every other pulse is a GLITCH. Nothing is filtered: the raw list
is printed with its classification.
    python3 classify_pulses.py <gate_sim.log> <rtl_dump.vcd> [tol_ps=10000] [period_ps=33334]
Exit code 0 when no pulse is a GLITCH, 1 when any is, 2 when the log is not a completed
passing run (no monitor summary or a failing test): an empty log never passes.
"""
import re
import sys

NAMES = ["uo_out[%d]" % k for k in range(8)] + ["uio_out[%d]" % k for k in range(8)] + \
        ["uio_oe[%d]" % k for k in range(8)]
log, vcd = sys.argv[1], sys.argv[2]
tol = float(sys.argv[3]) if len(sys.argv) > 3 else 10000.0
period = float(sys.argv[4]) if len(sys.argv) > 4 else 33334.0

text = open(log, errors="replace").read()
# no vacuous pass: the simulation must have completed (glitch monitor summary present, every
# test passed); otherwise the log proves nothing about pulses
if not re.search(r"^glitch monitor \(", text, re.M) and "glitch monitor (" not in text:
    print("ERROR: no glitch monitor summary in %s (simulation did not complete)" % log)
    sys.exit(2)
mt = re.search(r"TESTS=(\d+) PASS=(\d+) FAIL=(\d+)", text)
if not mt or mt.group(3) != "0" or mt.group(1) != mt.group(2):
    print("ERROR: tests did not all pass in %s (%s)" % (log, mt.group(0) if mt else "no TESTS line"))
    sys.exit(2)
pulses = [(float(m.group(1)), int(m.group(2)), float(m.group(3)), int(m.group(4)))
          for m in re.finditer(r"PULSE t_ps=([\d.]+) bit=(\d+) width_ps=([\d.]+) level=([01])",
                               text)]

# RTL: per monitored bit, list of (time_ps, value) changes of uo_out / uio_out / uio_oe at tb level
ids, depth, t, scale = {}, 0, 0, 1.0
chg = {b: [] for b in range(24)}
cur = {}
for line in open(vcd, errors="replace"):
    line = line.strip()
    if line.startswith("$timescale"):
        continue
    if re.fullmatch(r"\d+\s*(ps|ns|fs)", line):
        scale = {"ps": 1.0, "ns": 1000.0, "fs": 0.001}[line.split()[-1][-2:]]
    elif line.startswith("$scope"):
        depth += 1
    elif line.startswith("$upscope"):
        depth -= 1
    elif line.startswith("$var") and depth == 1:
        p = line.split()
        base = {"uo_out": 0, "uio_out": 8, "uio_oe": 16}.get(p[4])
        if base is not None:
            ids[p[3]] = (base, int(p[2]))
    elif line.startswith("#"):
        t = int(line[1:]) * scale
    elif line and (line[0] == "b" or line[0] in "01xz"):
        v, sid = (line[1:].split() if line[0] == "b" else (line[0], line[1:]))
        if sid not in ids:
            continue
        base, w = ids[sid]
        v = v.rjust(w, "0")
        for k in range(w):
            bit = v[w - 1 - k]
            if cur.get(base + k) != bit:
                cur[base + k] = bit
                chg[base + k].append((t, bit))


def functional(t_end, bit, width, level):
    start = t_end - width
    val = "1" if level == 0 else "0"            # level during the pulse
    c = chg[bit]
    for i in range(len(c) - 1):
        r0, v0 = c[i]
        r1, _ = c[i + 1]
        if v0 == val and abs((r1 - r0) - period) < 1.0 and 0.0 <= start - r0 <= tol \
                and 0.0 <= t_end - r1 <= tol:
            return True, r0
    return False, None


nf = ng = 0
for t_end, bit, width, level in pulses:
    ok, r0 = functional(t_end, bit, width, level)
    if ok:
        nf += 1
        cls = "FUNCTIONAL (RTL one-clock level at %.1f ps)" % r0
    else:
        ng += 1
        cls = "GLITCH"
    print("%-9s t_end=%.1f ps width=%.1f ps level_after=%d  %s" % (NAMES[bit], t_end, width, level, cls))
print("pulses: %d total, %d functional one-clock transitions, %d glitches (tol %.0f ps, period %.0f ps)"
      % (len(pulses), nf, ng, tol, period))
sys.exit(1 if ng else 0)
