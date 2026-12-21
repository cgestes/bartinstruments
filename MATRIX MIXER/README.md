# b:raid — 6×6 stereo matrix mixer

The KiCad 9 project has six stereo inputs, six stereo outputs, and 36 A10k dual-gang controls. Each knob sets one input-to-output send for both left and right channels. There are 24 switched mono jacks, nine OPA1679 quad op-amps, and 294 physical components.

## Revision 1.2 · protected power entry

**Retire the Rev 1.1 main board ZIP.** It marked the +12 V end as red and has open vias under solder paste. Use the complete [Rev 1.2 package](jlcpcb/README.md) together.

- J141 is a shrouded BH254VS-10P. With the board viewed from the rear and inputs at right, the red stripe goes at the bottom (pins 1 and 2, −12 V). D101 feeds the positive rail, D102 returns the negative rail. Both B5819W cathode stripes face right in that view. Internal ±12 V net names denote nominal rails after the forward drop.
- Budget approximately 72 mA typical and 90 mA maximum **quiescent amplifier current per rail** (36 channels at 2 or 2.5 mA). Allow additional current for active sends, loads and startup. These are estimates, not measured module limits. C443–C448 add three distributed pairs of 10 µF reservoirs. Each quad retains both 100 nF bypasses.
- All 12 input series resistors are 2 kΩ, 100 mW. For 12 V across one resistor, current is 6 mA and dissipation is 72 mW. A mono patch drives two paths. Current limiting does not eliminate phantom powering. The left input switch grounds unused inputs. Inserting a plug on the right breaks its normal connection to the left.
- Each frame tab shares grounded terminal 1. The 1.8 mm round drills have 2.8 mm lands. The panel was trimmed at the right edge, preserving the control coordinates.
- Before a larger run, verify the keyed cable pinout, ramp both supplies on a current-limited bench source and measure both internal rails before connecting signals. Confirm reverse blocking under current limit, then check operation with signals. Six coherent full-level sends can clip a unity-gain mix.

## Revision 1.1 history

- Retains the original 5×5 component references, values, signal polarity, and left-to-right input normalling. Two unavailable custom control footprints are replaced by the specific standard footprints documented below.
- Adds the sixth output column as RV426–RV430 and the sixth input row as RV431–RV436.
- Reuses the two formerly grounded spare units U403C/D for input 6, with J421/J422 and matching protection.
- Adds U409 for output 6's summing and polarity-restoring stages, J423/J424, and the original protection and isolation circuit.
- Adds C441/C442 as the ninth pair of 100 nF rail bypasses and three external-supply power flags for ERC.
- Uses an A2 schematic sheet so the expanded circuit remains readable.

Rows are inputs and columns are outputs. Each reference below is one physical dual-gang pot:

| Input / Output | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | RV401 | RV402 | RV403 | RV404 | RV405 | RV426 |
| 2 | RV406 | RV407 | RV408 | RV409 | RV410 | RV427 |
| 3 | RV411 | RV412 | RV413 | RV414 | RV415 | RV428 |
| 4 | RV416 | RV417 | RV418 | RV419 | RV420 | RV429 |
| 5 | RV421 | RV422 | RV423 | RV424 | RV425 | RV430 |
| 6 | RV431 | RV432 | RV433 | RV434 | RV435 | RV436 |

[JLCPCB prototype files, fit proof and assembly notes](jlcpcb/README.md)

## 28 HP panel and placement

The panel concept is **141.9 × 128.5 mm**, within the 142.24 mm nominal width of 28 HP. A **140 × 110 mm** PCB is positioned behind it at panel coordinates x = 1…141 mm, y = 9.25…119.25 mm. Panel coordinates use the front view, with the upper-left corner as the origin.

[Gold hatch panel](panel-28hp-concept.svg) · [PNG preview](panel-28hp-preview.png) · [Control centre coordinates](panel-28hp-centres.csv) · [KiCad PCB]((400)%20MATRIX%20MIXER.kicad_pcb) · [Rear PCB preview](pcb-back-preview.png)

- Six L/R input pairs form a two-column bank on the left: x = 10.5 and 21.5 mm; y = 18, 34, 50, 66, 82, 98 mm. Each pair aligns with its mixer row.
- The 6×6 knob grid has **18 × 16 mm pitch**. Shaft centres are x = 39.5, 57.5, 75.5, 93.5, 111.5, 129.5 mm and the same six row heights as the inputs.
- Six L/R output pairs run along the bottom at y = 112.5 mm. Pair centres are x = 16, 38, 60, 82, 104, 126 mm, with L/R at ±5.5 mm. All adjacent output sockets are 11 mm apart.
- Illustrated knob and jack envelopes are 10 mm in diameter. Larger knobs or plug housings need another spacing check.
- Controls mount on the front; SMD audio circuitry and the keyed 10-pin power header mount on the back. The right three pot columns are rotated 180° on the PCB, preserving their shaft centres and electrical pin assignments while providing space for the power header at (84.5, 50) mm.
- Output summing resistors and feedback components are clustered around their amplifier rather than along the matrix rows. The circuit uses the original gain and attenuation topology, without extra mute switching.

The front concept follows the Blanks de dingue J1 Gold Hatch finish. Gold represents exposed ENIG over black solder mask, with 0.22 mm diagonal openings on 0.64 mm pitch and warm white silkscreen. Hide the SVG group `hardware` to see the artwork alone. The illustration does not include fabrication layers. Regeneration uses Python fontTools and Nimbus Sans Narrow Bold from Debian’s fonts-urw-base35 package in place of DIN. The SVG contains outlined lettering. Refresh the PNG with `inkscape panel-28hp-concept.svg -w 1419 -o panel-28hp-preview.png`.

The CSV records shaft/socket axes, not footprint origins. Pot and jack offsets are documented in [footprint-sources.json](footprint-sources.json). Control positions are locked in the PCB. The SVG is a spacing concept, not a drilling drawing: panel hole diameters, mounting slots, panel thickness, shaft/bushing lengths, control heights, cable access and rail clearances still need confirmation against the purchased parts. Start the mechanical review with a 2 mm panel. The earlier [42 HP concept](panel-42hp-concept.svg) is retained only for comparison.

## Control footprints

The exact original `b-art_eurorack:Alpha9mmDUALGANG wave4` and `b-art_eurorack:THONKICONN MONO wave5` library files were not included in the repository and were not recovered in the public search. This layout instead selects these specific standard parts:

| Control | Selected KiCad footprint | Pins |
| --- | --- | --- |
| Dual pot | [Alpha RD902F-40-00D, vertical](https://github.com/KiCad/kicad-footprints/blob/master/Potentiometer_THT.pretty/Potentiometer_Alpha_RD902F-40-00D_Dual_Vertical_CircularHoles.kicad_mod) | 1–3 and 4–6; wipers 2 and 5 |
| Mono switched jack | [QingPu WQP-PJ398SM, vertical, circular holes](https://github.com/KiCad/kicad-footprints/blob/master/Connector_Audio.pretty/Jack_3.5mm_QingPu_WQP-PJ398SM_Vertical_CircularHoles.kicad_mod) | S, T, TN |

The KiCad 9.0.2 jack and a modified circular-hole pot footprint are vendored in `Matrix_Mixer_Controls.pretty`, with their license. The project-local `fp-lib-table` resolves them without the old custom library. [Source manifest](footprint-sources.json) records pad names, axis offsets and file checksums. Pad names match the schematic; this does not establish that an unspecified alternative part or the original custom footprint is mechanically identical. Confirm the chosen parts, pot direction and end resistance before fabrication.

The supplied [original module photograph](https://bartinstruments.com/cdn/shop/files/braid_white_detail_07_3c5e1621-4bef-4b6f-b533-dbf300ad626f.jpg?v=1775955242&width=2048) shows rear-mounted SMD circuitry and expansion connectors. The released schematic does not include those expansion connections; this revision retains its standalone circuit.

## Layout status

The PCB is fully routed. KiCad 9.0.2 reports **zero DRC violations, zero unconnected items and zero schematic-parity issues**. Independent checks match all **294 components, 944 physical pads and 60 panel axes**. Reports are in [validation](validation/). This is an unbuilt prototype design, not a fabrication release.

The four layers are F.Cu, a continuous In1.Cu ground plane, In2.Cu and B.Cu. Signal traces are 0.15 mm. Both raw and protected power nets use 0.50 mm traces throughout. Ground stitching supplements the external pours. Local pour cutouts at seven through-hole pads leave thermal connections on the inner plane. See [measured lengths and clearances](validation/layout-summary.json). Both faces have tented vias. Independent drill-to-paste checks found zero intersections.

## Attenuation at zero

Each pot gang's minimum end is grounded. This gives ideal zero gain at minimum, but does not guarantee inaudible bleed in hardware: pot end resistance, common ground impedance, parasitic coupling and amplifier noise remain. There is no separate per-send or per-output mute switch. A prototype should be measured with strong signals on all inputs, the sends at minimum, and the intended output load across the audio band. Check stereo tracking, crosstalk, noise, stability, clipping and supply current before manufacturing more boards. DRC and netlist checks cannot validate these analog performance properties.

## Verification and regeneration

KiCad 9.0.2 loads the schematic and exports its netlist and PDF. Schematic ERC reports **zero violations** with the project footprint library installed.

Run from this directory, choosing a workspace directory for generated files:

```sh
kicad-cli sch export netlist --format kicadxml -o matrix-6x6.xml '(400) MATRIX MIXER.kicad_sch'
python3 tools/verify_matrix.py matrix-6x6.xml
kicad-cli sch erc --format json -o matrix-6x6-erc.json '(400) MATRIX MIXER.kicad_sch'
python3 tools/generate_panel.py
```

The netlist check covers all 72 mono crosspoint paths, every input buffer and normal connection, all 12 two-stage output paths, supply connections, rail bypass counts, and the component inventory. Optional `--baseline original-5x5.xml` checks the original circuit outside the documented changes.

The editable routed KiCad board is authoritative. The placement and SES scripts produce separate routing experiments. They do not reproduce the final grid route, R410 placement or outer pour cutouts. Verify a new layout with `tools/verify_pcb.py BOARD XML panel-28hp-centres.csv` using KiCad Python and run KiCad DRC with schematic parity. After exporting both archives and the assembly files, run `python3 tools/verify_fab.py` with gerbonara 1.6.3 and shapely 2.x.
