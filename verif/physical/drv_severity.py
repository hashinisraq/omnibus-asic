#!/usr/bin/env python3
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Per-net severity of the flow's max slew / max capacitance / max fanout warnings.

    python3 verif/physical/drv_severity.py <final.nl.v> <stapostpnr_dir> [label]

Reads `checks.rpt` of every corner under <stapostpnr_dir> (the flow's
`report_check_types -max_slew -max_cap -max_fanout -violators`), maps each violating pin to
its net and driving cell with the final netlist, and reports per corner and kind:
pins, distinct nets, worst value / limit, a ratio histogram, clock nets involved, the
functional region of the nets (by the RTL name carried in the netlist, or of the driver's
input net for tool-made buffer nets), and the worst nets.
"""
import collections
import glob
import os
import re
import sys

OUTS = {"X", "Y", "Q", "Q_N", "GCLK", "Z", "ZN", "LO", "HI"}


def parse_netlist(path):
    txt = open(path).read()
    pin2net, drv, ins = {}, {}, collections.defaultdict(list)
    for m in re.finditer(r"\n\s*(sg13cmos5l_\w+)\s+(\\?\S+)\s*\((.*?)\);", txt, re.S):
        cell, inst, body = m.group(1), m.group(2).lstrip("\\"), m.group(3)
        for p in re.finditer(r"\.(\w+)\s*\(\s*(.*?)\s*\)", body, re.S):
            pin, net = p.group(1), p.group(2).strip().lstrip("\\").strip()
            if not net:
                continue
            pin2net[inst + "/" + pin] = (net, cell)
            if pin in OUTS:
                drv[net] = (inst, cell)
            else:
                ins[inst].append(net)
    return pin2net, drv, ins


def region(net, drv, ins, depth=0):
    """RTL region of a net: its own RTL name, else that of the driver's first input."""
    n = net.lstrip("\\")
    if not re.match(r"^(net\d+|_\d+_|clknet_|delaynet_|ANTENNA)", n):
        if n.startswith("u_core.g_eng["):
            m = re.match(r"u_core\.g_eng\[\d\]\.u_eng\.(\w+)", n)
            return "engine." + (m.group(1) if m else "?")
        if n.startswith("u_core."):
            return "core." + re.split(r"[.\[]", n[len("u_core."):])[0]
        return re.split(r"[.\[]", n)[0]
    if depth < 6 and n in drv and ins.get(drv[n][0]):
        return region(ins[drv[n][0]][0], drv, ins, depth + 1)
    return "unnamed"


def parse_checks(path):
    out, kind = collections.defaultdict(list), None
    for line in open(path):
        s = line.strip()
        if s in ("max slew", "max capacitance", "max fanout"):
            kind = s.split()[1]
            continue
        m = re.match(r"^(\S+)\s+([-\d.]+)\s+([-\d.]+)\s+(?:[-\d.]+\s+)?\(VIOLATED\)", s)  # slack -1 prints empty
        if kind and m:
            out[kind].append((m.group(1), float(m.group(2)), float(m.group(3))))
    return out


def main():
    nl, sdir = sys.argv[1], sys.argv[2]
    label = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(nl)
    pin2net, drv, ins = parse_netlist(nl)
    print("# DRV severity: %s" % label)
    print("# netlist %s; %d instance pins mapped" % (os.path.basename(nl), len(pin2net)))
    for rpt in sorted(glob.glob(os.path.join(sdir, "*", "checks.rpt"))):
        corner = os.path.basename(os.path.dirname(rpt))
        print("\n## %s" % corner)
        for kind, rows in parse_checks(rpt).items():
            nets = collections.defaultdict(lambda: [0, 0.0, None])
            unmapped = 0
            for pin, lim, act in rows:
                r = act / lim if lim else 0
                net = pin2net.get(pin, (None, None))[0]
                if net is None and "/" not in pin:
                    net = pin
                if net is None:
                    unmapped += 1
                    continue
                e = nets[net]
                e[0] += 1
                if r > e[1]:
                    e[1], e[2] = r, (lim, act)
            ratios = [e[1] for e in nets.values()]
            hist = collections.Counter(
                "<=1.25" if x <= 1.25 else "<=1.5" if x <= 1.5 else "<=2" if x <= 2 else ">2" for x in ratios)
            clk = [n for n in nets if re.search(r"clk|clknet|gclk", n)]
            regs = collections.Counter(region(n, drv, ins) for n in nets)
            print("%-11s pins %4d  nets %4d  worst x%.2f  nets by worst/limit: %s  clock nets %d%s" % (
                kind, len(rows), len(nets), max(ratios) if ratios else 0,
                ", ".join("%s %d" % (k, hist[k]) for k in ("<=1.25", "<=1.5", "<=2", ">2") if hist[k]),
                len(clk), "  unmapped pins %d" % unmapped if unmapped else ""))
            print("            regions: " + ", ".join("%s %d" % kv for kv in regs.most_common(8)))
            for n, e in sorted(nets.items(), key=lambda kv: -kv[1][1])[:5]:
                d = drv.get(n, ("?", "?"))
                print("            %-46s x%.2f (%.3f / limit %.3f)  driver %s %s  pins %d  region %s" % (
                    n[:46], e[1], e[2][1], e[2][0], d[1].replace("sg13cmos5l_", ""), d[0], e[0],
                    region(n, drv, ins)))


if __name__ == "__main__":
    main()
