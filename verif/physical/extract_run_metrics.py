#!/usr/bin/env python3
# Extract placement / global-route / step-time / timing-checker lines from GitHub gds job logs.
# Usage: extract_run_metrics.py NAME=job.log [NAME=job.log ...]
import re,sys
def strip(l): return re.sub(r'^\S+Z ','',l.rstrip('\n'))
for name,path in [(a.split('=')[0],a.split('=')[1]) for a in sys.argv[1:]]:
    L=[strip(l) for l in open(path,errors='replace')]
    r={}
    for l in L:
        m=re.search(r'GPL-0019\] Utilization:\s+([\d.]+)',l)
        if m: r['util']=m.group(1)
        m=re.search(r'GPL-0006\] Number of instances:\s+(\d+)',l)
        if m: r['inst']=m.group(1)
        m=re.match(r'(Metal[234]|Total)\s+(\d+)\s+(\d+)\s+([\d.]+)%\s+(\d+) /\s+(\d+) /\s+(\d+)',l)
        if m: r['grt_'+m.group(1)]=f"{m.group(4)}% ovf {m.group(7)}"
        m=re.search(r"Running '([\w.]+)' at",l)
        t=re.search(r'\[(\d\d:\d\d:\d\d)\]',l)
        if m and t: r.setdefault('steps',[]).append((m.group(1),t.group(1)))
        if re.search(r'(Setup|Hold) violations found',l): r.setdefault('viol',[]).append(l.strip())
        m=re.search(r'Total wire length = (\d+)',l)
        if m: r['wl']=m.group(1)
        m=re.search(r'sg13cmos5l_tiehi\S*\s+(\d+)',l)
        if m: r['tiehi']=m.group(1)
    st=dict(); s=r.pop('steps',[])
    for i,(n,t) in enumerate(s):
        if n in('OpenROAD.DetailedRouting','OpenROAD.GlobalRouting','OpenROAD.STAPostPNR') and i+1<len(s): st[n]=(t,s[i+1][1])
    print(name,r,st)
