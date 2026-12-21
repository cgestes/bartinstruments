#!/usr/bin/python3
"""Read back the prototype ZIPs with gerbonara 1.6.3 and compare to KiCad 9."""
from collections import Counter, defaultdict
import csv
from math import dist
from pathlib import Path
import warnings
import zipfile

import gerbonara as g
from gerbonara.graphic_objects import Flash, Line, Arc
import pcbnew as k

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'jlcpcb'


def rows(name):
    with (OUT/name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def layer(z, suffix):
    file, = [name for name in z.namelist() if name.endswith(suffix)]
    data = z.read(file).decode()
    if suffix.endswith('.drl'):
        # KiCad emits the valid absolute coordinate command after the header.
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
            return g.ExcellonFile.from_string(data).objects
    return g.GerberFile.from_string(data).objects


def xy(point):
    x, y = k.ToMM(point)
    return x, -y


def ends(a, b):
    return tuple(sorted((a, b)))


def tracks(z, board):
    routes, vias = defaultdict(Counter), Counter()
    for t in board.GetTracks():
        if isinstance(t, k.PCB_VIA):
            vias[xy(t.GetPosition())] += 1
            assert k.ToMM(t.GetDrillValue()) == .3
        else:
            routes[t.GetLayerName()][ends(xy(t.GetStart()), xy(t.GetEnd())), k.ToMM(t.GetWidth())] += 1
    assert len(vias) == 1063
    for name, ext in zip(('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'), ('.gtl', '.g1', '.g2', '.gbl')):
        copper = layer(z, ext)
        segments = Counter((ends((o.x1, o.y1), (o.x2, o.y2)), o.aperture.diameter)
                           for o in copper if isinstance(o, Line))
        assert segments == routes[name], (name, (routes[name]-segments).most_common(1))
        assert Counter((o.x, o.y) for o in copper if isinstance(o, Flash) and
                       (o.x, o.y) in vias) == vias
    drills = layer(z, '-PTH.drl')
    # KiCad metric Excellon has three decimal places. Gerber coordinates retain six.
    expected_vias = Counter((round(x,3), round(y,3)) for x,y in vias)
    assert Counter((o.x, o.y) for o in drills if o.aperture.diameter == .3) == expected_vias
    holes, slots = Counter(), Counter()
    for pad in board.GetPads():
        w, h = k.ToMM(pad.GetDrillSize())
        if not w:
            continue
        x, y = xy(pad.GetPosition())
        if w == h:
            holes[round(x,3), round(y,3), w] += 1
        else:
            assert (w, h) == (2.5, 1.3)
            slots[x, y, w, h] += 1
    assert Counter((o.x, o.y, o.aperture.diameter) for o in drills if isinstance(o, Flash)
                   and o.aperture.diameter != .3) == holes
    assert slots == slot_list(drills) and sum(slots.values()) == 18
    print('PASS', sum(sum(v.values()) for v in routes.values()), 'tracks,', len(vias),
          'through vias,', sum(holes.values()), 'round component holes and 18 plated switch slots')


def slot_list(drills):
    return Counter((round((o.x1+o.x2)/2, 5), o.y1, round(abs(o.x2-o.x1)+o.aperture.diameter, 5),
                    o.aperture.diameter) for o in drills if isinstance(o, Line) and o.y1 == o.y2)


def orientation(ref, code, location, pads, library):
    angle = int(location['Rotation'])
    assert angle in (0, 90, 180, 270)
    if code not in library:
        assert len(pads) == 2 and (code == 'C41419044' or ref[0] in 'RC')
        assert (abs(pads['1'].x - pads['2'].x) < .001) == (angle % 180 == 90)
        return
    assert set(pads) == set(library[code])
    for pin, (x, y, w, h) in library[code].items():
        for _ in range(angle // 90):
            x, y, w, h = -y, x, h, w
        if location['Layer'] == 'Bottom':
            x = -x
        x += float(location['Mid X'])
        y += float(location['Mid Y'])
        (x1, y1), (x2, y2) = pads[pin].bounding_box()
        # Axis-aligned pad envelopes, not a solder fillet or lead fit guarantee.
        dx = min(x+w/2, x2)-max(x-w/2, x1)
        dy = min(y+h/2, y2)-max(y-h/2, y1)
        assert dx > 0 and dy > 0 and dx*dy > .80*min(w*h, (x2-x1)*(y2-y1)), (ref, pin, dx, dy)


def assembly(z, board):
    footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
    by_code = {p['LCSC']: p for p in rows('parts.csv')}
    library = defaultdict(dict)
    for row in rows('../validation/supplier-pads.csv'):
        library[row['LCSC']][row['Board pad']] = [float(row[s+' mm']) for s in ('X', 'Y', 'Width', 'Height')]
    bom, cpl = {}, {}
    for line in rows('BOM.csv'):
        code = line['LCSC Part #']
        part = by_code[code]
        assert part['MPN'] == line['Comment']
        refs = line['Designator'].split(',')
        assert len(refs) == int(part['Qty per board'])
        for ref in refs:
            fp = footprints[ref]
            assert fp.GetValue() == part['Value'] and fp.GetFPIDAsString().split(':')[1] == part['Footprint']
            assert ref not in bom
            bom[ref] = code
    for row in rows('CPL.csv'):
        assert row['Designator'] not in cpl
        cpl[row['Designator']] = row
    manual = [r for line in rows('hand-assembly.csv') if line['Item'] != 'Clear light guide'
              for r in line['Locations'].split(',')]
    assert len(manual) == len(set(manual)) == 72 and set(manual) == footprints.keys() - bom.keys()
    assert bom.keys() == cpl.keys() and len(cpl) == 621 and set(bom.values()) == by_code.keys()
    # The same footprints also fit the previous, lower-rated parts.
    for code, mpn, refs in [
        ('C427241', 'ERJPA2F1001X', {f'R{n}' for n in range(501, 511)} | {'R527', 'R528', 'R853'}),
        ('C2873620', 'OPA4991IPWR', {'U401', 'U402', 'U403'}),
    ]:
        assert {ref for ref, part in bom.items() if part == code} == refs, code
        assert by_code[code]['MPN'] == mpn, code
    assert Counter(r['Layer'] for r in cpl.values()) == {'Top':24, 'Bottom':597}
    for side, ext in [('Top', 't'), ('Bottom', 'b')]:
        copper = layer(z, '.g'+ext+'l')
        pads = defaultdict(dict)
        for obj in copper:
            if isinstance(obj, Flash) and '.P' in obj.attrs:
                ref, pin = obj.attrs['.P'][:2]
                pads[ref][pin] = obj
        mask, paste = layer(z, '.g'+ext+'s'), layer(z, '.g'+ext+'p')
        def flashes(objects):
            return Counter((o.attrs['.C'][0], o.x, o.y) for o in objects)
        expected = Counter((f.GetReference(), *xy(p.GetPosition())) for f in footprints.values()
                           for p in f.Pads() if p.GetDrillSize().x or f.IsFlipped() == (side == 'Bottom'))
        assert flashes(mask) == expected
        assert flashes(paste) == Counter({pos:n for pos,n in expected.items() if pos[0] in bom})
        assert Counter((o.attrs['.P'][0], o.x, o.y) for o in copper
                       if isinstance(o, Flash) and '.P' in o.attrs) == expected
        for ref, row in cpl.items():
            if row['Layer'] != side:
                continue
            assert footprints[ref].IsFlipped() == (side == 'Bottom')
            pos = float(row['Mid X']), float(row['Mid Y'])
            assert dist(pos, xy(footprints[ref].GetPosition())) < .0001, ref
            orientation(ref, bom[ref], row, pads[ref], library)
        print('PASS', side, len(mask), 'mask and', len(paste), 'paste openings match copper and placements')
    for n in range(600, 606):
        ref = f'U{n}'
        assert len(pads[ref]) == 16 and ref not in cpl and footprints[ref].GetValue() == 'SSI2164'
    assert pads['J141']['1'].attrs['.N'] == ('/RAW_NEG',)
    assert pads['J141']['10'].attrs['.N'] == ('/RAW_POS',)
    assert pads['J141']['1'].y < pads['J141']['10'].y
    assert sum(isinstance(o, Line) and abs(o.x1-14.75)<4.5 and abs(o.y1+69.65)<.6
               for o in layer(z, '.gbo')) >= 20
    print('PASS', len(by_code), 'order codes,', len(cpl), 'placements,',
          sum(c in library for c in bom.values()),
          'polarized orientations, 96 bare VCA pads and lower negative stripe')


def outlines(z, panel):
    x0, y0, x1, y1 = (0, 0, 141.9, -128.5) if panel else (1, -9.25, 141, -119.25)
    corners = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    profile = layer(z, '.gm1')
    assert Counter(ends((o.x1, o.y1), (o.x2, o.y2)) for o in profile if isinstance(o, Line)) == Counter(
        ends(a,b) for a,b in zip(corners, corners[1:]+corners[:1]))
    if not panel:
        assert len(profile) == 4
        return
    radius = {'jack_axis': 3.1, 'pot_axis': 3.6, 'switch_axis': 3.2, 'light_pipe': 1.25}
    wanted = Counter()
    for row in rows('../centres.csv'):
        wanted[float(row['x_mm']), -float(row['y_mm']), radius[row['coordinate_feature']]] += 2
    assert Counter((round(o.x1+o.cx, 5), round(o.y1+o.cy, 5), round(abs(o.cx), 5))
                   for o in profile if isinstance(o, Arc)) == wanted
    assert slot_list(layer(z, '-NPTH.drl')) == Counter((x,y,5.,3.2)
            for x in (7.5, 134.5) for y in (-3., -125.5))
    assert len(layer(z, '.gtl')) == 284 and len(layer(z, '.gts')) == 326 and layer(z, '.gto')
    print('PASS 140 x 110 main, 141.9 x 128.5 panel, 78 apertures and four NPTH rack slots')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Checks require Python assertions')
    board = k.LoadBoard(str(ROOT/'Braid2.kicad_pcb'))
    with zipfile.ZipFile(OUT/'braid-2.1-main-4L.zip') as main, zipfile.ZipFile(OUT/'braid-2.1-panel-2L.zip') as panel:
        assert main.testzip() is None and panel.testzip() is None
        tracks(main, board)
        assembly(main, board)
        outlines(main, False)
        outlines(panel, True)
