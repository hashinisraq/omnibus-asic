#!/usr/bin/env python3
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Classify the difference between two FST waveforms of the same simulation.

    python3 verif/physical/compare_fst.py a.fst b.fst

FST stores the simulator's run date as text in its header block. The files are compared
byte for byte; if every differing byte lies inside that date string and the files are equal
once the date is blanked, the difference is TIMESTAMP-ONLY. Otherwise CONTENT.
"""
import hashlib
import re
import sys

DATE = re.compile(rb"(Mon|Tue|Wed|Thu|Fri|Sat|Sun) [A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d \d{4}")


def main():
    a, b = (open(p, "rb").read() for p in sys.argv[1:3])
    print("sizes %d %d; sha256 %s %s" % (len(a), len(b), hashlib.sha256(a).hexdigest()[:16],
                                          hashlib.sha256(b).hexdigest()[:16]))
    if a == b:
        print("IDENTICAL")
        return
    ma, mb = DATE.search(a[:1024]), DATE.search(b[:1024])
    diff = [i for i in range(min(len(a), len(b))) if a[i] != b[i]] if len(a) == len(b) else None
    if ma and mb and diff is not None:
        print("header date %r vs %r at offset %d" % (ma.group(0).decode(), mb.group(0).decode(), ma.start()))
        print("%d differing bytes at offsets %s" % (len(diff), diff[:16]))
        inside = all(ma.start() <= i < ma.end() for i in diff)
        A = a[:ma.start()] + b"X" * (ma.end() - ma.start()) + a[ma.end():]
        B = b[:mb.start()] + b"X" * (mb.end() - mb.start()) + b[mb.end():]
        if inside and A == B:
            print("TIMESTAMP-ONLY (equal with the date blanked; sha256 %s)" % hashlib.sha256(A).hexdigest())
            return
    print("CONTENT (differences outside the header date)")
    sys.exit(1)


if __name__ == "__main__":
    main()
