#!/usr/bin/env python3
# R1b structural check of a Yosys JSON netlist: every row latch is clocked by a library clock
# gate, every clock gate's CLK is the clk port, and clk reaches nothing but clock pins.
# Usage: icg_connectivity.py netlist.json [top]
import json, sys, collections
top = sys.argv[2] if len(sys.argv) > 2 else 'tt_um_hashinisraq_protoemu'
d = json.load(open(sys.argv[1]))['modules'][top]
cells = d['cells']; drv = {}
for n, c in cells.items():
    for p, bits in c['connections'].items():
        if c['port_directions'].get(p) == 'output':
            for b in bits: drv[b] = c['type']
clk = d['ports']['clk']['bits'][0]
icg = [c for c in cells.values() if c['type'] == 'sg13cmos5l_lgcp_1']
lat = [c for c in cells.values() if c['type'] == 'sg13cmos5l_dlhq_1']
gclk = {c['connections']['GCLK'][0] for c in icg}
per = collections.Counter(l['connections']['GATE'][0] for l in lat)
print(f"clock gates (sg13cmos5l_lgcp_1): {len(icg)}; row latches (sg13cmos5l_dlhq_1): {len(lat)}")
print(f"clock gates with CLK on the clk port: {sum(c['connections']['CLK'][0] == clk for c in icg)}")
print(f"latches whose GATE is a clock gate's GCLK: {sum(v for k, v in per.items() if k in gclk)}; "
      f"distinct GATE nets {len(per)}; latches per gated clock {sorted(set(per.values()))}")
print(f"latch D drivers: {dict(collections.Counter(drv.get(l['connections']['D'][0], 'port') for l in lat))}")
print(f"clock-gate GATE (enable) drivers: {dict(collections.Counter(drv.get(c['connections']['GATE'][0], 'const') for c in icg))}")
dl = [c for c in cells.values() if c['type'] == 'sg13cmos5l_dllrq_1']
if dl:   # R1c write-data latches (transparent while GATE_N is low)
    q = {c['connections']['Q'][0] for c in dl}
    print(f"write-data latches (sg13cmos5l_dllrq_1): {len(dl)}; GATE_N on the clk port: "
          f"{sum(c['connections']['GATE_N'][0] == clk for c in dl)}; RESET_B constant 1: "
          f"{sum(c['connections']['RESET_B'][0] == '1' for c in dl)}")
    print(f"row latches whose D is a write-data latch Q: {sum(l['connections']['D'][0] in q for l in lat)}")
    print(f"write-data latch D drivers: {dict(collections.Counter(drv.get(c['connections']['D'][0], 'port') for c in dl))}")
use = collections.Counter((c['type'], p) for c in cells.values() for p, b in c['connections'].items()
                          if c['port_directions'].get(p) == 'input' and clk in b)
print(f"clk port loads: {dict(use)}")
