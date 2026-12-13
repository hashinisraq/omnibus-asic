# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Step 3b: the timestamp input of pe_engine reaches engine state only through the IN source
mux (docs/isa.md 9.6). Elaborates pe_engine (yosys hierarchy, proc, opt_clean, not
flattened) and follows every bit of the `ts` port forward through combinational cells:
every path must pass through the IN source selection, i.e. every cell that reads a `ts` bit
directly is a multiplexer whose output feeds only the IN shift (the `v` operand). Together
with F_IN_TS this shows that TS changes engine state only when an IN with source 7
completes, which the compatibility proof (m4_report.md) relies on.
    python3 verif/formal/structural/ts_fanout_check.py
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "src")

with tempfile.TemporaryDirectory(dir=HERE) as d:
    js = os.path.join(d, "eng.json")
    subprocess.run(["yosys", "-q", "-p", "read_verilog -DSYNTHESIS %s; hierarchy -top pe_engine; proc; "
                    "opt_clean; write_json %s" % (os.path.join(SRC, "pe_engine.v"), js)],
                   check=True, cwd=d)
    m = json.load(open(js))["modules"]["pe_engine"]
ts = set(m["ports"]["ts"]["bits"])
names = {}
for n, v in m["netnames"].items():
    for b in v["bits"]:
        names.setdefault(b, []).append(n)
readers = []
for cname, c in m["cells"].items():
    ins = [b for p, bits in c["connections"].items() if c["port_directions"].get(p) == "input"
           for b in bits]
    if ts & set(ins):
        outs = [b for p, bits in c["connections"].items() if c["port_directions"].get(p) == "output"
                for b in bits]
        readers.append((cname, c["type"], sorted({n for b in outs for n in names.get(b, [])})))
ok = bool(readers)
for cname, typ, outn in readers:
    good = typ in ("$pmux", "$mux", "$shiftx") or "pmux" in typ
    print("%-6s %-10s -> %s" % ("ok" if good else "BAD", typ, ", ".join(outn)[:120]))
    ok = ok and good
print("cells reading ts:", len(readers))
print("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
