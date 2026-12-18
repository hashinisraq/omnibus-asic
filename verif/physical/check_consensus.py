# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Structural check of the pin-11 pad mux in a gate netlist (M3 physical sign-off).

The pad must be driven, through buffers only, by one 3-input OR cell whose three inputs are
exactly the product terms of the hazard-free mux (docs/isa.md 9.5, src/pe_core.v):
    PIN_EN & R,   ~PIN_EN & E,   R & E      (R = IRQ_OUT ^ POL, E = engine pin-11 value)
The check is independent of instance names: each OR input is evaluated as a Boolean function
of the flip-flop outputs (liberty cell functions), with random flop values, and compared with
the terms computed from the named state flops (irq_cfg_q, irq_out_q, e_out_own / e_out_val /
e_allow of each engine). Logically the consensus term is redundant, so only a structural check
like this one shows that it survived synthesis, placement and routing.
    python3 check_consensus.py <netlist.v> <liberty.lib> [N=3] [vectors=4000]
Exit code 0 = PASS.
"""
import random
import re
import sys

nl_path, lib_path = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 3
NV = int(sys.argv[4]) if len(sys.argv) > 4 else 4000


def norm(n):
    n = n.strip()
    if n.startswith("\\"):
        n = n[1:]
    return re.sub(r"\s+", "", n)


# ---------- liberty: output pin functions, flip-flop cells (liberty-parser package) ----------
from liberty.parser import parse_liberty   # noqa: E402  (pip install liberty-parser)

funcs, seq = {}, set()
for cell in parse_liberty(open(lib_path).read()).get_groups("cell"):
    name = str(cell.args[0]).strip('"')
    if cell.get_groups("ff") or cell.get_groups("latch"):
        seq.add(name)
    for pin in cell.get_groups("pin"):
        try:
            f = pin["function"]
        except Exception:
            f = None
        if f is not None:
            funcs.setdefault(name, {})[str(pin.args[0]).strip('"')] = str(f).strip('"')

# ---------- netlist (flat or with submodules: submodules are inlined one level) ----------
txt = open(nl_path).read()
mods = {}
for m in re.finditer(r"\bmodule\s+(\S+)\s*\((.*?)\);(.*?)\bendmodule", txt, re.S):
    mods[m.group(1)] = (m.group(2), m.group(3))


def instances(body):
    for m in re.finditer(r"\n\s*(\S+)\s+(\\\S+\s|\S+)\s*\((\s*\..*?)\);", body, re.S):
        pins = {p: norm(v) for p, v in re.findall(r"\.(\w+)\s*\(\s*([^()]*?)\s*\)", m.group(3))}
        yield m.group(1), norm(m.group(2)), pins


top = [k for k in mods if k.startswith("tt_um_")][0]
cells, assigns = [], []
for t, n, pins in instances(mods[top][1]):
    if t in mods:                                # inline a submodule (e.g. pe_or3_keep)
        for t2, n2, p2 in instances(mods[t][1]):
            cells.append((t2, n + "." + n2, {k: pins.get(v, n + "." + v) for k, v in p2.items()}))
    else:
        cells.append((t, n, pins))
for a, b in re.findall(r"\bassign\s+(.*?)\s*=\s*(.*?);", mods[top][1]):
    assigns.append((norm(a), norm(b)))
def bits(x):
    """Expand a net expression into single bits, MSB first: {a,b}, v[h:l], v."""
    x = norm(x)
    m = re.match(r"^\{(.*)\}$", x)
    if m:
        out = []
        for part in re.split(r",(?![^\[]*\])", m.group(1)):
            out += bits(part)
        return out
    m = re.match(r"^(.*)\[(\d+):(\d+)\]$", x)
    if m:
        h, l = int(m.group(2)), int(m.group(3))
        rng = range(h, l - 1, -1) if h >= l else range(h, l + 1)
        return ["%s[%d]" % (m.group(1), i) for i in rng]
    return [x]


alias = {}
for a, b in assigns:
    la, lb = bits(a), bits(b)
    if len(la) == len(lb):
        for x, y in zip(la, lb):
            alias[x] = y


def res(n):
    seen = 0
    while n in alias and seen < 50:
        n, seen = alias[n], seen + 1
    return n


drv = {}
for t, n, pins in cells:
    for p, f in funcs.get(t, {}).items():
        if p in pins:
            drv[res(pins[p])] = (t, n, pins, p, f)
    if t in seq:
        for p in pins:
            if p in ("Q", "Q_N"):
                drv[res(pins[p])] = (t, n, pins, p, None)
flop_q = {net for net, d in drv.items() if d[4] is None}


def is_buf(t, f, pins):
    ins = [p for p in pins if p not in funcs.get(t, {})]
    return len(ins) == 1 and f.strip() in (ins[0], "(" + ins[0] + ")")


def evalnet(net, val, memo):
    net = res(net)
    if net in memo:
        return memo[net]
    if net in ("1'b0", "1'h0"):
        return 0
    if net in ("1'b1", "1'h1"):
        return 1
    d = drv.get(net)
    if d is None or d[4] is None:               # flop output or primary input: a leaf
        return val.setdefault(net, random.getrandbits(1))
    t, n, pins, p, f = d
    env = {}
    for q in re.findall(r"[A-Za-z_]\w*", f):
        env[q] = evalnet(pins[q], val, memo) if q in pins else 0
    e = f.replace("!", " not ").replace("&", " and ").replace("*", " and ").replace("|", " or ") \
         .replace("+", " or ").replace("^", " != ")
    e = re.sub(r"\b([A-Za-z_]\w*)\b", lambda mm: mm.group(1) if mm.group(1) in ("not", "and", "or")
               else "env['%s']" % mm.group(1), e)
    r = int(bool(eval(e)))
    memo[net] = r
    return r


# ---------- trace the pad back through buffers to the OR cell ----------
pad = res("uo_out[6]")
path, net = [], pad
while True:
    d = drv.get(net)
    if d is None:
        sys.exit("FAIL: uo_out[6] has no driver")
    t, n, pins, p, f = d
    path.append("%s %s" % (t, n))
    if f is not None and is_buf(t, f, pins):
        net = res(pins[[q for q in pins if q not in funcs[t]][0]])
        continue
    break
t, n, pins, p, f = d
ins = [q for q in pins if q not in funcs.get(t, {})]
print("pad path: uo_out[6] <- " + " <- ".join(path))
ok = f is not None and len(ins) == 3 and re.fullmatch(r"\(?\s*\w+\s*[|+]\s*\w+\s*[|+]\s*\w+\s*\)?", f.strip())
print("driving cell: %s %s, function %s, inputs %s" % (t, n, f, {q: pins[q] for q in ins}))
if not ok:
    sys.exit("FAIL: the pad is not driven (through buffers) by a 3-input OR")


# ---------- named state flops ----------
def flop(name):
    for cand in (name, name.replace("[", " [")):
        if res(cand) in flop_q:
            return res(cand)
    return None


pin_en = flop("u_core.irq_cfg_q[4]") or flop("u_core.g_eng[0].u_eng.pin11_lock")
# IRQ_OUT drives RD_STATUS bit 13 directly, so synthesis may name its flop after that net;
# a wrong flop cannot pass, because every term is checked against the derived functions
irq_out = flop("u_core.irq_out_q") or flop("u_core.h_status[13]") or flop("h_status[13]")
pol = flop("u_core.irq_cfg_q[5]")
own = [flop("u_core.e_out_own[%d]" % (20 * e + 11)) for e in range(N)]
oval = [flop("u_core.e_out_val[%d]" % (20 * e + 11)) for e in range(N)]
alw = [flop("u_core.e_allow[%d]" % (15 * e + 6)) for e in range(N)]
names = dict(pin_en=pin_en, irq_out=irq_out, pol=pol)
miss = [k for k, v in names.items() if v is None] + \
       ["e%d.%s" % (e, s) for e in range(N) for s, l in (("own", own), ("val", oval), ("allow", alw)) if l[e] is None]
if miss:
    sys.exit("FAIL: state flops not found by name: %s" % miss)
print("state flops: PIN_EN=%s IRQ_OUT=%s POL=%s, engine own/val/allow found for %d engines" % (pin_en, irq_out, pol, N))

# ---------- random evaluation of the three OR inputs ----------
random.seed(2026)
match = {q: {"PIN_EN&R": 0, "~PIN_EN&E": 0, "R&E": 0} for q in ins}
for _ in range(NV):
    val, memo = {}, {}
    for q in [pin_en, irq_out, pol] + own + oval + alw:
        val[q] = random.getrandbits(1)
    R = val[irq_out] ^ val[pol]
    E = 0
    for e in range(N):
        if val[own[e]] and val[alw[e]]:
            E = val[oval[e]]
    exp = {"PIN_EN&R": val[pin_en] & R, "~PIN_EN&E": (1 - val[pin_en]) & E, "R&E": R & E}
    for q in ins:
        v = evalnet(pins[q], val, memo)
        for k in exp:
            match[q][k] += (v == exp[k])
assign_ = {}
for q in ins:
    full = [k for k, c in match[q].items() if c == NV]
    print("OR input %s (%s): equals %s over %d vectors" % (q, pins[q], full or "NONE", NV))
    if len(full) == 1:
        assign_[q] = full[0]
if sorted(assign_.values()) == sorted(["PIN_EN&R", "~PIN_EN&E", "R&E"]):
    print("PASS: pad = OR3(PIN_EN&R, ~PIN_EN&E, R&E) through buffers only; consensus term R&E present")
    sys.exit(0)
print("FAIL: the OR inputs are not exactly the three terms")
sys.exit(1)
