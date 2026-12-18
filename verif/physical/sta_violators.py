#!/usr/bin/env python3
# List violated paths of an OpenSTA max/min report: start/end instance, Q/D nets, cell types, edges, latch row enable.
# Usage: sta_violators.py max.rpt
import re,sys,collections
txt=open(sys.argv[1]).read()
blocks=re.split(r'\n(?=Startpoint: )',txt)
out=[]
for b in blocks:
    if not b.startswith('Startpoint'): continue
    sp=re.search(r'Startpoint: (\S+) \((.*?)\)',b); ep=re.search(r'Endpoint: (\S+) \((.*?)\)',b)
    sl=re.search(r'(-?[\d.]+)\s+slack \((\w+)\)',b)
    if not sl: continue
    lines=b.split('\n')
    # nets in order
    nets=[m.group(1) for l in lines for m in [re.search(r'^\s+(\S+) \(net\)\s*$',l)] if m]
    pins=[m.group(1) for l in lines for m in [re.search(r'[v^] (\S+) \((sg13\S+)\)',l)] if m]
    spnet=None; epnet=None
    # data path: after startpoint Q pin
    sq=[i for i,l in enumerate(lines) if re.search(r'[v^] '+re.escape(sp.group(1))+r'/Q ',l)]
    dpin=[i for i,l in enumerate(lines) if re.search(r'[v^] '+re.escape(ep.group(1))+r'/(D|GATE|A|B)\b',l)]
    if sq:
        for l in lines[sq[0]:sq[0]+3]:
            m=re.search(r'^\s+(\S+) \(net\)',l)
            if m: spnet=m.group(1);break
    if dpin:
        for l in reversed(lines[:dpin[0]]):
            m=re.search(r'^\s+(\S+) \(net\)',l)
            if m: epnet=m.group(1);break
    rowen=sorted(set(n for n in nets if 'row_en' in n and n.startswith('u_core')))
    edge=re.findall(r'clock (clk\'?) \((rise|fall) edge\)',b)
    out.append(dict(sp=sp.group(1),spt=sp.group(2),spnet=spnet,ep=ep.group(1),ept=ep.group(2),epnet=epnet,slack=float(sl.group(1)),st=sl.group(2),rowen=rowen,edges=edge))
viol=[o for o in out if o['st']=='VIOLATED']
print('paths',len(out),'violated',len(viol))
for o in viol: print(f"{o['slack']:9.4f} {o['sp']}[{o['spnet']}] ({o['spt']}) -> {o['ep']}[{o['epnet']}] ({o['ept']}) edges={o['edges']} rowen={o['rowen']}")
