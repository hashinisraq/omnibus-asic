# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Classify the differences between two GDS runs of the same source and configuration.

    python3 verif/physical/compare_repro.py <runA_dir> <runB_dir> > report.txt

Each dir holds the extracted artifacts (GDS_logs/, tt_submission/, ...). Every file present
in both runs is compared byte for byte. A differing file is then compared again after
removing only fields that are known to carry the run's time:
  - GDS: the modification / access dates in BGNLIB and BGNSTR records (12 x int16 each)
  - SPEF: the *DATE line; SDF: the (DATE ...) line
If the files are then equal, the difference is classified TIMESTAMP-ONLY; otherwise the
first differing line (text) or record (GDS) is printed so it can be classified by hand.
"""
import hashlib
import os
import struct
import sys


def files(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            out[os.path.relpath(p, root)] = p
    return out


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def gds_records(p):
    data = open(p, "rb").read()
    i, recs = 0, []
    while i + 4 <= len(data):
        n, rt = struct.unpack(">HH", data[i:i + 4])
        if n < 4:
            break
        body = data[i + 4:i + n]
        if rt in (0x0102, 0x0502):            # BGNLIB, BGNSTR: dates only
            body = b"\0" * len(body)
        recs.append((rt, body))
        i += n
    return recs


def text_strip(p, kind):
    out = []
    for line in open(p, errors="replace"):
        s = line.strip()
        if kind == "spef" and s.startswith("*DATE"):
            continue
        if kind == "sdf" and s.startswith("(DATE"):
            continue
        out.append(line)
    return out


def first_text_diff(a, b):
    la, lb = open(a, errors="replace").readlines(), open(b, errors="replace").readlines()
    for k, (x, y) in enumerate(zip(la, lb)):
        if x != y:
            return f"line {k + 1}: {x.strip()[:110]!r} | {y.strip()[:110]!r}"
    return f"length {len(la)} vs {len(lb)} lines"


def main():
    A, B = files(sys.argv[1]), files(sys.argv[2])
    common = sorted(set(A) & set(B))
    print(f"files: {len(A)} / {len(B)}; common {len(common)}; only first {len(set(A) - set(B))}; "
          f"only second {len(set(B) - set(A))}")
    for f in sorted(set(A) ^ set(B)):
        print("  only in one run:", f)
    same = diff = ts = 0
    for f in common:
        if sha(A[f]) == sha(B[f]):
            same += 1
            continue
        diff += 1
        low = f.lower()
        if low.endswith(".gds"):
            ra, rb = gds_records(A[f]), gds_records(B[f])
            if ra == rb:
                ts += 1
                print(f"TIMESTAMP-ONLY  {f}  (GDS: {len(ra)} records equal after BGNLIB/BGNSTR dates)")
                continue
            k = next((i for i, (x, y) in enumerate(zip(ra, rb)) if x != y), min(len(ra), len(rb)))
            print(f"CONTENT         {f}  (GDS: first differing record #{k} of {len(ra)}/{len(rb)})")
            continue
        kind = "spef" if low.endswith(".spef") else "sdf" if low.endswith(".sdf") else None
        if kind:
            if text_strip(A[f], kind) == text_strip(B[f], kind):
                ts += 1
                print(f"TIMESTAMP-ONLY  {f}  ({kind.upper()}: equal without the date line)")
            else:
                print(f"CONTENT         {f}  {first_text_diff(A[f], B[f])}")
            continue
        try:
            print(f"OTHER           {f}  {first_text_diff(A[f], B[f])}")
        except Exception as e:                  # binary file
            print(f"OTHER-BINARY    {f}  ({e.__class__.__name__})")
    print(f"\nsummary: identical {same}; differing {diff}; of these timestamp-only "
          f"(GDS/SPEF/SDF) {ts}; the rest listed as CONTENT / OTHER above")


if __name__ == "__main__":
    main()
