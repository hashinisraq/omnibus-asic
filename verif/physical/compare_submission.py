#!/usr/bin/env python3
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Compare two extracted tt_submission artifacts (confirmation GDS against the original).

    python3 verif/physical/compare_submission.py <old dir> <new dir>

Each directory holds the unzipped artifact (src/, tt_submission/, info.yaml, LICENSE).
Files are compared by sha256; where they differ, the known run-dependent fields are masked
and compared again: GDS BGNLIB / BGNSTR dates, the SPEF *DATE line, the repository path in
resolved.json, and runtime metrics in stats/metrics.csv (names ending in _s or runtime).
"""
import csv
import hashlib
import os
import re
import struct
import sys


def sha(b):
    return hashlib.sha256(b).hexdigest()


def gds_masked(b):
    d, i = bytearray(b), 0
    while i + 4 <= len(d):
        ln, rt = struct.unpack(">HH", d[i:i + 4])
        if ln < 4:
            break
        if rt in (0x0102, 0x0502):            # BGNLIB, BGNSTR: modification / access dates
            d[i + 4:i + ln] = b"\0" * (ln - 4)
        i += ln
    return bytes(d)


def metrics(path):
    rows = {r[0]: r[1:] for r in csv.reader(open(path)) if r}
    return rows


def main():
    old, new = sys.argv[1:3]
    files = sorted({os.path.relpath(os.path.join(dp, f), old) for dp, _, fs in os.walk(old) for f in fs
                    if not os.path.relpath(dp, old).startswith("docs")})
    bad = 0
    for f in files:
        a, b = (open(os.path.join(d, f), "rb").read() for d in (old, new))
        if a == b:
            print("IDENTICAL  %s  %s" % (sha(a)[:16], f))
            continue
        note = None
        if f.endswith(".gds"):
            ok = gds_masked(a) == gds_masked(b)
            note = "equal with GDS dates masked (sha256 %s)" % sha(gds_masked(b)) if ok else None
        elif f.endswith(".spef"):
            m = lambda x: re.sub(rb'\*DATE "[^"]*"', b'*DATE ""', x)
            note = "equal with *DATE masked" if m(a) == m(b) else None
        elif f.endswith("resolved.json"):
            m = lambda x: re.sub(rb"/home/runner/work/[^/]+/[^/]+/", b"R/", x)
            note = "equal with the repository path masked" if m(a) == m(b) else None
        elif f.endswith("metrics.csv"):
            ma, mb = metrics(os.path.join(old, f)), metrics(os.path.join(new, f))
            diff = sorted(k for k in set(ma) | set(mb) if ma.get(k) != mb.get(k))
            rt = [k for k in diff if k.endswith("_s") or "runtime" in k]
            if diff == rt:
                note = "%d of %d metrics equal; differing: %d runtime metrics only" % (
                    len(ma) - len(diff), len(ma), len(diff))
        elif f in ("info.yaml", os.path.join("tt_submission", "commit_id.json")):
            note = "expected (title / commit, repository, run)"
        if note:
            print("DIFF-OK    %s  %s" % (f, note))
        else:
            bad += 1
            print("DIFF       %s" % f)
    print("RESULT: %s" % ("no design difference" if bad == 0 else "%d unexplained differences" % bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
