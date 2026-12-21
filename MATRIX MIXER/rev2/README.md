# B:RAID 6×6 stereo · Rev 2 prototype

Open [Braid2.kicad_pro](Braid2.kicad_pro) in KiCad 9 with the parent Matrix_Mixer_Controls.pretty library present. The matching faceplate is [Panel2.kicad_pcb](Panel2.kicad_pcb). Keep this revision separate from the Rev 1.2 JLCPCB package. The board, panel, BOM, placement data and assembly process have changed. No Rev 2 production files have been released.

![28 HP preview](panel.png)

## Signal path

Each normalled L/R input pair feeds the existing unity buffers. SW1–SW6 select the sign of a shared control voltage for both sides. A 1.65 kΩ resistor on each throw, a 10 kΩ centre return and a nonpolar 4.7 µF capacitor give nominal time constants of 6.7 ms on either throw and 47 ms in centre mute. The filter remains connected during contact bounce. Use high voltage X7R capacitors with verified effective capacitance at 10 V bias.

U600–U611 are AD633JR four-quadrant multipliers. Each output is approximately the buffered input times the control voltage divided by 10 V. With ±11.65 V protected rails, nominal gain is ±1. The control voltage follows the rail, so the actual gain and headroom depend on supply and load. U612–U614 buffer the twelve outputs before the A10k matrix. There is no digital sequencer or hard disconnect. A rapid throw sweeps through zero without a timed hold. The nominal centre decay takes about 325 ms to reach −60 dB before considering multiplier feedthrough, bias and offsets. Click suppression and mute depth are unmeasured.

U620–U631 use LM339B open-collector pairs to detect either channel before each mute and after each output stage, ahead of the output series resistor. At +11.65 V, nominal positive thresholds are +0.41 V for green and +8.32 V for red. Both LEDs can light together. These indicate positive excursions only, with no peak hold. Red indicates high level and does not guarantee detection of actual clipping.

## Mechanical and electrical review before ordering

- The 140 × 110 mm four-layer PCB fits behind a 141.9 × 128.5 mm, 2 mm thick gold hatch panel. See [centres.csv](centres.csv) for front-view axes in mm. Input centres moved to x = 6.4 and 23.1 mm to make room for the rear keyed IDC header. The six rows start at y = 17.5 mm with 16 mm pitch. Check rail clearance and first-column jack hardware against a physical rack.
- The provisional MTS-103 footprint assumes three maintained ON–OFF–ON terminals on 4.8 mm pitch with 2.5 × 1.3 mm plated slots. Check the supplier drawing, lug orientation, panel height, washer clearance and 6.4 mm bushing hole. Confirm the up position closes pins 2–3 and down closes 2–1. There is no confirmed supplier SKU.
- Each 2.5 mm panel aperture needs a light guide or diffuser covering two front 0402 emitters on 2 mm centres. Verify optical coupling and height with the actual pots, switches and jacks. Assembly now includes surface-mount parts on both sides.
- J141 pin 1 and the rear red stripe legend are on the raw negative supply end. D101 and D102 protect both rails. Main power routing is 0.5 mm with local 0.25 mm sections on the rear. Outer ground pours use solid connections. Allow adequate heat for hand soldering. The rear view below is mirrored.
- Independently verify AD633JR SOIC pin numbering, supply range, price and availability, comparator and op-amp package orientations, bypass placement and connector polarity before building. The 12 multipliers, three extra audio quads, 12 comparators and LEDs increase rail current. Recalculate both rail budgets and diode dissipation from the chosen parts before powering. The Rev 1.2 current estimate no longer applies.
- Prototype one stereo row first. Check with current-limited supplies, measure both gains, distortion, DC offsets, transient amplitude while toggling at different waveform phases, centre leakage, noise and crosstalk. Test the LEDs at both thresholds. Check rail drop and temperature with all channels active before releasing fabrication or assembly data.

![Rear copper, solder mask openings and silk](rear.png)

## Verification

The [saved reports](validation/) cover KiCad ERC, main DRC with schematic parity and panel DRC. Run the following in this directory with KiCad libraries configured.

```sh
kicad-cli sch erc --exit-code-violations -o /tmp/braid2-erc.txt Braid2.kicad_sch
kicad-cli pcb drc --schematic-parity --all-track-errors --exit-code-violations -o /tmp/braid2-drc.txt Braid2.kicad_pcb
kicad-cli pcb drc --exit-code-violations -o /tmp/braid2-panel.txt Panel2.kicad_pcb
kicad-cli sch export netlist --format kicadxml -o /tmp/braid2.xml Braid2.kicad_sch
python3 verify_matrix.py /tmp/braid2.xml
/usr/bin/python3 verify_fit.py
```

The netlist test checks the intended pin mapping and circuit topology. The fit test checks centre coordinates, SMD pad clearance to vias and stripe direction. Neither validates supplier drawings or analog performance.
