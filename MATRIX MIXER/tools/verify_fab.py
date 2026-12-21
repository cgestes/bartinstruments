"""Audit Rev 1.2 JLCPCB exports using gerbonara 1.6.3 and shapely 2.x."""
from pathlib import Path
from collections import Counter, defaultdict
from math import dist
import csv
import zipfile

import gerbonara as g
from shapely.geometry import Point, Polygon, box
from shapely import STRtree

root = Path(__file__).resolve().parents[1]
folder = root / 'jlcpcb'


def layer(archive, suffix):
    name, = [name for name in archive.namelist() if name.endswith(suffix)]
    return g.GerberFile.from_string(archive.read(name).decode()).objects


def aperture(flash):
    # KiCad exports roundrects as a centre polygon, corner circles and strips.
    parts = list(flash.to_primitives())
    if len(parts) == 1:
        if isinstance(flash.aperture, g.apertures.CircleAperture):
            return Point(flash.x, flash.y).buffer(flash.aperture.diameter / 2, quad_segs=64)
        assert isinstance(flash.aperture, g.apertures.RectangleAperture)
        lo, hi = flash.bounding_box()
        return box(*lo, *hi)
    assert len(parts) == 9
    return Polygon(parts[0].outline).buffer(parts[1].r, quad_segs=64)


def read_csv(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


main = zipfile.ZipFile(folder / 'braid-6x6-main-4L.zip')
panel = zipfile.ZipFile(folder / 'braid-28hp-panel-2L-fit-check.zip')
assert main.testzip() is None and panel.testzip() is None
paste = layer(main, '.gbp')
mask = layer(main, '.gbs')
drills = g.ExcellonFile.from_string(main.read('braid-PTH.drl').decode()).objects
vias = [d for d in drills if d.aperture.diameter == 0.3]
assert len(paste) == 584 and len(mask) == len(paste) + 360 and vias
for pads in [paste, mask]:
    outlines = [aperture(f) for f in pads]
    tree = STRtree(outlines)
    def gap(v):
        centre = Point(v.x, v.y)
        return centre.distance(outlines[tree.nearest(centre)]) - v.aperture.diameter / 2
    distance = min(map(gap, vias))
    assert distance >= 0.1, distance
    print(f'Minimum drill edge to {len(pads)} openings: {distance:.3f} mm')

centres = defaultdict(list)
for f in paste:
    centres[f.attrs['.C'][0]].append((f.x, f.y))
bom = read_csv(folder / 'BOM.csv')
refs = [r for row in bom for r in row['Designator'].split(',')]
cpl = read_csv(folder / 'CPL.csv')
assert sorted(refs) == sorted(centres) == sorted(row['Designator'] for row in cpl)
assert len(cpl) == 234 and all(row['LCSC Part #'] for row in bom)
for row in cpl:
    pads = centres[row['Designator']]
    centre = [sum(v)/len(v) for v in zip(*pads)]
    assert row['Layer'] == 'Bottom' and dist(centre, [float(row[k]) for k in ('Mid X','Mid Y')]) < .001
    if len(pads) == 2:
        assert (abs(pads[0][0]-pads[1][0]) < .001) == (int(row['Rotation']) % 180 == 90)
stripe = [obj for obj in layer(main, '.gbo') if 80 < getattr(obj, 'x1', 0) < 89
          and -62.25 < obj.y1 < -61.05]
assert len(stripe) >= 20 and max(y for x,y in centres['J141']) < 0

axes = read_csv(root / 'panel-28hp-centres.csv')
arcs = Counter((round(o.x1+o.cx,4), round(-o.y1-o.cy,4), abs(o.cx))
               for o in layer(panel, '.gm1') if hasattr(o, 'cx'))
expected = Counter()
tabs = set()
for row in axes:
    x,y = float(row['x_mm']),float(row['y_mm'])
    pot = row['reference'].startswith('RV')
    expected[x,y,3.6 if pot else 3.1] += 2
    if pot:
        tabs.update([(x,y-4.75),(x,y+4.75)])
assert arcs == expected and len(arcs) == 60
assert {(d.x,-d.y) for d in drills if d.aperture.diameter == 1.8} == tabs and len(tabs) == 72
print(f'PASS: {len(vias)} vias, {len(drills)} drills, 234 placements, 60 cutouts, 72 round frame holes')
