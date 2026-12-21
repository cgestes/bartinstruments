#!/usr/bin/env python3
"""Check the 6x6 stereo signal paths in a KiCad XML netlist (stdlib only).

Usage: python verify_matrix.py matrix.xml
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


def verify(path):
    components, nets, pins = read_netlist(path)
    counts = Counter(re.match(r'\D+', ref)[0] for ref in components)
    assert counts == {'R':240,'C':114,'D':50,'J':25,'RV':36,'U':36,'SW':6}, counts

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
            channel = 'LR'[side]
            assert source == f'/BUF{row+1}{channel}'
            gain = f'U{600+row*2+side}'
            driver = f'U{612+row//2}'
            assert value(gain)=='AD633JR' and value(driver)=='OPA1679'
            assert [net(gain,p) for p in range(1,9)] == [
                f'/CV{row+1}',gnd,'-12V',gnd,f'/VCA{row+1}{channel}','+12V',source,gnd]
            a,b,c = [(1,2,3),(7,6,5),(8,9,10),(14,13,12)][2*(row%2)+side]
            same((gain,5),(driver,c))
            source = net(driver,a)
            assert source==f'/ROW{row+1}{channel}'
            assert net(driver,4)=='+12V' and net(driver,11)=='-12V'
            assert nets[source] == {(driver,str(a)),(driver,str(b))} | {(ref,str(top)) for ref in matrix[row]}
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

    # Thirty-six local bypasses plus the connector bypass on each rail.
    assert len(between('C','100n','+12V',gnd))==37
    assert len(between('C','100n','-12V',gnd))==37


    for i in range(6):
        switch = f'SW{i+1}'
        assert value(switch)=='MTS-103'
        cv=net(switch,2)
        assert cv==f'/CV{i+1}'
        one_between('R','1.65k',net(switch,1),'-12V')
        one_between('R','1.65k',net(switch,3),'+12V')
        one_between('R','10k',cv,gnd)
        one_between('C','4.7u',cv,gnd)
    for i in range(12):
        cmp=f'U{620+i}'
        assert value(cmp)=='LM339B'
        assert net(cmp,3)=='+12V' and net(cmp,12)=='-12V'
        for side,ch in enumerate('LR'):
            source=f'/BUF{i+1}{ch}' if i<6 else f'/MIX{i-5}{ch}'
            if i>=6:
                assert source==net(f'U{404+i-6}',14 if side==0 else 8)
            tap=net(cmp,4+2*side)
            assert tap==net(cmp,8+2*side)
            one_between('R','10k',source,tap)
            one_between('R','10k',tap,gnd)
            assert net(cmp,5+2*side)=='/LO' and net(cmp,9+2*side)=='/HI'
        for j,(color,p,q) in enumerate([('GREEN',1,2),('RED',13,14)]):
            led=f'D{600+2*i+j}'
            assert value(led)==color
            assert nets[net(led,1)]=={(cmp,str(p)),(cmp,str(q)),(led,'1')}
            one_between('R','4.7k',net(led,2),gnd)
    print('PASS 507 parts, 72 sends, 6 stereo gain controls, 12 monitors and protected rails')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist')
    verify(parser.parse_args().netlist)
