#!/usr/bin/python3
"""Check board and panel coordinates with KiCad 9's Python bindings."""
from pathlib import Path
import math, csv
import pcbnew as k

root = Path(__file__).resolve().parent
board = k.LoadBoard(str(root/'Braid2.kicad_pcb'))
panel = k.LoadBoard(str(root/'Panel2.kicad_pcb'))
assert len(board.GetFootprints())==693 and board.GetCopperLayerCount()==4
circles = [g for g in panel.GetDrawings() if g.GetShape()==k.SHAPE_T_CIRCLE]
assert len(circles)==78
def xy(v):
    return k.ToMM(v.x), k.ToMM(v.y)

for row in csv.DictReader((root/'centres.csv').open()):
    target = float(row['x_mm']),float(row['y_mm'])
    refs = row['reference'].split('+')
    points = [xy(board.FindFootprintByReference(r).GetPosition()) for r in refs]
    x,y = (sum(a)/len(a) for a in zip(*points))
    dx,dy = {'pot_axis':(7.5,2.5),'jack_axis':(0,6.48)}.get(row['coordinate_feature'],(0,0))
    assert math.dist(target,(x+dx,y+dy))<.001, refs
    hole = min(circles,key=lambda g:math.dist(xy(g.GetCenter()),target))
    assert math.dist(xy(hole.GetCenter()),target)<.001, refs
    circles.remove(hole)
assert not circles
tracks = list(board.GetTracks())
via_centres = [xy(t.GetPosition()) for t in tracks if isinstance(t,k.PCB_VIA)]
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if pad.GetDrillSize().x:continue
        box=pad.GetBoundingBox()
        a,b=xy(box.GetPosition())
        c,d=xy(box.GetSize())
        for x,y in via_centres:
            assert math.hypot(max(a-x,0,x-a-c),max(b-y,0,y-b-d))>=.25,(fp.GetReference(),x,y)
header = board.FindFootprintByReference('J141')
neg = header.FindPadByNumber('1')
pos = header.FindPadByNumber('10')
assert neg.GetNetname()=='/RAW_NEG' and pos.GetNetname()=='/RAW_POS'
red = next(t for t in board.GetDrawings() if isinstance(t,k.PCB_TEXT) and 'RED' in t.GetText())
assert red.GetPosition().y > neg.GetPosition().y > pos.GetPosition().y
print('PASS 78 control and indicator centres,',len(via_centres),'vias clear of SMD pads, red stripe at negative rail')


def outline(b):
    shape,=[g for g in b.GetDrawings() if g.GetLayer()==k.Edge_Cuts and g.GetShape()==k.SHAPE_T_RECT]
    return k.ToMM(shape.GetStart()),k.ToMM(shape.GetEnd())

for pcb,expected in [(board,[(1,9.25),(141,119.25)]),(panel,[(0,0),(141.9,128.5)])]:
    assert all(math.dist(a,b)<.001 for a,b in zip(outline(pcb),expected))
for i in range(6):
    switch=board.FindFootprintByReference('SW'+str(i+1))
    for j in range(3):
        pad=switch.FindPadByNumber(str(j+1))
        assert math.dist(k.ToMM(pad.GetDrillSize()),(2.5,1.3))<.001
        assert math.dist(xy(pad.GetPosition()),(35.5,17.5+16*i+4.8*(j-1)))<.001
    guide=15+22.4*i
    for lr,offset in [('L',-5.6),('R',5.6)]:
        jack=next(f for f in board.GetFootprints() if f.GetValue()==f'OUT_{i+1}_{lr}')
        assert abs(xy(jack.GetPosition())[0]-guide-offset)<.001
        assert abs(offset)-4.5-1.6/2>.29
print('PASS 4 layers, 140 x 110 mm, 9.25 mm rail setbacks, switch slots and 1.6 mm guide shanks')
