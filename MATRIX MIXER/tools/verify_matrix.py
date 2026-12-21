#!/usr/bin/env python3
"""Check the 6x6 stereo signal paths in a KiCad XML netlist (stdlib only).

Usage: python verify_matrix.py matrix.xml [--baseline original-5x5.xml]
"""
import argparse
from collections import Counter
import re
import xml.etree.ElementTree as ET


def read_netlist(path):
    root = ET.parse(path).getroot()
    components = {c.attrib['ref']: c for c in root.find('components')}
    nets = {n.attrib['name']: {(p.attrib['ref'], p.attrib['pin']) for p in n} for n in root.find('nets')}
    pins = {}
    for name, members in nets.items():
        for pin in members:
            assert pin not in pins, f'{pin} appears on multiple nets'
            pins[pin] = name
    return components, nets, pins


def verify(path, baseline=None):
    components, nets, pins = read_netlist(path)
    counts = Counter(re.match(r'\D+', ref)[0] for ref in components)
    assert counts == {'R':146,'C':52,'D':26,'J':25,'RV':36,'U':9}, counts

    def value(ref):
        return components[ref].findtext('value')

    def net(ref, pin):
        return pins[ref, str(pin)]

    def same(a, b):
        assert net(*a) == net(*b), f'{a} and {b} should connect'

    def between(prefix, val, n1, n2):
        assert n1 != n2, f'Shorted endpoints for {prefix} {val}'
        return [ref for ref in components if re.fullmatch(prefix+r'\d+', ref)
                and value(ref) == val and {net(ref,'1'),net(ref,'2')} == {n1,n2}]

    def one_between(prefix, val, n1, n2):
        matches = between(prefix,val,n1,n2)
        assert len(matches) == 1, (prefix,val,n1,n2,matches)
        return matches[0]

    matrix = [[f'RV{401+5*r+c}' for c in range(5)]+[f'RV{426+r}'] for r in range(5)]
    matrix.append([f'RV{431+c}' for c in range(6)])
    input_amplifiers = [
        [('U401',8,9,10),('U401',7,6,5)],
        [('U401',1,2,3),('U401',14,13,12)],
        [('U402',8,9,10),('U402',7,6,5)],
        [('U402',1,2,3),('U402',14,13,12)],
        [('U403',7,6,5),('U403',1,2,3)],
        [('U403',8,9,10),('U403',14,13,12)],
    ]
    gnd = net('J141',3)
    assert gnd == 'GND'
    signal_nets, summing_nets, wiper_nets = set(),set(),set()
    mixing_resistors = set()
    for row in range(6):
        jacks = [f'J{401+2*row}',f'J{402+2*row}'] if row<5 else ['J421','J422']
        same((jacks[0],'T'),(jacks[1],'TN'))
        assert net(jacks[0],'TN')==gnd
        for side, (bottom,wiper,top) in enumerate([(1,2,3),(4,5,6)]):
            amp,out,minus,plus = input_amplifiers[row][side]
            source = net(amp,out)
            signal_nets.add(source)
            same((amp,out),(amp,minus))
            assert nets[source] == {(amp,str(out)),(amp,str(minus))} | {(ref,str(top)) for ref in matrix[row]}
            assert net(jacks[side],'S') == gnd
            assert value(jacks[side]) == f'IN_{row+1}_{"LR"[side]}'
            one_between('R','2k',net(jacks[side],'T'),net(amp,plus))
            one_between('R','1M',net(amp,plus),gnd)
            one_between('D','BV12C',net(jacks[side],'T'),gnd)
            for col, pot in enumerate(matrix[row]):
                assert value(pot) == 'A10k'
                assert net(pot,bottom) == gnd
                assert net(pot,top) == source
                wiper_net = net(pot,wiper)
                wiper_nets.add(wiper_net)
                load = nets[wiper_net] - {(pot,str(wiper))}
                assert len(load) == 1, (pot,wiper,load)
                resistor,pin = next(iter(load))
                assert re.fullmatch(r'R\d+',resistor) and value(resistor)=='10k'
                assert resistor not in mixing_resistors
                mixing_resistors.add(resistor)
                other = '2' if pin=='1' else '1'
                summing = (f'U{404+col}',2 if side==0 else 6)
                same((resistor,other),summing)
                summing_nets.add(net(*summing))
    assert len(signal_nets)==12 and len(summing_nets)==12
    assert len(wiper_nets)==72 and len(mixing_resistors)==72
    assert not (signal_nets & summing_nets or signal_nets & wiper_nets or summing_nets & wiper_nets)
    for col in range(6):
        amp = f'U{404+col}'
        for side,(splus,sminus,sout,rplus,rminus,rout) in enumerate([(3,2,1,12,13,14),(5,6,7,10,9,8)]):
            assert net(amp,splus)==gnd and net(amp,rplus)==gnd
            summer, intermediate, restore, output = (net(amp,p) for p in [sminus,sout,rminus,rout])
            feedback = one_between('R','10k',summer,intermediate)
            cap = one_between('C','100p',summer,intermediate)
            assert len(nets[summer])==9, (amp,side,nets[summer])  # 6 sends + Rf + Cf + op-amp input
            one_between('R','10k',intermediate,restore)
            one_between('R','10k',restore,output)
            one_between('C','100p',restore,output)
            jack = f'J{411+col+5*side}' if col<5 else ['J423','J424'][side]
            assert value(jack) == f'OUT_{col+1}_{"LR"[side]}'
            one_between('R','1k',output,net(jack,'T'))
            one_between('D','BV12C',net(jack,'T'),gnd)
            assert net(jack,'S')==gnd
            assert nets[net(jack,'TN')]=={(jack,'TN')}
    for ref in [f'U{n}' for n in range(401,410)]:
        assert value(ref)=='OPA1679'
        assert net(ref,4)=='+12V' and net(ref,11)=='-12V'
        assert all((ref,str(pin)) in pins for pin in range(1,15))
    # Pin 1 is the cathode. Each raw supply must end at one diode.
    for raw, pair, diode, rawpin, rail in [('/RAW_NEG',[1,2],'D102',1,'-12V'),('/RAW_POS',[9,10],'D101',2,'+12V')]:
        assert nets[raw]=={('J141',str(p)) for p in pair}|{(diode,str(rawpin))}
        assert value(diode)=='B5819W' and net(diode,3-rawpin)==rail
        assert len(between('C','10u 35V',rail,gnd))==3
    for pin in range(3,9): assert net('J141',pin)==gnd

    # Nine local bypasses plus the original connector bypass on each rail.
    assert len(between('C','100n','+12V',gnd))==10
    assert len(between('C','100n','-12V',gnd))==10

    if baseline:
        old_components, old_nets, old_pins = read_netlist(baseline)
        assert set(old_components) <= set(components)
        for ref,c in old_components.items():
            for field in ['value','footprint']:
                expected=c.findtext(field)
                if ref=='J141':
                    expected='BH254VS-10P' if field=='value' else 'Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical_SMD'
                if ref.startswith('R') and c.findtext('value')=='100':
                    expected='2k' if field=='value' else 'Resistor_SMD:R_0603_1608Metric'
                if field=='footprint':
                    expected={'b-art_eurorack:Alpha9mmDUALGANG wave4': 'Matrix_Mixer_Controls:Potentiometer_Alpha_RD902F-40-00D_Dual_Vertical_Grounded', 'b-art_eurorack:THONKICONN MONO wave5': 'Matrix_Mixer_Controls:Jack_3.5mm_QingPu_WQP-PJ398SM_Vertical_CircularHoles'}.get(expected,expected)
                assert components[ref].findtext(field)==expected, (ref,field)
        # U403 C/D positive inputs move from ground to the sixth input pair.
        retained = set(old_pins)-{('U403','10'),('U403','12')}
        retained-={('J141',str(p)) for p in (1,2,9,10)}
        retained-={(f'J{p}','TN') for p in (401,403,405,407,409)}
        def projected(groups):
            return {frozenset(members & retained) for members in groups.values() if members & retained}
        assert projected(old_nets)==projected(nets), 'Existing connections changed beyond the two reused spare inputs'
    print('PASS: 294 components; 36 stereo / 72 mono crosspoints; 12 input buffers; 12 two-stage outputs; normalled inputs; 9 powered quads with rail bypasses.')
    if baseline:
        print('PASS: baseline preserved outside documented protection, control and normalling changes.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist')
    parser.add_argument('--baseline')
    args=parser.parse_args()
    verify(args.netlist,args.baseline)
