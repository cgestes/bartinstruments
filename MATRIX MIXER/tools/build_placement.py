#!/usr/bin/python3
"""Build a placement draft from the checked XML netlist and panel axes.
Run with KiCad's system Python. Outputs remain in the supplied work directory.
"""
from pathlib import Path
import argparse,collections,csv,json,math,re,xml.etree.ElementTree as ET
import pcbnew as k
P=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('work_directory',type=Path)
parser.add_argument('--layers',type=int,choices=[2,4],default=4)
args=parser.parse_args()
W=args.work_directory;W.mkdir(parents=True,exist_ok=True)
root=ET.parse(W/'matrix.xml').getroot()
components={c.get('ref'):c for c in root.find('components')}
pin_net={};net_nodes={}
for n in root.find('nets'):
    net_nodes[n.get('name')]=[(p.get('ref'),p.get('pin')) for p in n]
    for key in net_nodes[n.get('name')]:pin_net[key]=n.get('name')
# Always create a separate draft; never modify the routed project board.
board=k.BOARD();board.SetCopperLayerCount(args.layers)
if args.layers==4:
    enabled=board.GetEnabledLayers();enabled.AddLayer(k.In1_Cu);enabled.AddLayer(k.In2_Cu);board.SetEnabledLayers(enabled)
    board.SetLayerType(k.In1_Cu,k.LT_POWER)
settings=board.GetDesignSettings();settings.m_MinClearance=k.FromMM(0.15);settings.m_CopperEdgeClearance=k.FromMM(0.3)
ns=settings.m_NetSettings;default=ns.GetDefaultNetclass()
default.SetClearance(k.FromMM(0.15));default.SetTrackWidth(k.FromMM(0.2));default.SetViaDiameter(k.FromMM(0.5));default.SetViaDrill(k.FromMM(0.3))
power=k.NETCLASS('Power');power.SetClearance(k.FromMM(0.15));power.SetTrackWidth(k.FromMM(0.5));power.SetViaDiameter(k.FromMM(0.6));power.SetViaDrill(k.FromMM(0.3))
ns.SetNetclass('Power',power)
nets={}
for n in root.find('nets'):
    name=n.get('name');net=k.NETINFO_ITEM(board,name,int(n.get('code')));board.Add(net);nets[name]=net
    if name in ['+12V','-12V','/RAW_POS','/RAW_NEG']:
        net.SetNetClass(power)
        ns.SetNetclassPatternAssignment(name,'Power')
mm=lambda point:(k.ToMM(point.x),k.ToMM(point.y))
vec=lambda x,y:k.VECTOR2I(k.FromMM(x),k.FromMM(y))
root_uuid=re.search(r'\(uuid "([^"]+)"', (P/'(400) MATRIX MIXER.kicad_sch').read_text())[1]
footprints={}
for ref,c in components.items():
    lib,name=c.findtext('footprint').split(':',1)
    directory=P/(lib+'.pretty') if lib=='Matrix_Mixer_Controls' else Path('/usr/share/kicad/footprints')/(lib+'.pretty')
    fp=k.FootprintLoad(str(directory),name);assert fp is not None,(ref,lib,name)
    fp.SetReference(ref);fp.SetValue(c.findtext('value'));fp.SetFPIDAsString(c.findtext('footprint'))
    fp.SetPath(k.KIID_PATH('/'+root_uuid+'/'+c.findtext('tstamps').split()[0]))
    fp.Value().SetVisible(False);fp.Reference().SetVisible(False)
    fp.Reference().SetTextSize(vec(0.8,0.8));fp.Reference().SetTextThickness(k.FromMM(0.12))
    for pad in fp.Pads():
        if (ref,pad.GetNumber()) in pin_net:pad.SetNet(nets[pin_net[ref,pad.GetNumber()]])
    board.Add(fp)
    if not ref.startswith('RV') and not (ref.startswith('J') and ref!='J141'):
        fp.Flip(vec(0,0),0);fp.SetOrientationDegrees(0)
    footprints[ref]=fp

# Shared panel datum, with a centered 140 x 110 mm board behind it.
edge=k.PCB_SHAPE(board);edge.SetShape(k.SHAPE_T_RECT);edge.SetStart(vec(1,9.25));edge.SetEnd(vec(141,119.25));edge.SetLayer(k.Edge_Cuts);edge.SetWidth(k.FromMM(0.05));board.Add(edge)
placed=set();known=collections.defaultdict(list)

def bb(item):
    box=item.GetBoundingBox();x,y=mm(box.GetPosition());w,h=mm(box.GetSize());return x,y,x+w,y+h

def merge(boxes):return min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)
def courtyard(fp):
    layer=k.B_CrtYd if fp.IsFlipped() else k.F_CrtYd
    boxes=[bb(g) for g in fp.GraphicalItems() if g.GetLayer()==layer]
    return merge(boxes or [bb(p) for p in fp.Pads()])
def overlap(a,b):return a[0]<b[2] and a[2]>b[0] and a[1]<b[3] and a[3]>b[1]
def expanded(b,d):return b[0]-d,b[1]-d,b[2]+d,b[3]+d
obstacles=[];buckets=collections.defaultdict(set)
def cells(b):
    return ((x,y) for x in range(math.floor(b[0]/3),math.floor(b[2]/3)+1) for y in range(math.floor(b[1]/3),math.floor(b[3]/3)+1))
def add_obstacle(b,ref):
    idx=len(obstacles);obstacles.append((b,ref))
    for cell in cells(b):buckets[cell].add(idx)
def legal(b):
    if b[0]<1.35 or b[2]>140.65 or b[1]<9.60 or b[3]>118.90:return False
    ids=set()
    for cell in cells(b):ids.update(buckets.get(cell,()))
    return all(not overlap(b,obstacles[i][0]) for i in ids)
def register(ref,tht=False):
    fp=footprints[ref];placed.add(ref)
    for pad in fp.Pads():
        if pad.GetNetname():known[pad.GetNetname()].append(mm(pad.GetPosition()))
        if tht:add_obstacle(expanded(bb(pad),0.17),ref)
    if not tht:add_obstacle(courtyard(fp),ref)

axes={}
for row in csv.DictReader((P/'panel-28hp-centres.csv').open()):
    ref=row['reference'];x,y=float(row['x_mm']),float(row['y_mm']);axes[ref]=(x,y)
    dx,dy=(7.5,2.5) if ref.startswith('RV') else (0,6.48)
    fp=footprints[ref]
    angle=180 if ref.startswith('RV') and int(row['output'])>=4 else 0
    fp.SetOrientationDegrees(angle)
    sign=-1 if angle==180 else 1
    fp.SetPosition(vec(x-sign*dx,y-sign*dy));fp.SetLocked(True);register(ref,True)
    if ref.startswith('J'):add_obstacle((x-1.6,y-1.6,x+1.6,y+1.6),ref+' socket axis')
front=[(ref,courtyard(footprints[ref])) for ref in axes]
for i,(ref,b) in enumerate(front):
    assert b[0]>=1 and b[2]<=141 and b[1]>=9.25 and b[3]<=119.25,(ref,'courtyard outside board',b)
    for other,c in front[i+1:]:assert not overlap(b,c),(ref,other,'front courtyard overlap')
for i in range(3):
    ref=f'U{401+i}';fp=footprints[ref];fp.SetPosition(vec(30,26+32*i));assert legal(courtyard(fp)),ref;register(ref)
for i,x in enumerate([39.5,57.5,75.5,93.5,111.5,129.5]):
    ref=f'U{404+i}';fp=footprints[ref];fp.SetPosition(vec(x,98));assert legal(courtyard(fp)),ref;register(ref)

# Search legal back-side positions, scoring short signal connections. Supply and
# ground nets use explicit local targets instead of their board-wide centroids.
rails={'GND','+12V','-12V','/RAW_POS','/RAW_NEG'}

def place(ref,ideal,radius=10,step=0.5):
    fp=footprints[ref];best=None
    candidates=[]
    for dx in range(-int(radius/step),int(radius/step)+1):
        for dy in range(-int(radius/step),int(radius/step)+1):
            x=round((ideal[0]+dx*step)*2)/2;y=round((ideal[1]+dy*step)*2)/2
            if 1<x<141 and 9.25<y<119.25:candidates.append((x,y))
    for angle in [0,90,180,270]:
        fp.SetOrientationDegrees(angle);fp.SetPosition(vec(0,0));box=courtyard(fp)
        offsets=[(pad.GetNetname(),mm(pad.GetPosition())) for pad in fp.Pads() if pad.GetNetname() and pad.GetNetname() not in rails]
        for x,y in candidates:
            moved=(box[0]+x,box[1]+y,box[2]+x,box[3]+y)
            if not legal(moved):continue
            cost=0.35*math.hypot(x-ideal[0],y-ideal[1])
            for net,(px,py) in offsets:
                if known.get(net):cost+=min(math.hypot(x+px-a,y+py-b) for a,b in known[net])
            if best is None or cost<best[0]:best=(cost,x,y,angle)
    if best is None:
        if radius<25:return place(ref,ideal,25,step)
        raise RuntimeError(f'No legal placement for {ref} near {ideal}')
    _,x,y,angle=best;fp.SetOrientationDegrees(angle);fp.SetPosition(vec(x,y));register(ref)
    return x,y

fp=footprints['J141'];fp.SetPosition(vec(84.5,50));assert legal(courtyard(fp));register('J141')
for ref,y in [('D101',36.5),('D102',63.5)]:
    fp=footprints[ref];fp.SetPosition(vec(84.5,y));assert legal(courtyard(fp));register(ref)
print('Power connector:',mm(footprints['J141'].GetPosition()),'angle',footprints['J141'].GetOrientationDegrees(),flush=True)

bypass={}
for i in range(9):
    plus=f'C{421+i}' if i<8 else 'C441';minus=f'C{429+i}' if i<8 else 'C442'
    bypass[plus]=(f'U{401+i}','4');bypass[minus]=(f'U{401+i}','11')
mixing={}
for ref in axes:
    if not ref.startswith('RV'):continue
    for wiper in ['2','5']:
        node=next(p for p in net_nodes[pin_net[ref,wiper]] if p[0]!=ref)
        mixing[node[0]]=(ref,wiper)

def ideal_for(ref):
    fp=footprints[ref]
    if ref in ['C443','C444','C445','C446','C447','C448']:
        i=int(ref[1:])-443;return 3,[(30,58),(57.5,98),(111.5,98)][i//2]
    if ref in bypass:
        u,pin=bypass[ref];pt=mm(footprints[u].FindPadByNumber(pin).GetPosition());return 2,pt
    if ref in mixing:
        pot,wiper=mixing[ref]
        summing_net=pin_net[ref,'2']
        u,pin=next((r,p) for r,p in net_nodes[summing_net] if r.startswith('U'))
        return 4,mm(footprints[u].FindPadByNumber(pin).GetPosition())
    if ref.startswith('D'):
        nodes=net_nodes[pin_net[ref,'2']]
        jack=next(p for p in nodes if p[0].startswith('J'))
        x,y=mm(footprints[jack[0]].FindPadByNumber(jack[1]).GetPosition());return 1,(x+3,y)
    points=[];us=set()
    for pad in fp.Pads():
        net=pad.GetNetname()
        if net and net not in rails:
            points+=known.get(net,[])
            us.update(r for r,p in net_nodes.get(net,[]) if r.startswith('U'))
    if us:
        local=[mm(footprints[u].GetPosition()) for u in us]
        return 3,(sum(x for x,y in local)/len(local),sum(y for x,y in local)/len(local))
    if points:return 5,(sum(x for x,y in points)/len(points),sum(y for x,y in points)/len(points))
    x,y=mm(footprints['J141'].GetPosition());return 5,(x+9,y)
remaining=set(components)-placed
while remaining:
    ranked=sorted((ideal_for(ref)[0],ref) for ref in remaining)
    priority,ref=ranked[0];_,ideal=ideal_for(ref)
    place(ref,ideal,8 if priority<5 else 15)
    remaining.remove(ref)
    if len(remaining)%25==0:print('Placed',len(placed),'of',len(components),flush=True)

board.BuildConnectivity()
assert len(board.GetFootprints())==294
for ref,fp in footprints.items():
    for pad in fp.Pads():
        key=(ref,pad.GetNumber())
        if key in pin_net:assert pad.GetNetname()==pin_net[key],key
if args.layers==4:
    zone=k.ZONE(board);zone.SetLayer(k.In1_Cu);zone.SetNet(nets['GND']);zone.SetZoneName('Dedicated ground plane')
    zone.SetLocalClearance(k.FromMM(.2));zone.SetMinThickness(k.FromMM(.2));zone.SetPadConnection(k.ZONE_CONNECTION_THT_THERMAL)
    zone.SetThermalReliefGap(k.FromMM(.3));zone.SetThermalReliefSpokeWidth(k.FromMM(.3));zone.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    zone.Outline().NewOutline()
    for x,y in [(1.3,9.55),(140.7,9.55),(140.7,118.95),(1.3,118.95)]:zone.Outline().Append(k.FromMM(x),k.FromMM(y))
    board.Add(zone);board.BuildConnectivity()
k.SaveBoard(str(W/'placement.kicad_pcb'),board)
# The router uses 0.15 mm generic clearance; inset its boundary by 0.15 mm
# to preserve the project's 0.30 mm copper-to-board-edge requirement.
edge.SetStart(vec(1.15,9.4));edge.SetEnd(vec(140.85,119.1))
assert k.ExportSpecctraDSN(board,str(W/'matrix.dsn'))
# Prevent same-net vias in paste apertures, including during fanout.
dsn=W/'matrix.dsn'
keep=[]
for fp in footprints.values():
    for pad in fp.Pads():
        if pad.GetDrillSize().x:continue
        x,y,a,b=bb(pad)
        keep.append(f'    (via_keepout "" (rect B.Cu {x*1000:.2f} {-b*1000:.2f} {a*1000:.2f} {-y*1000:.2f}))')
dsn.write_text(dsn.read_text().replace('    (plane GND','\n'.join(keep)+'\n    (plane GND').replace('(width 200)','(width 150)'))
edge.SetStart(vec(1,9.25));edge.SetEnd(vec(141,119.25))
report={'copper_layers':args.layers,'board_panel_bounds_mm':[1,9.25,141,119.25],'component_count':len(footprints),'net_count':len(nets),'control_axes':axes,'placements':{ref:{'x_mm':mm(fp.GetPosition())[0],'y_mm':mm(fp.GetPosition())[1],'angle_deg':fp.GetOrientationDegrees(),'side':'B' if fp.IsFlipped() else 'F'} for ref,fp in footprints.items()}}
(W/'placement.json').write_text(json.dumps(report,indent=2)+'\n')
print('Saved placed board and routing DSN.',flush=True)
