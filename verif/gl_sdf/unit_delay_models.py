# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Unit-delay cell models for an early hazard check before a routed netlist exists.

Copies the prepared IHP cell models (prep.py output) and sets every specify path delay to
one value, so a pre-layout gate netlist simulated with -gspecify (Makefile NOSDF=1) shows
pulses caused by unequal path depths (static hazards). Not a timing sign-off: real delays come
only from the routed SDF.
    python3 verif/gl_sdf/unit_delay_models.py <models_dir> <out_dir> [delay_ns=0.1]
"""
import os
import re
import shutil
import sys

src, dst = sys.argv[1], sys.argv[2]
d = sys.argv[3] if len(sys.argv) > 3 else "0.1"
os.makedirs(dst, exist_ok=True)
shutil.copy(os.path.join(src, "sg13cmos5l_udp.v"), dst)
out, inside, n = [], False, 0
for line in open(os.path.join(src, "sg13cmos5l_stdcell.v")):
    if "specify" in line and "endspecify" not in line:
        inside = True
    if inside:
        line, k = re.subn(r"\)\s*=\s*0\s*;", ") = %s;" % d, line)
        n += k
    if "endspecify" in line:
        inside = False
    out.append(line)
open(os.path.join(dst, "sg13cmos5l_stdcell.v"), "w").write("".join(out))
print("%d specify paths set to %s ns" % (n, d))
