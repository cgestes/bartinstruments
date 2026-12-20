# B:RAID 6×6 standalone prototype

Use separate JLCPCB jobs. Check the physical parts and the 1:1 proof before paying. No expansion headers are fitted.

| Job | Upload | Prototype settings |
|---|---|---|
| Main | [Main board](braid-6x6-main-4L.zip) | 140 × 110 mm FR-4, 4 layers, 1.6 mm, tented vias. Order F.Cu, In1 ground, In2 signal, B.Cu. Bottom paste included. |
| Front panel | [Panel](braid-28hp-panel-2L-fit-check.zip) | 142 × 128.5 mm FR-4, 2 layers, 2.0 mm assumed, black solder mask, white legend, ENIG. No assembly. Request removal of order number and production file review. |

The panel has intentional isolated artwork and an empty rear copper layer. Preserve the exposed front gold hatch and the four non-plated mounting slots. Check 60 routed circles in the outline and 4 slots in the drill file. The [KiCad panel](braid-panel.kicad_pcb) is a separate snapshot. Changing the concept SVG does not update the fabrication files.

Print [the fit proof](panel-fit-1to1.pdf) at 100%. Confirm 7.2 mm holes for the 36 Alpha RD902F-40-00D dual A10k pots and 6.2 mm holes for 24 WQP-PJ398SM jacks. These diameters are assumptions. Check bushing length, shaft, washer, pot lug orientation, mounting height, cable access and rail fit with actual parts. These footprints replace unavailable original custom footprints.

## Assembly

The main board can be hand assembled with a rear stencil and reflow equipment. For JLCPCB assembly select bottom only. [BOM](review-BOM.csv) and [CPL](review-CPL.csv) contain the same 226 designators. LCSC numbers are blank. Verify ratings, tolerances, packaging and stock including BV12C, OPA1679, 10 µF 35 V 0603 capacitors and the SMD power header. Confirm rotations, pin 1 and polarity against the actual library parts in the assembly preview. The CPL uses KiCad bottom rotations and absolute Gerber coordinates. Solder all 60 front controls manually after checking alignment.

KiCad 9.0.2 reported zero violations on each board. Independent Gerber readback verified 723 plated drill features including 72 slots on the main board and matched all 60 panel axes to the design CSV. Prototype performance, including bleed at minimum level, has not been measured.
