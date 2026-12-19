#!/usr/bin/env python3
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Render the layout picture from the GDS: every standard cell drawn at its placed position,
coloured by type (instruction memory latches, clock gates, flip-flops, hold buffers, buffers,
logic), with the Metal4 stripes. Needs: pip install klayout pillow

    python3 tools/render_layout.py <design.gds> <out.png>
"""
import sys
import klayout.db as db
from PIL import Image, ImageDraw, ImageFilter, ImageChops
ly=db.Layout(); ly.read(sys.argv[1])
top=ly.top_cell(); bb=top.dbbox()
W=3200; s=W/bb.width(); H=int(bb.height()*s)+1
C={'mem':(53,224,224),'wd':(240,240,255),'cg':(255,210,63),'ff':(255,79,154),'dly':(255,140,50),
   'buf':(46,72,140),'logic':(38,56,96),'phys':(18,25,38)}
def cls(n):
    n=n.replace('sg13cmos5l_','')
    if n.startswith('dlhq'): return 'mem'
    if n.startswith('dllrq'): return 'wd'
    if n.startswith('lgcp'): return 'cg'
    if n.startswith('dfrbp') or n.startswith('sdf'): return 'ff'
    if n.startswith('dlygate'): return 'dly'
    if n.startswith('buf') or n.startswith('clkbuf') or n.startswith('inv'): return 'buf'
    if n.startswith(('decap','fill','tap','antenna','tie')): return 'phys'
    return 'logic'
base=Image.new('RGB',(W,H),(8,11,18)); d=ImageDraw.Draw(base)
glow=Image.new('RGB',(W,H),(0,0,0)); g=ImageDraw.Draw(glow)
order=['phys','logic','buf','dly','ff','mem','wd','cg']
boxes={k:[] for k in order}
for inst in top.each_inst():
    n=inst.cell.name
    if not n.startswith('sg13cmos5l_'): continue
    b=inst.dbbox(); boxes[cls(n)].append(((b.left-bb.left)*s,(bb.top-b.top)*s,(b.right-bb.left)*s,(bb.top-b.bottom)*s))
for k in order:
    for x0,y0,x1,y1 in boxes[k]:
        d.rectangle((x0,y0,max(x1-0.6,x0),max(y1-0.6,y0)),fill=C[k])
        if k in ('mem','wd','cg','ff','dly'): g.rectangle((x0,y0,x1,y1),fill=C[k])
# Metal4 power / routing, faint
m4=ly.layer(50,0); ov=Image.new('L',(W,H),0); o=ImageDraw.Draw(ov)
it=top.begin_shapes_rec(m4)
while not it.at_end():
    b=it.shape().dbbox().transformed(it.dtrans())
    if b.height()>200: o.rectangle(((b.left-bb.left)*s,(bb.top-b.top)*s,(b.right-bb.left)*s,(bb.top-b.bottom)*s),fill=60)
    it.next()
glow=glow.filter(ImageFilter.GaussianBlur(6))
img=ImageChops.add(base, ImageChops.multiply(glow, Image.new('RGB',(W,H),(150,150,150))))
img=Image.composite(Image.new('RGB',(W,H),(150,170,200)), img, ov.point(lambda v: v//3))
from PIL import ImageFont
try:
    F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',30); FB=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34)
except Exception:
    F=FB=ImageFont.load_default()
pad=110; out=Image.new('RGB',(W,H+pad),(8,11,18)); out.paste(img,(0,0)); dd=ImageDraw.Draw(out)
items=[('mem','instruction memory latches (3 engines)'),('wd','write-data latches'),('cg','row clock gates'),('ff','flip-flops'),('dly','hold buffers'),('buf','buffers'),('logic','logic')]
x=30; y=H+38
dd.text((x,y-4),'Omnibus layout',font=FB,fill=(230,236,245)); x+=330
for k,t in items:
    dd.rectangle((x,y+4,x+30,y+30),fill=C[k]); dd.text((x+42,y),t,font=F,fill=(200,208,220)); x+=42+int(dd.textlength(t,font=F))+44
out.save(sys.argv[2])
print({k:len(v) for k,v in boxes.items()}, img.size)
