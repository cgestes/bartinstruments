#!/usr/bin/python3
"""Import a local Specctra session and add ground pours and stitching.

Usage: /usr/bin/python3 import_route.py WORK_DIRECTORY
WORK_DIRECTORY must contain placement.kicad_pcb and routed.ses.
The output remains WORK_DIRECTORY/routed.kicad_pcb pending KiCad DRC.
"""
from pathlib import Path
import csv,json,math,sys
import pcbnew as k
P=Path(__file__).resolve().parents[1]
W=Path(sys.argv[1])
vec=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
board=k.LoadBoard(str(W/'placement.kicad_pcb'))
assert k.ImportSpecctraSES(board,str(W/'routed.ses')), 'Specctra import failed'
for item in board.GetTracks():
    if isinstance(item,k.PCB_VIA):
        item.SetFrontTentingMode(k.TENTING_MODE_TENTED);item.SetBackTentingMode(k.TENTING_MODE_TENTED)
board.BuildConnectivity()
print('Imported tracks/vias:',len(board.GetTracks()),flush=True)
gnd=board.FindNet('GND')
zones=[]
for layer in [k.F_Cu,k.B_Cu]:
    z=k.ZONE(board);z.SetLayer(layer);z.SetNet(gnd)
    z.SetZoneName('Ground '+board.GetLayerName(layer))
    z.SetLocalClearance(k.FromMM(.2));z.SetMinThickness(k.FromMM(.3 if layer==k.B_Cu else .2))
    z.SetPadConnection(k.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(k.FromMM(.2 if layer==k.B_Cu else .3));z.SetThermalReliefSpokeWidth(k.FromMM(.3))
    z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    z.Outline().NewOutline()
    for x,y in [(1.3,9.55),(140.7,9.55),(140.7,118.95),(1.3,118.95)]:z.Outline().Append(k.FromMM(x),k.FromMM(y))
    board.Add(z);zones.append(z)
filler=k.ZONE_FILLER(board)
assert filler.Fill(board.Zones()), 'Initial ground fill failed'
# Add stitching only where all signal-layer ground pours have room. Keep away from
# all component pads and existing vias, including pads belonging to ground.
pad_boxes=[]
for fp in board.GetFootprints():
    for pad in fp.Pads():
        box=pad.GetBoundingBox();box.Inflate(k.FromMM(.55));pad_boxes.append(box)
existing_vias=[item.GetPosition() for item in board.GetTracks() if isinstance(item,k.PCB_VIA)]
inner_obstacles=[item.GetEffectiveShape(k.In2_Cu) for item in board.GetTracks() if item.GetNetname()!='GND' and (isinstance(item,k.PCB_VIA) or item.GetLayer()==k.In2_Cu)] if board.GetCopperLayerCount()==4 else []
stitches=[]
for x in range(5,140,10):
    for y in range(14,118,10):
        pos=vec(x,y)
        if any(b.Contains(pos) for b in pad_boxes):continue
        if any(shape.Collide(pos,k.FromMM(.5)) for shape in inner_obstacles):continue
        if any(math.hypot(k.ToMM(p.x-pos.x),k.ToMM(p.y-pos.y))<1 for p in existing_vias):continue
        sample=[pos]+[vec(x+.5*math.cos(i*math.pi/12),y+.5*math.sin(i*math.pi/12)) for i in range(24)]
        if not all(z.HitTestFilledArea(z.GetLayer(),p) for z in zones for p in sample):continue
        via=k.PCB_VIA(board);via.SetPosition(pos);via.SetWidth(k.F_Cu,k.FromMM(.6));via.SetDrill(k.FromMM(.3));via.SetViaType(k.VIATYPE_THROUGH);via.SetLayerPair(k.F_Cu,k.B_Cu);via.SetNet(gnd);via.SetFrontTentingMode(k.TENTING_MODE_TENTED);via.SetBackTentingMode(k.TENTING_MODE_TENTED);board.Add(via);stitches.append((x,y))
assert filler.Fill(board.Zones()), 'Final ground fill failed'

def label(text,x,y,size=.8):
    t=k.PCB_TEXT(board);t.SetText(text);t.SetLayer(k.B_SilkS);t.SetMirrored(True);t.SetTextSize(vec(size,size));t.SetTextThickness(k.FromMM(.12));t.SetPosition(vec(x,y));board.Add(t)
label('-12V / RED',84.5,61.65,.85)
label('b:raid 6x6',84.5,67,1.1)
label('REV 1.2 DRAFT',84.5,69,.8)
for row in csv.DictReader((P/'panel-28hp-centres.csv').open()):
    if row['coordinate_feature']!='jack_axis':continue
    label(row['function'].replace('_',''),float(row['x_mm']),float(row['y_mm'])+.8)
board.BuildConnectivity();board.GetConnectivity().RecalculateRatsnest()
k.SaveBoard(str(W/'routed.kicad_pcb'),board)
report={'tracks':sum(not isinstance(t,k.PCB_VIA) for t in board.GetTracks()),'vias':sum(isinstance(t,k.PCB_VIA) for t in board.GetTracks()),'ground_stitching_vias':len(stitches),'ground_stitch_positions_mm':stitches,'unconnected_after_zone_fill':board.GetConnectivity().GetUnconnectedCount(False)}
(W/'route-summary.json').write_text(json.dumps(report,indent=2)+'\n')
print(report,flush=True)
