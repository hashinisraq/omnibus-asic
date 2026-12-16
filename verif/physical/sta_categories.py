#!/usr/bin/env python3
# Per path category (start type -> end type) endpoint count, worst slack, violations, per corner.
# Usage: sta_categories.py <corner dir> ...
import re,sys,collections
for c in sys.argv[1:]:
  for k in ('max','min'):
    txt=open(f"{c}/{k}.rpt").read()
    cat=collections.defaultdict(list)
    for b in re.split(r'\n(?=Startpoint: )',txt):
        if not b.startswith('Startpoint'): continue
        sl=re.search(r'(-?[\d.]+)\s+slack',b)
        if not sl: continue
        st=re.search(r'Startpoint: \S+ \((.*?)\)',b).group(1); et=re.search(r'Endpoint: \S+ \((.*?)\)',b).group(1)
        f=lambda t:'gating-check' if 'gating' in t else 'latch' if 'latch' in t else 'ff' if 'flip' in t else 'port'
        cat[f(st)+'->'+f(et)].append(float(sl.group(1)))
    print(c.split('/')[-1],k,'; '.join(f"{a}: {len(v)} endpoints, worst {min(v):.3f} ns, violated {sum(x<0 for x in v)}" for a,v in sorted(cat.items())))
