#!/usr/bin/python3
"""Check PCB-to-netlist pin mapping, panel alignment, and completed connectivity.
Run KiCad DRC with schematic parity separately; this is not a DRC substitute.
Usage: /usr/bin/python3 verify_pcb.py BOARD NETLIST PANEL_CSV
"""
import collections,csv,math,sys
from pathlib import Path
import pcbnew as k
from verify_matrix import read_netlist,verify

board_path,netlist_path,panel_path=sys.argv[1:]
verify(netlist_path)
components,nets,pins=read_netlist(netlist_path)
b=k.LoadBoard(board_path);b.BuildConnectivity();b.GetConnectivity().RecalculateRatsnest()
fs={f.GetReference():f for f in b.GetFootprints()}
assert len(fs)==len(b.GetFootprints())==294,'Duplicate or missing references'
assert set(fs)==set(components),'Component inventory differs from schematic'
actual={}
for ref,f in fs.items():
    assert f.GetValue()==components[ref].findtext('value'),(ref,'value differs')
    assert f.GetFPID().GetUniStringLibId()==components[ref].findtext('footprint'),(ref,'footprint differs')
    if ref.startswith('RV'):
        tabs=[p for p in f.Pads() if p.GetDrillSize().x==1800000]
        assert len(tabs)==2 and all(p.GetDrillSize().y==1800000 and p.GetNetname()=='GND' for p in tabs)
    for pad in f.Pads():
        if pad.GetNumber():actual[ref,pad.GetNumber()]=pad.GetNetname()
header=fs['J141']
red,=[d for d in b.GetDrawings() if isinstance(d,k.PCB_TEXT) and 'RED' in d.GetText()]
assert red.GetLayer()==k.B_SilkS and red.IsMirrored()
assert red.GetPosition().y>header.FindPadByNumber('1').GetPosition().y>header.FindPadByNumber('9').GetPosition().y
assert actual==pins,'PCB pad net assignments differ from XML netlist'
layers=b.GetCopperLayerCount();assert layers in [2,4],'Unexpected stackup'
rows=list(csv.DictReader(Path(panel_path).open()));assert len(rows)==60
for row in rows:
    ref=row['reference'];f=fs[ref]
    assert not f.IsFlipped() and f.IsLocked(),(ref,'control side or lock changed')
    dx,dy=(7.5,2.5) if ref.startswith('RV') else (0,6.48)
    t=math.radians(f.GetOrientationDegrees());p=f.GetPosition()
    axis=(k.ToMM(p.x)+dx*math.cos(t)+dy*math.sin(t),k.ToMM(p.y)-dx*math.sin(t)+dy*math.cos(t))
    assert math.dist(axis,(float(row['x_mm']),float(row['y_mm'])))<1e-5,(ref,'panel alignment',axis)
for ref in set(fs)-{r['reference'] for r in rows}:assert fs[ref].IsFlipped(),(ref,'expected rear mounting')
assert b.GetConnectivity().GetUnconnectedCount(False)==0,'Unrouted connections remain'
for rail in ('/RAW_NEG','/RAW_POS','+12V','-12V'):
    tracks=[t for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetNetname()==rail]
    assert tracks and all(t.GetWidth()>=k.FromMM(.5) for t in tracks),rail
for ref in ['D101','D102']:
    assert fs[ref].FindPadByNumber('1').GetPosition().x<fs[ref].GetPosition().x,ref
planes=[z for z in b.Zones() if not z.GetIsRuleArea()]
expected={k.F_Cu,k.B_Cu} | ({k.In1_Cu} if layers==4 else set())
assert {z.GetLayer() for z in planes}==expected
if layers==4:
    assert all(t.GetNetname()=='GND' for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetLayer()==k.In1_Cu),'Signal routed on reserved ground layer'
assert all(z.GetNetname()=='GND' and z.IsFilled() for z in planes),'Ground planes missing or unfilled'
print(f'PASS: all 294 PCB components and {len(actual)} unique named pins match the schematic; all 60 controls match the panel; {layers}-layer routing has zero unconnected items and filled ground pours.')
