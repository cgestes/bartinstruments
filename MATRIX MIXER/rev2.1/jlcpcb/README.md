# B:RAID 6×6 • Rev 2.1 prototype order

Use the main and panel jobs below together. The main board needs **both sides assembled**. The pots, switches, jacks and six SSI2164s go on by hand. Keep the 12 light guides separate for mechanical assembly. Rev 1.2 and Rev 2 have different parts or geometry.

**Use the updated main ZIP and BOM together.** The corrected Rev 2.1 BOM lists OPA4991IPWR at U401–U403 and ERJPA2F1001X at all 13 positions marked 1 kΩ. Discard older downloads with C11702 or 18 OPA1679s. The panel and placement coordinates are unchanged.

## 1. Check fit before ordering

Print page 1 of the [assembly guide](assembly-guide.pdf) at actual size on A4. Measure the 100 mm line. Check both rack rails, one of each control, the washer diameters, the switch travel, the depth of the connected IDC cable and one light guide. The main board sits 9.25 mm inside each long edge of the panel. A 112 mm rack opening leaves 1 mm clearance per rail when centred.

## 2. Upload two separate jobs

| Job | Files to upload | Settings |
| --- | --- | --- |
| Main board | [Main ZIP](braid-2.1-main-4L.zip), [BOM](BOM.csv), [CPL](CPL.csv) | 140 × 110 mm FR-4, 1.6 mm, four layers, tented vias. Select standard two-sided PCBA. |
| Front panel | [Panel ZIP](braid-2.1-panel-2L.zip) only | 28 HP, 141.9 × 128.5 mm FR-4, 2 mm, two layers, black solder mask, white front legend, ENIG. No assembly. Request removal of the order number. |

- Keep the main stack in the order F.Cu, In1.Cu ground, In2.Cu routing, B.Cu. Check that the manufacturer sees 18 plated switch slots and 72 round 1.8 mm pot mounting holes.
- The panel has 78 circular cutouts and four 5 × 3.2 mm unplated slots. Isolated copper graphics, exposed front gold and empty back copper are intentional. Check artwork, tooling holes and any extra marks in the production preview.
- Only BOM.csv and CPL.csv go to the assembly service. Expect **621 placements across 29 part numbers**. There are 24 LEDs on the front and 597 placements on the rear. The [part selection](parts.csv) and [hand list](hand-assembly.csv) are for purchasing and review.
- Check the quote for [C427241](https://jlcpcb.com/partdetail/C427241), Panasonic 1 kΩ 200 mW at R501–R510, R527–R528 and R853. Reject 62.5 mW substitutions. The 12 output resistors can dissipate 100 mW each with 10 V DC across them.
- Keep U600–U605 out of the assembly and stencil. The main ZIP has copper and mask for all 96 of their pads and no solder paste there. If the factory regenerates paste from copper, explicitly request the same exclusions. Check that the stencil still includes the front LEDs.
- The [JLCParts snapshot](https://github.com/yaqwsx/jlcparts/tree/a8394de93b3c4b03c5f6cd17bcaea1139723a0bd) supplied stock estimates. The 29 codes matched the manufacturer part numbers in the linked JLCPCB listings at preparation time. Recheck stock, attrition, substitutions and charges in the actual quote. Keep 10 kΩ and 33 kΩ at 0.1%, the timing caps at 2.2 µF 25 V X7R, and the pF capacitors C0G.

## 3. Review the placement preview

Compare page 2 of the [guide](assembly-guide.pdf) with the rear preview, top edge up. The machine file uses the Gerber origin in mm. It already includes rotation corrections. Inspect the preview before approving any further corrections.

| Component | Check |
| --- | --- |
| J141, C492446 | Pin 1 lower right, both lower pins −12 V, both upper pins +12 V. Verify the shroud key with the actual cable. The 90° rotation follows the numbered BH254VS-10P footprint. |
| D101 and D102 | Both B5819W cathode stripes face right from the rear. |
| U401–U403 | Check all three rail-to-rail OPA4991IPWR buffers ([C2873620](https://jlcpcb.com/partdetail/C2873620)) and align pin 1 with the red mark. |
| U404–U409, U606–U614 and U620–U625 | Match each pin 1 to the red mark. Several packages have different orientations. |
| D700–723 | The single common cathode of each BAV70 goes on its blue pad. |
| D600–623 | Viewed from the front, each green LED is above its red partner. Both cathodes face down. The supplier labels the cathode as pad 2 and KiCad labels it pad 1. |

[Supplier pad centres](../validation/supplier-pads.csv) come from the EasyEDA package data for the eight polarized order codes. Positions are in mm about the pad pattern centre, with positive Y up. The verification rotates these coordinates by the CPL angle and mirrors X on the rear. It checks pad overlap. The factory's feeder settings, actual lead dimensions and cable key still need confirmation. In particular J141 has 7.6 mm column spacing with 5 mm long PCB pads versus 6.4 mm and 4.2 mm in the supplier library.

## 4. Complete and test one board

1. Inspect both assembled sides for bridges, unwanted paste and reversed diodes. Check for power shorts.
2. Fit six [SSI2164S-TU](https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf) in narrow SOIC-16, 1.27 mm pitch. Pin 1 is lower right on all six from the rear. Five boards use 30 chips before spares. [Thonk](https://www.thonk.co.uk/shop/ssi2164/) and [Amazing Synth](https://www.amazingsynth.com/parts/ssi2164/) are [authorized resellers](https://www.soundsemiconductor.com/buy.html).
3. Use a current-limited dual bench supply. Verify both protected rails, idle current and temperature. Fit and align the through-hole controls with the panel before soldering. Verify that the maintained MTS-103 toggles select normal, mute and invert in the intended order.
4. Test one row with both inputs grounded for switching transients, then with audio for mute rejection and clicks. Test pot-zero bleed separately. Sweep the inputs to +10 V and check linearity, noise and the local rails at U401. Check output resistor temperatures under controlled load. Check LED visibility at low current through a sample guide, clipping, channel tracking, crosstalk and full-load current before a larger run. See the [design notes](../README.md) for the provisional power allowance.

## Rebuild and verify

Run in the Rev 2.1 directory with KiCad 9, its Python bindings and standard libraries. The audit uses gerbonara 1.6.3. The guide also needs ReportLab, fontconfig and Liberation Sans. Use an interpreter with access to these packages and pcbnew.

```sh
/usr/bin/python3 build_fab.py
/usr/bin/python3 verify_fab.py
/usr/bin/python3 -B assembly_guide.py
```

The build runs ERC, both board checks, schematic parity, the matrix test and the fit test. It excludes only the six hand-soldered ICs from the rear paste plot. The [readback report](../validation/fab.txt) covers the archives and assembly files. This prototype has no hardware measurements or factory approval yet.
