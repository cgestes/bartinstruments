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
    assert counts == {'R':366,'C':156,'D':74,'J':25,'RV':36,'U':30,'SW':6}, counts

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
            r=row+1
            gain,driver=f'U{600+row}',f'U{606+row}'
            assert value(gain)=='SSI2164' and value(driver)=='OPA1679'
            assert [net(gain,p) for p in (8,9,16)]==[gnd,'-12V','+12V']
            assert len(nets[net(gain,1)])==1 and 'unconnected' in net(gain,1)
            assert net(driver,4)=='+12V' and net(driver,11)=='-12V'
            inv,minus,ip,out,fb,ref=[(1,2,3,7,6,5),(14,13,12,8,9,10)][side]
            assert net(driver,ip)==net(driver,ref)==gnd
            negative=net(driver,inv)
            one_between('R','10k',source,net(driver,minus))
            one_between('R','10k',negative,net(driver,minus))
            for z,(pin,cv,current) in enumerate([[(2,3,4),(7,6,5)],[(10,11,12),(15,14,13)]][side]):
                one_between('R','33k',[negative,source][z],net(gain,pin))
                assert net(gain,cv)==f'/C{"PN"[z]}{r}'
                same((gain,current),(driver,fb))
                series=f'/Z{row*4+side*2+z}'
                one_between('R','499',net(gain,pin),series)
                one_between('C','560p',series,gnd)
            source=net(driver,out)
            assert source==f'/ROW{r}{channel}'
            one_between('R','33k',net(driver,fb),source)
            one_between('C','22p',net(driver,fb),source)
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
        assert value(ref) == ('OPA4991' if ref in {'U401','U402','U403'} else 'OPA1679')
        assert net(ref,4)=='+12V' and net(ref,11)=='-12V'
        assert all((ref,str(pin)) in pins for pin in range(1,15))
    # Pin 1 is the cathode. Each raw supply must end at one diode.
    for raw, pair, diode, rawpin, rail in [('/RAW_NEG',[1,2],'D102',1,'-12V'),('/RAW_POS',[9,10],'D101',2,'+12V')]:
        assert nets[raw]=={('J141',str(p)) for p in pair}|{(diode,str(rawpin))}
        assert value(diode)=='B5819W' and net(diode,3-rawpin)==rail
        assert len(between('C','10u 35V',rail,gnd))==3
    for pin in range(3,9): assert net('J141',pin)==gnd

    # Thirty local bypasses plus the connector bypass on each rail.
    assert len(between('C','100n','+12V',gnd))==31
    assert len(between('C','100n','-12V',gnd))==31


    for i in range(6):
        switch = f'SW{i+1}'
        assert value(switch)=='MTS-103'

        assert net(switch,2)==gnd
        for z,throw in enumerate((3,1)):
            tap=net(switch,throw)
            one_between('R','10k',tap,'+12V')
            one_between('R','4.7k',tap,gnd)
            buf=f'U{612+i//2}'
            assert value(buf)=='OPA1679'
            assert net(buf,4)=='+12V' and net(buf,11)=='-12V'
            o,m,p=[(1,2,3),(7,6,5),(8,9,10),(14,13,12)][2*(i%2)+z]
            assert net(buf,o)==net(buf,m)==f'/C{"PN"[z]}{i+1}'
            one_between('R','3.3k',tap,net(buf,p))
            one_between('C','2.2u',net(buf,p),gnd)
    for i in range(12):
        cmp=f'U{620+i//2}'
        assert value(cmp)=='LM339B'
        assert net(cmp,3)=='+12V' and net(cmp,12)=='-12V'
        peak=f'/PK{i}'
        env=f'/E{i}'
        one_between('C','100n',peak,gnd)
        one_between('R','110k',peak,env)
        one_between('R','110k',env,gnd)
        for side in range(2):
            r=i%6
            amp,out,*_=input_amplifiers[r][side]
            taps=[(amp,out),(f'U{606+r}',[1,14][side])] if i<6 else [(f'U{404+r}',[14,8][side]),(f'U{404+r}',[1,7][side])]
            diode=f'D{700+i*2+side}'
            assert value(diode)=='BAV70' and net(diode,3)==peak
            for p,t in enumerate(taps,1):
                one_between('R','2.2k',net(*t),net(diode,p))
        for j,(color,threshold) in enumerate([('GREEN','/LO'),('RED','/HI')]):
            led=f'D{600+2*i+j}'
            assert value(led)==color
            m=4+4*(i%2)+2*j
            assert net(cmp,m)==env and net(cmp,m+1)==threshold
            same((led,1),(cmp,[2,1,14,13][(i%2)*2+j]))
            one_between('R','6.8k',net(led,2),gnd)
    print('PASS 693 parts, 72 sends, 24 VCA cells, 12 bipolar stereo meters and protected rails')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist')
    verify(parser.parse_args().netlist)
