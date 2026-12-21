# B:RAID Rev 2.1 • Four-layer prototype

Open [Braid2.kicad_pro](Braid2.kicad_pro) with KiCad 9. Keep the parent Matrix_Mixer_Controls.pretty library in place. The approved [design dimensions](DESIGN.md) and 28 HP panel are retained. The control board, schematic and parts have changed. The previous fabrication packages are incompatible. Use the [Rev 2.1 prototype fabrication package](jlcpcb/README.md) for the main board and matching panel. It is awaiting physical testing and factory preview.

![Front](panel.png)

## Signal and control

U401–U403 use [OPA4991IPWR](https://www.ti.com/lit/ds/symlink/opa4991.pdf) rail-to-rail followers for all 12 jack inputs. With a low-impedance +10 V source, the 2 kΩ series resistor and 1 MΩ pull-down give about +9.98 V at the buffer. This is within the input common-mode range at ±11.65 V. It falls in the typical input-pair crossover region (positive rail minus 2 V to minus 1 V, TI section 7.3.5). Measure DC error and distortion through that region at minimum rack voltage under load. The input voltage noise density is 10.8 nV/√Hz typical at 1 kHz. The remaining 15 quad op-amps use OPA1679IPWR. Summed signals can still clip.

Each stereo row has one SSI2164 in class AB with MODE open. Each side uses one buffered input and its unity-gain inverse. Separate VCA cells feed a common current-to-voltage stage with 33 kΩ feedback and 22 pF compensation. Each VCA input has a 33 kΩ feed and a series 499 Ω / 560 pF stability network to ground. U606–U611 provide the phase inversion and output drive. Match the 10 kΩ inverter and 33 kΩ gain resistors to 0.1% for stereo consistency. Confirm stability and unity gain with the chosen VCA lot. Six SSI2164s replace twelve AD633s. The [hand-assembly list](jlcpcb/hand-assembly.csv) reserves U600–U605 for separately purchased SSI2164S-TU chips. The extra passives and placement count affect assembly cost.

SW1–SW6 ground one of two independent divider nodes through their centre pole. Centre open releases both, muting the row. The lower lug is assigned to lever up. The P path uses the inverted input ahead of the current-to-voltage stage. Check absolute phase with a scope and continuity of the actual toggle before assembly. U612–U614 buffer the timing capacitors. Each path charges towards 3.725 V from the protected positive rail and discharges towards zero when selected. The stereo pair shares the same controls. There is no abrupt switching of audio contacts or firmware.

Assuming 11.65 V protected rails, 33 mV/dB gain law and 2.2 µF effective capacitance, the release time constant is 14.29 ms and the turn-on time constant is 7.26 ms. The nominal mute reaches −60 dB after 10.84 ms, compared with about 325 ms previously. Turn-on reaches −1 dB after 34.3 ms. Use low-leakage 25 V X7R timing capacitors and check DC bias derating. These are control-law predictions. Actual leakage, offsets, power-up transients, direct reversals and contact bounce require bench verification. There is no guaranteed hard disconnect.

The twelve output series resistors R501–R510 and R527–R528 use [Panasonic ERJPA2F1001X](https://jlcpcb.com/partdetail/C427241), 1 kΩ, 1%, 200 mW. The meter reference R853 uses the same part. A sustained short to ground dissipates 100 mW at 10 V DC or about 136 mW at 11.65 V across the resistor. Check [power derating](https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588932977284169728) and temperature on the populated board. Avoid driving an output from another source. A 20 V difference across one resistor would dissipate 400 mW.

## Bipolar monitoring

D700–D723 are BAV70 common-cathode pairs fed through individual 2.2 kΩ resistors. Each bus combines L, −L, R and −R. The input monitor taps the two phases before gain control. The output monitor uses the summer and restoring stage before the 1 kΩ output resistor. The envelope charges in about 0.22 ms and decays with a 22 ms time constant through two 110 kΩ resistors. The LM339B sees half the envelope. With 11.65 V rails the green threshold is approximately 0.23 V plus a silicon diode drop and red is approximately 7.77 V plus the drop. Both colours can light. Red is a high-level warning. Neither circuit measures the actual onset of clipping. Check detector loading, leakage and rectifier distortion.

## Power and layout

The four copper layers are front routing with ground fill, In1 dedicated ground, In2 routing and rear routing with ground fill. J141 remains shrouded with pins 1/2 at the negative end. D101 and D102 protect both rails. Both raw feeds are 0.50 mm. The protected positive rail has 574.2 mm of 606.8 mm at 0.50 mm. The negative rail has 475.7 mm of 494.4 mm at 0.50 mm. Local necks use 0.25–0.45 mm. Across both rails only 8.6 mm uses 0.25 mm. All 30 ICs have a 100 nF bypass per rail. C421 connects to U401 pin 4 through 2.51 mm of 0.50 mm rear copper with no layer changes. The ground zone boundaries preserve the 0.5 mm pour setback on refill. Bulk storage remains 30 µF per rail. Solid ground connections need adequate soldering heat.

Use the following provisional rail budget for prototype planning. These allowances include a load reserve. Measure actual currents on the prototype.

| Load | Positive mA | Negative mA |
| --- | ---: | ---: |
| 60 OPA1679 sections at 2.5 mA | 150 | 150 |
| 12 OPA4991 sections at 0.75 mA | 9 | 9 |
| 6 SSI2164 at 15 mA per package | 90 | 90 |
| 6 LM339B at 2 mA per package | 12 | 12 |
| Switch dividers and threshold references | 16 | 0 |
| 24 LED branches at up to 1.8 mA | 0 | 44 |
| Signal and load reserve | 100 | 100 |
| Total planning allowance | 377 | 405 |

Use a current-limited dual bench supply with at least 0.5 A available per rail. Start at a low current limit and check for shorts. At the planning loads and 0.5 V assumed forward drop, D101 and D102 dissipate about 0.19 W and 0.20 W respectively. Scope the local rails at U401 under load. Also probe U406, U408, U612 and U614 where bypass tracks change layers, and U621 where the positive supply takes a longer route around the meter traces. Check the exact B5819W package thermal limits, connector temperature, rack ventilation, rail sag and startup surge. The planning envelope is about 9.4 W drawn from the rack. Measure actual idle and full-load consumption before assigning rack power ratings.

![Mirrored rear copper and mask](rear.png)

## Mechanical fit

- Use the three-pin maintained ON–OFF–ON mini MTS-103. Qualify the actual supplier part with [base](mechanical/switch-base.stl) and [lid](mechanical/switch-lid.stl) at 1:1. The base simulates 1.6 mm FR4 with 2.5 × 1.3 mm rounded slots at 4.8 mm pitch. The 2 mm lid simulates the 6.4 mm panel hole and 10 mm PCB-to-panel gap. Centre the lid on the base. Check lug insertion, nut engagement, lever range and washer diameter against 9.3 mm. The allocated switch body is 6.8 × 13 mm. Measure the printed gauge before using it. Purchase by drawing and sample, since MTS-103 variants differ.
- The [light guide](mechanical/guide.step) has a 1.6 × 2.9 mm entrance collecting both LED dies, a narrow tapered body and a 2.35 mm circular panel tip. The 2.2 mm nominal gap between output jack bodies leaves 0.30 mm per side. Only the tip enters the 2.5 mm panel hole. Use clear optical material, diffuse the exit face and retain at the panel. Check the 1 mm entrance height against the mounted LED height. Adjust [parts.py](mechanical/parts.py) if the measured stack differs. Confirm brightness, isolation and colour mixing in a sample assembly.

## Verification and release

[KiCad reports](validation/) cover schematic ERC, board DRC with schematic parity and panel DRC. Run these commands from this directory with KiCad libraries configured.

```sh
kicad-cli sch erc --exit-code-violations -o /tmp/braid21-erc.txt Braid2.kicad_sch
kicad-cli pcb drc --schematic-parity --all-track-errors --exit-code-violations -o /tmp/braid21-drc.txt Braid2.kicad_pcb
kicad-cli pcb drc --exit-code-violations -o /tmp/braid21-panel.txt Panel2.kicad_pcb
kicad-cli sch export netlist --format kicadxml -o /tmp/braid21.xml Braid2.kicad_sch
python3 verify_matrix.py /tmp/braid21.xml
/usr/bin/python3 verify_fit.py
```

The added circuit blocks use passive schematic pins. The independent connectivity test checks the intended pin map, both phases, stereo control paths and LED assignments. Verify exact supplier drawings and package orientations independently. TSSOP14_Pin1 derives from KiCad Package_SO TSSOP-14_4.4x5mm_P0.65mm with the four body silk segments removed to clear adjacent polarity markers. See [library license](Braid2.pretty/LICENSE.txt). The local OPA4991 symbol adapts KiCad 9’s Amplifier_Operational:OPA1679 with updated part information, datasheet and footprint filters. © 2025 KiCad Community, [CC BY-SA 4.0 with the KiCad library exception](https://www.kicad.org/libraries/license/).

Before ordering a batch, prototype one row and one output. Measure gain, frequency response, DC error, noise, crosstalk, residual at centre and pot zero, and switching transients with DC and audio applied. Test both meter colours on positive and negative pulses on each channel. Confirm the power budget and mechanical stack on a populated prototype.

