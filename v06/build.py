"""DentaMod 0.6 | visual study, mm. CadQuery 2.7 and DejaVu Sans."""
from pathlib import Path
import csv
from itertools import combinations
import cadquery as cq

out = Path(__file__).resolve().parent
parts = []
white, dark, teal, ice = (.88,.93,.96),(.035,.085,.145),(.005,.43,.41),(.22,.83,.88)


def add(name, wp, rgb):
    print(name,[round(t.Volume(),3) for t in wp.solids().vals()],flush=True)
    s, = wp.solids().vals()
    assert s.isValid() and s.Volume() > 0, name
    parts.append((name, s, rgb))


def turn(points):
    return cq.Workplane("XY").polyline(points).close().revolve(360,(0,0),(1,0))


def cylinder(x,end,r):
    return cq.Workplane("YZ",origin=(x,0,0)).circle(r).extrude(end-x)


def slot(x,length,width,z,height):
    return cq.Workplane("XY",origin=(x,0,z)).slot2D(length,width).extrude(height)


nose = (cq.Workplane("XY").moveTo(0,0).lineTo(0,2)
        .threePointArc((.4,3.2),(1.5,4)).lineTo(9,6.65)
        .threePointArc((10,6.92),(11,7)).lineTo(14,7).lineTo(14,5.9)
        .lineTo(18,5.9).lineTo(18,0).close().revolve(360,(0,0),(1,0)))
add("01_Cover",nose,dark)
sleeve = turn([(14,6),(14,7),(62,7),(62,6.2),(68,6.2),(68,6)])
sleeve = sleeve.cut(slot(39,34,6.6,0,10))
# Index line across the grip seam.
index = slot(62,6,1.1,6.65,6)
add("02_Sleeve",sleeve.cut(index),white)
add("03_Dummy",cylinder(18,62,5.8),(.32,.72,.81))
grip = (cq.Workplane("XY").moveTo(62,6.4).lineTo(62,8.6)
        .threePointArc((62.47,9.73),(63.6,10.2))
        .lineTo(66,10.2).threePointArc((70,9.8),(76,9.4))
        .lineTo(88,9.4).threePointArc((95,9.7),(102,10.5))
        .lineTo(102,8.2).lineTo(68,8.2).lineTo(68,6.4).close()
        .revolve(360,(0,0),(1,0)))
for x in (77,80,83,86):
    tool = (cq.Workplane("XY").moveTo(x-.55,11).lineTo(x-.55,9.4)
            .threePointArc((x,9.2),(x+.55,9.4)).lineTo(x+.55,11)
            .close().revolve(360,(0,0),(1,0)))
    grip = grip.cut(tool)
add("04_Grip",grip.cut(slot(62,7,1.1,8.45,4)),teal)

housing = turn([(68,7),(68,8),(102,8),(102,10.5),(107,11),(165,11),(165,7)])
add("05_Housing",housing.cut(slot(134,52,10,9,5)).cut(slot(165,5,1,10.5,2)),white)
add("06_DriveDummy",cylinder(68,123,6.8),dark)
add("07_PowerDummy",cylinder(123,160,6.8),teal)
cap = (cq.Workplane("XY").moveTo(160,0).lineTo(160,6.8).lineTo(165,6.8)
       .lineTo(165,11).lineTo(169,11).threePointArc((172.5355339,9.5355339),(174,6))
       .lineTo(174,0).close().revolve(360,(0,0),(1,0)))
port = cq.Workplane("YZ",origin=(172,0,0)).slot2D(8,3).extrude(3)
add("08_RearCap",cap.cut(port).cut(slot(165,5,1,10.5,2)),dark)

panel = slot(134,51.8,9.8,9,2.35).edges(">Z").fillet(.32)
panel = panel.cut(slot(118,14,7,10,3)).cut(slot(153,7,2.3,10,3))
logo = cq.Workplane("XY",origin=(137.2,0,11.05)).text("DentaMod",3.7,.7,font="DejaVu Sans")
add("09_Fascia",panel.cut(logo),dark)
add("10_Pad",slot(118,13.6,6.6,10,2.3).edges(">Z").fillet(.85),teal)
add("11_Indicator",slot(153,6.8,2.1,10,1.6).edges(">Z").fillet(.2),ice)

for (a,s,_),(b,t,_) in combinations(parts,2):
    assert s.intersect(t).Volume()<1e-5,(a,b)

for exploded in (False,True):
    label = "DentaMod06" + ("_Exploded" if exploded else "")
    assembly = cq.Assembly(name=label)
    offsets = [-136,-114,-56,-42,0,105,113,126]
    for i,(name,s,rgb) in enumerate(parts):
        shift = (0,0,0)
        if exploded:
            shift = (offsets[i],0,0) if i<8 else (0,0,18 if i==8 else 32)
        assembly.add(s.translate(shift),name="DM6_"+name,color=cq.Color(*rgb))
    path = out/(label+".step")
    assembly.export(str(path))
    items = cq.importers.importStep(str(path)).solids().vals()
    assert len(items)==len(parts) and all(s.isValid() for s in items)
    for a,b in combinations(items,2):
        assert a.intersect(b).Volume()<1e-5
    print(label,"passed",flush=True)

with (out/"BOM.csv").open("w",newline="") as stream:
    w = csv.writer(stream)
    w.writerow(["Component","Qty","X_origin_mm","Length_mm","Width_mm","Height_mm"])
    for name,s,rgb in parts:
        b=s.BoundingBox()
        w.writerow(["DM6_"+name,1,*[round(v,3) for v in (b.xmin,b.xlen,b.ylen,b.zlen)]])
