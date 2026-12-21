# B:RAID 6×6 standalone prototype · Rev 1.2

**Discard older main ZIPs, BOMs and placements. Rev 1.1 has a reversed red-stripe legend and via-in-pad defects.**

Use separate JLCPCB jobs. Check the physical parts and the 1:1 proof before paying. No expansion headers are fitted.

| Job | Upload | Prototype settings |
|---|---|---|
| Main | [Main board](braid-6x6-main-4L.zip) | 140 × 110 mm FR-4, 4 layers, 1.6 mm, tented vias. Order F.Cu, In1 ground, In2 signal, B.Cu. Bottom paste included. |
| Front panel | [Panel](braid-28hp-panel-2L-fit-check.zip) | 141.9 × 128.5 mm FR-4, 2 layers, 2.0 mm assumed, black solder mask, white legend, ENIG. No assembly. Request removal of order number and production file review. |

The panel has intentional isolated artwork and an empty rear copper layer. Preserve the exposed front gold hatch and the four non-plated mounting slots. Check 60 routed circles in the outline and 4 slots in the drill file. The [KiCad panel](braid-panel.kicad_pcb) is a separate snapshot. Changing the concept SVG does not update the fabrication files.

Print [the fit proof](panel-fit-1to1.pdf) at 100%. Confirm 7.2 mm holes for the 36 Alpha RD902F-40-00D dual A10k pots and 6.2 mm holes for 24 WQP-PJ398SM jacks. These diameters are assumptions. Check bushing length, shaft, washer, pot lug orientation, mounting height, cable access and rail fit with actual parts. These footprints replace unavailable original custom footprints.

## Bottom-side assembly

Upload the main board ZIP and select bottom-side PCBA. Use [BOM.csv](BOM.csv) and [CPL.csv](CPL.csv) for 234 placements across 12 part numbers. Hand solder the 36 pots and 24 jacks on the front after mechanical checks. Order the panel separately without assembly.

[Part selections](parts.csv) include stock from the [JLCParts index snapshot](https://github.com/yaqwsx/jlcparts/tree/a8394de93b3c4b03c5f6cd17bcaea1139723a0bd). Check actual availability and assembly pricing in the quote. The 100 pF capacitors use C0G, bypass capacitors use 50 V X7R and bulk capacitors use 35 V X5R. The 0.1 ohm rail resistors are rated 250 mW. D401–D424 use bidirectional 12 V BV12C in SOD-323 per the value and PCB footprint. The 12 input resistors are 2 kΩ 0603. D101 and D102 are polarized B5819W Schottky diodes.

### Placement review

Compare the vendor preview with [the rear pad drawing](rear-placement.svg), with the upper edge up. All nine OPA1679IPWR pin 1 marks belong at lower right in this rear view. The [rear Gerber preview](../pcb-back-preview.png) shows the actual silk and openings with simulated colors. Confirm the following against the vendor library before ordering.

- J141 is the keyed BH254VS-10P (C492446). Its PCB lands have 7.6 mm column spacing, 2.54 mm row pitch and 5 × 1.02 mm pads. Check the lead span and key orientation against the supplier drawing. Pin 1 is lower right. The red cable edge is at the bottom pair.
- The cathode bands of D101 and D102 (C2943878) face right, marked cyan in the placement guide. Check these bands and IC pin 1 in the assembly viewer. The catalog matches the nominal packages. Vendor rotations are unconfirmed.
- Check rack depth and rail clearance for the 110 mm board and the seated cable. Verify 2 mm panel stack height and knob orientation on both pot rotations.

The CPL uses absolute Gerber coordinates and [bottom rotation conversion](https://github.com/Bouni/kicad-jlcpcb-tools/blob/ecaf520d153f143359ebb3b701a2ca7bb6d7f51a/fabrication.py#L682) of 180° minus KiCad orientation, plus the [270° TSSOP correction](https://github.com/matthewlai/JLCKicadTools/blob/master/jlc_kicad_tools/cpl_rotations_db.csv), modulo 360°. Do not apply a second automatic correction. All 234 placements were cross-checked against the 584 bottom paste flashes by reference and centroid. All two-pad axes matched.

KiCad 9.0.2 reported zero violations on each board. Independent Gerber readback verified 657 plated drills including 72 round frame holes on the main board and matched all 60 panel axes to the design CSV. Prototype performance, including bleed at minimum level, has not been measured.
