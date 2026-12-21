#!/usr/bin/env python3
"""Generate the 28 HP panel concept and schematic-linked control centres."""
from pathlib import Path
import csv
import io
import xml.etree.ElementTree as ET

PROJECT=Path(__file__).resolve().parents[1]
WIDTH,HEIGHT=141.9,128.5
POT_X=[39.5+18.0*c for c in range(6)]
ROW_Y=[18.0+16.0*r for r in range(6)]
OUT_PAIR_X=[16.0+22.0*c for c in range(6)]
OUT_Y=112.5

from math import cos, sin, radians
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

GOLD, WHITE, BLACK = '#f2c168', '#f7f5eb', '#101112'


def generate():
    positions=[]
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{WIDTH:g}mm" height="{HEIGHT:g}mm" viewBox="0 0 {WIDTH:g} {HEIGHT:g}" stroke-linejoin="round" stroke-linecap="round">',
       '<title>B:RAID / Stereo matrix / 28 HP — Gold hatch</title>',
       '<desc>Front view with simulated ENIG, white legends and removable hardware overlay. Concept only.</desc>',
       '<defs>',
       '<pattern id="hatch" patternUnits="userSpaceOnUse" width=".64" height=".64" patternTransform="rotate(-45)"><rect width=".64" height=".22" fill="#f2c168"/></pattern>']
    add=s.append
    font=TTFont('/usr/share/fonts/opentype/urw-base35/NimbusSansNarrow-Bold.otf')
    glyphs=font.getGlyphSet()
    cmap=font.getBestCmap()

    def label(x,y,value,height,width,color=WHITE):
        # Outline the legends to keep their dimensions independent of the SVG viewer.
        names=[cmap[ord(c)] for c in value]
        span=sum(glyphs[n].width+40 for n in names)-40
        add(f'<g aria-label="{value}" fill="{color}" transform="translate({x-width/2:g} {y:g}) scale({width/span:.8f} {-height/729:.8f})">')
        pos=0
        for n in names:
            pen=SVGPathPen(glyphs)
            glyphs[n].draw(pen)
            if pen.getCommands():
                add(f'<path transform="translate({pos} 0)" d="{pen.getCommands()}"/>')
            pos+=glyphs[n].width+40
        add('</g>')

    def line(d,w=.32,color=GOLD,fill="none"):
        add(f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{w}"/>')

    def polar(a,r):
        return f'{r*sin(radians(a)):.3f} {-r*cos(radians(a)):.3f}'

    add('<g id="scale">')
    line(f'M{polar(-150,5.55)} A5.55 5.55 0 1 1 {polar(150,5.55)}',.29)
    for a in range(-150,0,15):
        line(f'M{polar(a,6.17)} L{polar(a,7.15 if a%30==0 else 6.62)}',.32,WHITE if a%30==0 else GOLD)
    line('M0 -6.17 L0 -7.15',.38,WHITE)
    line(f'M{polar(6,6.13)} A6.13 6.13 0 0 1 {polar(150,6.13)} L{polar(150,7.44)} A7.44 7.44 0 0 0 {polar(6,7.44)} Z',.28,GOLD,'url(#hatch)')
    add('</g><g id="knob"><circle r="4.92" fill="#17181a" stroke="#595a58" stroke-width=".16"/><circle r="4.23" fill="#28292b" stroke="#090909" stroke-width=".33"/>')
    line('M0 -4.58 V-1.6',.59,WHITE)
    add('</g><g id="jack"><circle r="4.9" fill="#777873" stroke="#babbb2" stroke-width=".2"/><circle r="4.21" fill="#c7c6bb"/><circle r="3.42" fill="#272829"/><circle r="2.66" fill="#878880"/><circle r="1.85" fill="#060708"/></g></defs>')
    add(f'<rect width="141.9" height="128.5" fill="{BLACK}"/>')
    for x in [7.5,134.5]:
        for y in [3.0,125.5]:
            add(f'<rect class="mount-slot-concept" x="{x-2.5:g}" y="{y-1.6:g}" width="5" height="3.2" rx="1.6" fill="#e6e5de"/>')
    add('<g id="artwork">')
    label(71,6.1,'B:RAID',4.85,18)
    label(19.3,4.7,'INPUTS',2.45,11)
    label(122,4.6,'6 × 6  STEREO',2.1,16,GOLD)
    for x0 in [31,83]:
        for phase in range(3):
            pts=[f'{x0+i*28/124:g} {3.75+1.57*sin(radians(i*6+phase*120)):.3f}' for i in range(125)]
            line('M'+' L'.join(pts),.29)
    for x,side in [(10.5,'L'),(21.5,'R')]:
        label(x,10.25,side,2.4,1.9,GOLD)
    for col,x in enumerate(POT_X,1):
        label(x,9.87,str(col),2.52,2.04)
        for dx in [-1,1]:
            line(f'M{x+dx*2} 8.7 h{dx*3.5}',.26)
    hardware=['<g id="hardware">']
    def control(ref,kind,x,y,label):
        shape='knob' if kind=='pot' else 'jack'
        hardware.append(f'<g id="{ref}" data-kind="{kind}" data-ref="{ref}" data-x-mm="{x:g}" data-y-mm="{y:g}" data-envelope-diameter-mm="10" transform="translate({x:g} {y:g})"><title>{label} — {ref}</title><use xlink:href="#{shape}"/></g>')
    for row,y in enumerate(ROW_Y,1):
        add(f'<rect x="4.4" y="{y-6.1}" width="23.2" height="12.2" rx="6.1" fill="none" stroke="{GOLD}" stroke-width=".42"/>')
        label(30,y+1.35,str(row),2.7,2.12)
        for x in POT_X:
            add(f'<use xlink:href="#scale" x="{x}" y="{y}"/>')
        for side,x in [('L',10.5),('R',21.5)]:
            n=401+2*(row-1)+(side=='R') if row<6 else 421+(side=='R')
            ref=f'J{n}'
            control(ref,'jack',x,y,f'INPUT {row} {side}')
            positions.append([ref,'jack_axis',f'IN_{row}_{side}',row,'',x,y,10])
        for col,x in enumerate(POT_X,1):
            n=401+5*(row-1)+col-1 if row<=5 and col<=5 else (425+row if row<=5 else 430+col)
            ref=f'RV{n}'
            control(ref,'pot',x,y,f'Input {row} to output {col}')
            positions.append([ref,'pot_axis',f'IN_{row}_TO_OUT_{col}',row,col,x,y,10])
    for r,w in [(6.1,.42),(7.16,.33)]:
        add(f'<rect x="{10.5-r}" y="{OUT_Y-r}" width="{121+2*r}" height="{2*r}" rx="{r}" fill="none" stroke="{GOLD}" stroke-width="{w}"/>')
    for channel,x in enumerate(OUT_PAIR_X,1):
        label(x,123.22,str(channel),2.6,2.1)
        for side,dx in [('L',-5.5),('R',5.5)]:
            jx=x+dx
            n=410+channel+5*(side=='R') if channel<6 else 423+(side=='R')
            ref=f'J{n}'
            label(jx,123,side,1.98,1.63,GOLD)
            control(ref,'jack',jx,OUT_Y,f'OUTPUT {channel} {side}')
            positions.append([ref,'jack_axis',f'OUT_{channel}_{side}',channel,'',jx,OUT_Y,10])
    label(71,127.13,'MODUL.ARCORE',2.24,16.5)
    for dy in [-1.35,0,1.35]:
        add(f'<circle cx="60.65" cy="{126+dy}" r=".49" fill="{GOLD}"/>')
    line('M80.55 126.3h1.75l1.45 -1.45',.27)
    add(f'<circle cx="83.85" cy="124.74" r=".48" fill="none" stroke="{GOLD}" stroke-width=".27"/>')
    label(19.3,127,'OUTPUTS',1.98,11)
    line('M28 126 H57 M87 126 H128',.3)
    for x in OUT_PAIR_X[:-1]:
        line(f'M{x+11} 120.63 v2.64',.29)
    add('</g>')
    s.extend(hardware)
    s+=['</g>','</svg>']
    svg='\n'.join(s)+'\n';ET.fromstring(svg)
    (PROJECT/'panel-28hp-concept.svg').write_text(svg)
    buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\n')
    w.writerow(['reference','coordinate_feature','function','input_or_channel','output','x_mm','y_mm','front_envelope_diameter_mm'])
    w.writerows(positions)
    (PROJECT/'panel-28hp-centres.csv').write_text(buf.getvalue())
    print('Generated 36 knob centres, six input pairs at left and six output pairs below.')

if __name__=='__main__':generate()
