# B:RAID 6×6 standalone prototype

Use separate JLCPCB jobs. Check the physical parts and the 1:1 proof before paying. No expansion headers are fitted.

| Job | Upload | Prototype settings |
|---|---|---|
| Main | [Main board](braid-6x6-main-4L.zip) | 140 × 110 mm FR-4, 4 layers, 1.6 mm, tented vias. Order F.Cu, In1 ground, In2 signal, B.Cu. Bottom paste included. |
| Front panel | [Panel](braid-28hp-panel-2L-fit-check.zip) | 142 × 128.5 mm FR-4, 2 layers, 2.0 mm assumed, black solder mask, white legend, ENIG. No assembly. Request removal of order number and production file review. |

The panel has intentional isolated artwork and an empty rear copper layer. Preserve the exposed front gold hatch and the four non-plated mounting slots. Check 60 routed circles in the outline and 4 slots in the drill file. The [KiCad panel](braid-panel.kicad_pcb) is a separate snapshot. Changing the concept SVG does not update the fabrication files.

Print [the fit proof](panel-fit-1to1.pdf) at 100%. Confirm 7.2 mm holes for the 36 Alpha RD902F-40-00D dual A10k pots and 6.2 mm holes for 24 WQP-PJ398SM jacks. These diameters are assumptions. Check bushing length, shaft, washer, pot lug orientation, mounting height, cable access and rail fit with actual parts. These footprints replace unavailable original custom footprints.

## Bottom-side assembly

Upload the main board ZIP and select bottom-side PCBA. Use [BOM.csv](BOM.csv) and [CPL.csv](CPL.csv) for 226 placements across 11 part numbers. Hand solder the 36 pots and 24 jacks on the front after mechanical checks. Order the panel separately without assembly.

[Part selections](parts.csv) include stock from the [JLCParts index snapshot](https://github.com/yaqwsx/jlcparts/tree/a8394de93b3c4b03c5f6cd17bcaea1139723a0bd). Check actual availability and assembly pricing in the quote. The 100 pF capacitors use C0G, bypass capacitors use 50 V X7R and bulk capacitors use 35 V X5R. The 0.1 ohm rail resistors are rated 250 mW. D401–D424 use bidirectional 12 V BV12C in SOD-323 per the value and PCB footprint. The schematic symbol's inherited 5.5 V ESD131 datasheet refers to a different device.

### Placement review

Compare the vendor preview with [the rear pad drawing](rear-placement.svg), with the upper edge up. All nine OPA1679IPWR pin 1 marks belong at lower right in this rear view. J141 is an unshrouded vertical SMT 2×5 header. Check its lead span against the footprint (5.05 mm between pad columns, 2.54 mm row pitch) and that the red stripe goes to the bottom pair, −12 V. The catalog matches pitch and pin count. The lead drawing and vendor zero orientations have not been independently confirmed.

The CPL uses absolute Gerber coordinates and [bottom rotation conversion](https://github.com/Bouni/kicad-jlcpcb-tools/blob/ecaf520d153f143359ebb3b701a2ca7bb6d7f51a/fabrication.py#L682) of 180° minus KiCad orientation, plus the [270° TSSOP correction](https://github.com/matthewlai/JLCKicadTools/blob/master/jlc_kicad_tools/cpl_rotations_db.csv), modulo 360°. Do not apply a second automatic correction. All 226 placements were cross-checked against the 568 bottom paste flashes by reference and centroid. All two-pad axes matched.

KiCad 9.0.2 reported zero violations on each board. Independent Gerber readback verified 723 plated drill features including 72 slots on the main board and matched all 60 panel axes to the design CSV. Prototype performance, including bleed at minimum level, has not been measured.
