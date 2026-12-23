"""Cross-check VBA sketch inputs against STEP with CadQuery. Does not run VBA."""
from pathlib import Path
import re
import csv
import cadquery as cq

root = Path(__file__).resolve().parent.parent
src = (root / "solidworks/DentaMod.bas").read_text()
rows = list(csv.DictReader((root / "BOM.csv").open()))


def numbers(text):
    return list(map(float, text.replace("#","").split(",")))


offsets = numbers(re.search(r"offsets = Array\((.*?)\)", src)[1])
assert offsets == [float(row["Start_X_mm"]) for row in rows]
blocks = re.split(r"\n +Case \d+\n", src)[1:]
assert len(blocks) == 8
# Reconstruct the actual slot edges in local mm coordinates.
window = cq.Workplane("XY")
for method, args in re.findall(r"^ +sm.Create(Line|Arc) (.*)$", src, re.M):
    values = numbers(args)
    if method == "Line":
        x, y, z, u, v, w = values
        if not window.ctx.pendingEdges:
            window = window.moveTo(x*1000,y*1000)
        else:
            assert (window.val().endPoint()-cq.Vector(x*1000,y*1000,0)).Length < 1e-7
        window = window.lineTo(u*1000,v*1000)
    else:
        x,y,z,a,b,c,u,v,w,direction = values
        assert direction == 1 and abs(a-u)<1e-10 and abs(b+v)<1e-10
        assert (window.val().endPoint()-cq.Vector(a*1000,b*1000,0)).Length < 1e-7
        window = window.threePointArc(((x-b+y)*1000,(y+a-x)*1000),(u*1000,v*1000))
tool = window.close().extrude(10).val()

for wide, file in enumerate(["DentaMod.step", "WideGrip.step"]):
    refs = cq.importers.importStep(str(root/file)).solids().vals()
    assert len(refs) == 8
    for i, block in enumerate(blocks):
        assert rows[i]["Component"] in block
        choices = re.findall(r"points = Array\((.*?)\)\s+expected = ([\d.]+)",block)
        assert len(choices) == (2 if i == 3 else 1)
        coords, expected = choices[0 if wide else -1]
        data = numbers(coords)
        points = [(x,d/2) for x,d in zip(data[::2],data[1::2])]
        shape = cq.Workplane("XY").polyline(points).close().revolve(360,(0,0),(1,0)).val()
        if i == 1:
            shape = shape.cut(tool)
        assert shape.isValid() and abs(shape.Volume(1e-9)-float(expected)) < 1e-4
        shape = shape.translate((offsets[i],0,0))
        ref, = [s for s in refs if (s.Center()-shape.Center()).Length < .001]
        assert shape.cut(ref).Volume() + ref.cut(shape).Volume() < 1e-4, (file,i)
    print(file, "8 profiles and assembly positions match")
