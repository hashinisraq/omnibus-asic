# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""F_TS_SAME (Step 3b, docs/isa.md 9.6): every engine reads the one global timestamp.

Elaborates pe_core (N = 3 and N = 4; yosys hierarchy, proc, opt, not flattened) and checks
that the 16 bits of the `ts` port of every pe_engine instance are exactly the 16 bits of the
core's TS register (the Q outputs of the flip-flops of `ts_q`), bit for bit, with nothing
in between.
    python3 verif/formal/structural/ts_same_check.py
Exit status 0 only if every check passes.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "src")


def check(n):
    with tempfile.TemporaryDirectory(dir=HERE) as d:   # inside the repo (sandboxed yosys)
        js = os.path.join(d, "core.json")
        subprocess.run(["yosys", "-q", "-p",
                        "read_verilog -DSYNTHESIS %s %s; chparam -set N %d pe_core; "
                        "hierarchy -top pe_core; proc; opt_clean; write_json %s"
                        % (os.path.join(SRC, "pe_core.v"), os.path.join(SRC, "pe_engine.v"), n, js)],
                       check=True, cwd=d)
        mods = json.load(open(js))["modules"]
        m = [v for k, v in mods.items() if "pe_core" in k][0]
    ts_bits = m["netnames"]["ts_q"]["bits"]
    q_bits = set()
    for c in m["cells"].values():
        if c["type"].startswith("$") and "dff" in c["type"].lower() and "Q" in c["connections"]:
            q_bits |= set(c["connections"]["Q"])
    ok = all(b in q_bits for b in ts_bits)
    print("N=%d: ts_q bits are flip-flop outputs: %s" % (n, ok))
    engines = [(k, c) for k, c in m["cells"].items() if "pe_engine" in c["type"]]
    for k, c in engines:
        same = c["connections"]["ts"] == ts_bits
        print("N=%d: %s.ts == ts_q bit for bit: %s" % (n, k, same))
        ok = ok and same
    if len(engines) != n:
        print("N=%d: expected %d engine instances, found %d" % (n, n, len(engines)))
        ok = False
    return ok


if __name__ == "__main__":
    good = all([check(3), check(4)])
    print("RESULT:", "PASS" if good else "FAIL")
    sys.exit(0 if good else 1)
