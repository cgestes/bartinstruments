"""Light guide and switch fit coupons. All dimensions in mm."""
import cadquery as c
from pathlib import Path
out=Path(__file__).parent
# PCB front face at z=0. Light entrance 1 mm above PCB.
gap=10.0
plate=2.0
guide=(c.Workplane('XY').workplane(offset=1).rect(1.6,2.9)
       .workplane(offset=gap-1.6).circle(.8).loft(ruled=True)
       .faces('>Z').workplane().circle(.8).extrude(.6)
       .faces('>Z').workplane().circle(1.175).extrude(plate))
assert guide.val().isValid()
c.exporters.export(guide,str(out/'guide.step'))
c.exporters.export(guide,str(out/'guide.stl'),tolerance=.01)
# Test the MTS-103 body and bushing between plates at the actual stack height.
# Two spacer blocks leave the lug strip and the threaded section accessible.
base=c.Workplane('XY').box(16,21,1.6,centered=(True,True,False)).translate((0,0,-1.6))
base=base.faces('>Z').workplane().pushPoints([(0,i*4.8) for i in [-1,0,1]]).slot2D(2.5,1.3).cutThruAll()
lid=c.Workplane('XY').box(16,21,plate,centered=(True,True,False)).faces('>Z').workplane().hole(6.4)
for x in (-6.25,6.25):
 base=base.union(c.Workplane('XY').box(3.5,21,gap,centered=(True,True,False)).translate((x,0,0)))
for obj,label in [(base,'switch-base'),(lid,'switch-lid')]:
 assert obj.val().isValid()
 c.exporters.export(obj,str(out/(label+'.stl')),tolerance=.01)

