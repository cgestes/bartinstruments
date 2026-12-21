#!/usr/bin/python3
"""Make a 1:1 fit gauge and an enlarged rear pad map. Run after verify_fab.py."""
import subprocess
import zipfile

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from verify_fab import OUT, Flash, Line, layer


for name, style in [('Guide', 'Regular'), ('GuideBold', 'Bold')]:
    font = subprocess.check_output(['fc-match', '-f', '%{file}', 'Liberation Sans:style='+style], text=True)
    pdfmetrics.registerFont(TTFont(name, font))

ink, mid, light = '#132A3D', '#435C70', '#CAD6DE'
gold, teal, red = '#E1991D', '#007770', '#B92035'
paper, blue = '#FFFFFF', '#195699'
c = Canvas(str(OUT/'assembly-guide.pdf'), pagesize=A4, invariant=True)
c.setTitle('B:RAID 2.1   /   Fit and assembly')
c.setAuthor('B:RAID')
c.setSubject('Prototype fit gauge and component orientation checklist')
Y = A4[1]


def label(x, y, s, size=10, color=ink, bold=False, centre=False):
    c.setFillColor(HexColor(color))
    c.setFont('GuideBold' if bold else 'Guide', size)
    draw = c.drawCentredString if centre else c.drawString
    draw(x*mm, Y-y*mm, s)


def line(x, y, a, b, color=ink, width=.16):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width*mm)
    c.line(x*mm, Y-y*mm, a*mm, Y-b*mm)


def box(x, y, w, h, color, radius=0):
    c.setFillColor(HexColor(color))
    c.roundRect(x*mm, Y-(y+h)*mm, w*mm, h*mm, radius*mm, stroke=0, fill=1)


def page(n, title, caption):
    label(15, 15, 'B:RAID    /    6 x 6 STEREO MATRIX                                      28 HP      +      PROTOTYPE  2.1', 9, teal, True)
    label(182, 15, f'0{n} / 02', 9, teal, True)
    line(15, 19, 195, 19, teal, .4)
    label(15, 31, title, 21, ink, True)
    label(15, 39, caption, 10, mid)


def note(y, name, text, col=teal):
    label(15, y, name, 10, col, True)
    label(15, y+5, text, 9.5, ink)


page(1, 'Front panel    /    1:1 fit gauge', 'Print on A4 at 100% with scaling disabled. Measure the 100 mm line before checking the rack.')
left, top = (210-141.9)/2, 55
with zipfile.ZipFile(OUT/'braid-2.1-panel-2L.zip') as z:
    profile = layer(z,'.gm1')
    for o in profile:
        if isinstance(o, Line):
            line(left+o.x1,top-o.y1,left+o.x2,top-o.y2)
    c.setStrokeColor(HexColor(ink))
    for x,y,r in {(o.x1+o.cx, o.y1+o.cy, abs(o.cx)) for o in profile if not isinstance(o,Line)}:
        c.circle((left+x)*mm,Y-(top-y)*mm,r*mm)
    for o in layer(z, '-NPTH.drl'):
        x,y = left+min(o.x1,o.x2),top-o.y1
        r = o.aperture.diameter/2
        c.roundRect((x-r)*mm,Y-(y+r)*mm,(abs(o.x2-o.x1)+2*r)*mm,2*r*mm,r*mm)
c.setStrokeColor(HexColor(teal))
c.setDash(2.4,1.8)
c.rect((left+1)*mm,Y-(top+119.25)*mm,140*mm,110*mm)
c.setDash()
label(left, 51, '141.9 x 128.5 mm    /    2 mm FR-4 panel', 9, ink, True)
label(left, 190, 'Dashed outline     140 x 110 mm main board     /     9.25 mm top and bottom setback', 9, teal, True)
for y in (top,top+119.25):
    line(24,y,24,y+9.25)
    for d in (0,9.25):
        line(22,y+d,left,y+d)
    label(15,y+5.6,'9.25',8,ink,True)
note(205, '01    Rail clearance', 'A centred 112 mm rack opening leaves 1 mm at each rail. Confirm the lip and power cable clearance.')
note(221, '02    Check one of each control before soldering', 'Pot holes are 7.2 mm, jack holes 6.2 mm and toggle holes 6.4 mm. Verify nut and washer clearance.')
note(237, '03    Front assembly    /    24 LEDs and 12 guides', 'Green sits above red. Both cathodes face down. Align each guide with its LED pair and the 2.5 mm hole.')
note(253, '04    Bench check', 'Test one row first. Check both polarities, centre mute and residual signal at minimum pot settings.')
line(15,274,115,274,ink,.35)
for x in (15,115):
    line(x,271,x,277,ink,.35)
label(121,275,'100 mm',11,ink,True)
c.showPage()

page(2, 'Rear assembly    /    pin orientation', 'Viewed from the rear with the top edge up. Compare the pad markers with the assembly preview.')
scale = 1.28
def transform(x,y):
    return 105 + (71-x)*scale, 50+(-y-9.25)*scale

box(105-70*scale,50,140*scale,110*scale,'#F1F5F7',1)
with zipfile.ZipFile(OUT/'braid-2.1-main-4L.zip') as z:
    pads = {}
    for o in layer(z,'.gbl'):
        if isinstance(o,Flash) and '.P' in o.attrs:
            ref,pin = o.attrs['.P'][:2]
            pads.setdefault(ref,{})[pin] = o

for ref, group in pads.items():
    ic = ref.startswith('U')
    vca = ic and len(group)==16
    header = ref=='J141'
    diode = ref in ('D101','D102')
    bav = ref.startswith('D7')
    for pin, pad in group.items():
        color = light
        if ic or header:
            color = gold if vca else mid
            if pin=='1':
                color = red
        if (header and pin=='2') or (diode and pin=='1'):
            color = red
        if bav:
            color = blue if pin=='3' else '#8DADC7'
        x,y = transform(pad.x,pad.y)
        (a,b),(u,v) = pad.bounding_box()
        w,h = scale*(u-a),scale*(v-b)
        box(x-w/2,y-h/2,w,h,color,min(w,h)*.15)
    if ic or header:
        x = sum(o.x for o in group.values()) / len(group)
        y = sum(o.y for o in group.values()) / len(group)
        X,Z = transform(x,y)
        c.saveState()
        c.translate(X*mm,Y-Z*mm)
        if abs(group['1'].x - group['2'].x) > .3 and not header:
            c.rotate(90)
        c.setFont('GuideBold', 4.4 if vca else 5.4 if ic else 4.7)
        c.setFillColor(HexColor(ink))
        c.drawCentredString(0, -1.6, ref)
        c.restoreState()
for n, (color, text) in enumerate([(gold,'Hand solder'),(red,'Pin 1 / stripe*'),(blue,'BAV70 pin 3'),(mid,'Assembly IC')]):
    x = 15+n*46
    box(x,198,3,3,color,.3)
    label(x+5,200.8,text,9,ink,True)
note(213, '01    Six gold footprints    /    U600 through U605', 'Fit SSI2164S-TU by hand. Pin 1 faces lower right on all six chips. Solder before mounting the controls.')
note(229, '02    *J141 power header    /    check before connecting power', 'Both bottom pads are -12 V. Pin 1 is lower right. Align the cable red stripe with this pair and the silk.', red)
note(245, '03    *D101 and D102    /    B5819W', 'Both red cathode pads face right. Verify both bands. Use a current-limited dual supply for first power.')
note(261, '04    Other polarity marks', 'Red marks pin 1 on each TSSOP. Blue marks the single common cathode of each three-pad BAV70.')
line(15,274,195,274,light)
label(15,281,'Rear view enlarged to 128%     /     Position references only. Use page 1 for mechanical checks.',9,mid)
c.save()
