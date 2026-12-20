#!/usr/bin/env python3
"""Generate the 28 HP panel concept and schematic-linked control centres."""
from pathlib import Path
import csv
import io
import xml.etree.ElementTree as ET

PROJECT=Path(__file__).resolve().parents[1]
WIDTH,HEIGHT=142.0,128.5
POT_X=[39.5+18.0*c for c in range(6)]
ROW_Y=[18.0+16.0*r for r in range(6)]
OUT_PAIR_X=[16.0+22.0*c for c in range(6)]
OUT_Y=112.5

def generate():
    positions=[]
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH:g}mm" height="{HEIGHT:g}mm" viewBox="0 0 {WIDTH:g} {HEIGHT:g}" role="img" aria-labelledby="title desc">',
       '<title id="title">b:raid 6×6 stereo matrix — 28 HP, paired input column</title>',
       '<desc id="desc">Panel envelope 142 by 128.5 mm. Six L/R input pairs down the left, aligned with six knob rows. Thirty-six ten-millimetre knobs at 18 by 16 mm pitch. Six L/R output pairs along the bottom. Coordinates mark shaft and socket axes. Concept only, not a drilling drawing.</desc>',
       '<rect x="0.25" y="0.25" width="141.5" height="128" rx="0.8" fill="#202925" stroke="#111a16" stroke-width="0.5"/>',
       '<g font-family="DejaVu Sans, sans-serif" text-anchor="middle">']
    def text(x,y,label,size=2.0,fill='#eee9da',weight='normal'):
        s.append(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{fill}" font-weight="{weight}">{label}</text>')
    def control(ref,kind,x,y,label):
        s.append(f'<g id="{ref}" data-kind="{kind}" data-ref="{ref}" data-x-mm="{x:g}" data-y-mm="{y:g}" data-envelope-diameter-mm="10" transform="translate({x:g} {y:g})"><title>{label} — {ref}</title>')
        if kind=='pot':
            s.append('<circle r="4.85" fill="#d5d4c6" stroke="#f2f0e2" stroke-width="0.3"/><circle r="4.05" fill="#bbbcae"/><path d="M 0 -4.25 V -1.6" stroke="#27372c" stroke-width="0.6" stroke-linecap="round"/>')
        else:
            s.append('<circle r="4.85" fill="#aab1a9" stroke="#e1e3dc" stroke-width="0.3"/><circle r="3" fill="#1a211e" stroke="#727f74" stroke-width="0.3"/><circle r="1.75" fill="#070d09"/>')
        s.append('</g>')
    for x in [7.5,134.5]:
        for y in [3.0,125.5]:
            s.append(f'<rect class="mount-slot-concept" x="{x-2.5:g}" y="{y-1.6:g}" width="5" height="3.2" rx="1.6" fill="#eee9da"/>')
    text(16,6.6,'INPUTS',2.0,weight='bold')
    text(85,6.6,'b:raid / 6 × 6 STEREO MATRIX',2.5,weight='bold')
    s.append('<rect x="5.1" y="12.5" width="21.8" height="91" rx="1" fill="#2b3830"/>')
    for side,x in [('L',10.5),('R',21.5)]:text(x,11.3,side,2.0)
    for col,x in enumerate(POT_X,1):
        text(x,11.3,f'OUT {col}',2.0,fill='#d8b46a')
        s.append(f'<path d="M {x:g} 13 V 103" fill="none" stroke="#37473b" stroke-width="0.18"/>')
    for row,y in enumerate(ROW_Y,1):
        s.append(f'<path d="M 30 {y:g} H 136" fill="none" stroke="#516153" stroke-width="0.25"/>')
        text(2.6,y+0.65,str(row),2.0)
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
    s.append(f'<rect x="5.1" y="{OUT_Y-7:g}" width="131.8" height="12.5" rx="1" fill="#37382b"/>')
    text(2.6,OUT_Y+0.6,'OUT',1.65,fill='#d8b46a',weight='bold')
    for channel,x in enumerate(OUT_PAIR_X,1):
        for side,dx in [('L',-5.5),('R',5.5)]:
            jx=x+dx
            n=410+channel+5*(side=='R') if channel<6 else 423+(side=='R')
            ref=f'J{n}'
            text(jx,OUT_Y-5.8,f'{channel}{side}',1.8,fill='#d8b46a')
            control(ref,'jack',jx,OUT_Y,f'OUTPUT {channel} {side}')
            positions.append([ref,'jack_axis',f'OUT_{channel}_{side}',channel,'',jx,OUT_Y,10])
    text(71,125.8,'b:art instruments / 28 HP',2.0)
    s+=['</g>','</svg>']
    svg='\n'.join(s)+'\n';ET.fromstring(svg)
    (PROJECT/'panel-28hp-concept.svg').write_text(svg)
    buf=io.StringIO(newline='');w=csv.writer(buf,lineterminator='\n')
    w.writerow(['reference','coordinate_feature','function','input_or_channel','output','x_mm','y_mm','front_envelope_diameter_mm'])
    w.writerows(positions)
    (PROJECT/'panel-28hp-centres.csv').write_text(buf.getvalue())
    print('Generated 36 knob centres, six input pairs at left and six output pairs below.')

if __name__=='__main__':generate()
