#!/usr/bin/python3
"""Build the B:RAID 2.1 prototype uploads with KiCad 9 and its Python bindings."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import zipfile

import pcbnew as k

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'jlcpcb'
VCA = {f'U{n}' for n in range(600, 606)}
# Supplier 0 degree footprint relative to KiCad, checked in verify_fab.py.
ADJUST = {'C2057264': 270, 'C2873620': 270, 'C7430196': 270, 'C492446': 270, 'C2501': 180}
MANUAL = {
    'SSI2164': ('SSI2164S-TU', 'SOIC-16 narrow, 1.27 mm pitch. Pin 1 lower right in rear view.'),
    'A10k': ('Alpha RD902F-40-00D dual A10k', 'Confirm taper, shaft and panel height on sample.'),
    'Jack': ('QingPu WQP-PJ398SM', 'Confirm bushing, normal contact and stack height.'),
    'MTS-103': ('MTS-103 SPDT ON-OFF-ON', 'Maintained, three pins. Check lever direction and lug fit.'),
}


def csv_out(name, header, rows):
    with (OUT/name).open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def placement(board):
    with (OUT/'parts.csv').open(newline='') as file:
        parts = {(row['Value'], row['Footprint']): row for row in csv.DictReader(file)}
    by_part, manual, cpl = defaultdict(list), defaultdict(list), []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref, value = fp.GetReference(), fp.GetValue()
        if ref in VCA:
            assert fp.IsFlipped() and value == 'SSI2164' and fp.GetOrientationDegrees() == 0
            manual[value].append(ref)
            continue
        if any(p.GetDrillSize().x for p in fp.Pads()):
            assert not fp.IsFlipped()
            manual['Jack' if ref.startswith('J') else value].append(ref)
            continue
        key = value, fp.GetFPIDAsString().split(':')[1]
        part = parts[key]
        by_part[key].append(ref)
        x, y = k.ToMM(fp.GetPosition())
        angle = fp.GetOrientationDegrees()
        assert angle % 90 == 0
        if fp.IsFlipped():
            angle = 180 - angle
        rotation = (int(angle) + ADJUST.get(part['LCSC'], 0)) % 360
        cpl.append([ref, f'{x:.4f}', f'{-y:.4f}', 'Bottom' if fp.IsFlipped() else 'Top', rotation])
    assert Counter(row[3] for row in cpl) == {'Top': 24, 'Bottom': 597}
    assert {name: len(refs) for name, refs in manual.items()} == {
        'SSI2164': 6, 'A10k': 36, 'Jack': 24, 'MTS-103': 6}
    bom = []
    for key, part in parts.items():
        refs = by_part[key]
        assert len(refs) == int(part['Qty per board']), key
        footprint = key[1].replace('TSSOP14_Pin1', 'TSSOP-14_4.4x5mm_P0.65mm')
        bom.append([part['MPN'], ','.join(refs), footprint, part['LCSC']])
    csv_out('BOM.csv', ['Comment', 'Designator', 'Footprint', 'LCSC Part #'], bom)
    csv_out('CPL.csv', ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'], cpl)
    rows = [[item, len(manual[key]), ','.join(manual[key]), note]
            for key, (item, note) in MANUAL.items()]
    rows.append(['Clear light guide', 12, 'Input 1-6 and output 1-6', 'See mechanical/guide.step.'])
    csv_out('hand-assembly.csv', ['Item', 'Qty per board', 'Locations', 'Check'], rows)


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def plots(work, panel):
    name = 'Panel2' if panel else 'Braid2'
    pcb = name + '.kicad_pcb'
    folder = work / name
    layers = 'F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts'
    if not panel:
        layers += ',In1.Cu,In2.Cu,B.Silkscreen,F.Paste,B.Paste'
    run('kicad-cli', 'pcb', 'export', 'gerbers', '--layers', layers, '-o', folder, pcb)
    run('kicad-cli', 'pcb', 'export', 'drill', '--excellon-separate-th', '-o', folder, pcb)
    if not panel:
        # Only change the stencil. Strip exactly 16 fully specified flashes per
        # hand-placed SOIC and fail closed if KiCad changes its X2 encoding.
        paste, = folder.glob('*.gbp')
        data = paste.read_text()
        for ref in VCA:
            block = rf'(?m)^%TO\.C,{ref}\*%\n(?:X-?\d+Y-?\d+D03\*\n){{16}}%TD\*%\n'
            data, removed = re.subn(block, '', data)
            assert removed == 1, ref
        paste.write_text(data)
    drill = '-NPTH.drl' if panel else '-PTH.drl'
    empty = folder/(name + ('-PTH.drl' if panel else '-NPTH.drl'))
    assert not re.search(r'(?m)^[XYT]\d', empty.read_text())
    files = [p for p in sorted(folder.iterdir()) if p.suffix != '.gbrjob' and p != empty]
    assert len(files) == (7 if panel else 12) and (folder/(name+drill)) in files
    archive = 'braid-2.1-panel-2L.zip' if panel else 'braid-2.1-main-4L.zip'
    with zipfile.ZipFile(OUT/archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for path in files:
            z.write(path, path.name)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Checks require Python assertions')
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        run('kicad-cli', 'sch', 'erc', '--exit-code-violations', '-o', work/'erc.txt', 'Braid2.kicad_sch')
        run('kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
            '-o', work/'board.xml', 'Braid2.kicad_sch')
        run('/usr/bin/python3', 'verify_matrix.py', work/'board.xml')
        run('/usr/bin/python3', 'verify_fit.py')
        for name, opts in [('Braid2', ['--schematic-parity', '--all-track-errors']), ('Panel2', [])]:
            run('kicad-cli', 'pcb', 'drc', '--exit-code-violations', *opts, '-o',
                work/(name+'.txt'), name+'.kicad_pcb')
        placement(k.LoadBoard(str(ROOT/'Braid2.kicad_pcb')))
        plots(work, False)
        plots(work, True)
