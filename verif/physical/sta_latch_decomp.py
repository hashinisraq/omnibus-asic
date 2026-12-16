#!/usr/bin/env python3
# Decompose latch-launched paths of an OpenSTA max report: launch latency at GATE, data delay Q->D, capture latency.
# Usage: sta_latch_decomp.py max.rpt
import re,sys,statistics as S
txt=open(sys.argv[1]).read()
bl=[b for b in re.split(r'\n(?=Startpoint: )',txt) if b.startswith('Startpoint') and 'latch clocked' in b.split('\n')[0]]
rows=[]
for b in bl:
    s=float(re.search(r'(-?[\d.]+)\s+slack',b).group(1))
    sp=re.search(r'Startpoint: (\S+)',b).group(1)
    g=re.search(r'\s([\d.]+) [v^] '+re.escape(sp)+r'/GATE',b); q=re.search(r'\s([\d.]+) [v^] '+re.escape(sp)+r'/Q',b)
    arr=float(re.search(r'([\d.]+)\s+data arrival time',b).group(1))
    req=re.findall(r'([\d.]+)\s+clock reconvergence pessimism',b)
    lat_cap=None
    m=re.search(r"clock clk \(rise edge\)\n(.*?)clock uncertainty",b,re.S)
    capedge=33.333
    if m:
        t=re.findall(r'\s([\d.]+) [v^] \S+ \(',m.group(1)); lat_cap=float(t[-1])-capedge if t else None
    rowen=re.findall(r'(u_core\.g_eng\[\d\]\.u_eng\.g_imem\[\d+\])\.row_en \(net\)',b)
    nor=re.search(r'\s([\d.]+)\s+([\d.]+) \^ (\S+)/Y \(sg13\S+\)\n\s+(u_core\S+row_en) \(net\)',b)
    rows.append((s,sp,rowen[0] if rowen else '',float(g.group(1))-16.6665,arr-float(q.group(1)),lat_cap,nor.group(1) if nor else None))
rows.sort()
print("slack | start latch | row | launch latency (GATE - 16.667) | data delay Q->D | capture latency | row_en gate delay")
for r in rows[:8]: print(r)
v=[r for r in rows if r[0]<0]
print('violating',len(v),'of',len(rows),'latch-launched endpoint paths')
print('launch latency all: min %.2f med %.2f max %.2f'%(min(r[3] for r in rows),S.median(r[3] for r in rows),max(r[3] for r in rows)))
print('data delay all: min %.2f med %.2f max %.2f'%(min(r[4] for r in rows),S.median(r[4] for r in rows),max(r[4] for r in rows)))
print('capture latency all: min %.2f med %.2f max %.2f'%(min(r[5] for r in rows),S.median(r[5] for r in rows),max(r[5] for r in rows)))
import collections
print('rows among all latch-launched worst paths:',collections.Counter(r[2] for r in rows).most_common(6))
