"""DentaMod concept. X is the long axis, dimensions in mm."""
import csv
from itertools import combinations
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).resolve().parent
parts = []
assembly = cq.Assembly(name="DentaMod")


def turned(points):
    return cq.Workplane("XY").polyline(points).close().revolve(360, (0, 0), (1, 0))


def cylinder(x, end, r):
    return cq.Workplane("YZ", origin=(x, 0, 0)).circle(r).extrude(end-x)


def add(name, shape, color):
    solid, = shape.solids().vals()
    assert solid.isValid() and solid.Volume() > 0, name
    parts.append((name, solid))
    assembly.add(solid, name=name, color=cq.Color(*color))


white = (.91, .94, .96)
teal = (.02, .56, .56)
slate = (.16, .23, .32)
add("01_BluntCover", turned([(0,0),(0,3),(2,4),(10,7),(14,7),(14,5.9),
                              (18,5.9),(18,0)]), slate)
holder = turned(
    [(14,6),(14,7),(62,7),(62,6.2),(68,6.2),(68,6)])
window = cq.Workplane("XY").center(39,0).slot2D(32,6).extrude(10)
add("02_WindowSleeve", holder.cut(window), white)
add("03_DummyCartridge", cylinder(18,62,5.8), (.46,.79,.86))
add("04_Grip", turned([(62,6.4),(62,9),(65,10),(69,10),(73,9),
                       (89,9),(97,10.5),(102,10.5),(102,8.2),(68,8.2),(68,6.4)]), teal)
add("05_Housing", turned([(68,7),(68,8),(102,8),(102,10.5),(104,11),
                          (165,11),(165,7)]), white)
add("06_DriveEnvelope", cylinder(68,123,6.8), slate)
add("07_PowerEnvelope", cylinder(123,160,6.8), teal)
add("08_RearCap", turned([(160,0),(160,6.8),(165,6.8),(165,11),
                          (170,11),(173,9),(174,6),(174,0)]), slate)

for (a, first), (b, second) in combinations(parts, 2):
    assert first.intersect(second).Volume() < 1e-6, (a,b)
path = OUT / "DentaMod.step"
assembly.export(str(path))
loaded = cq.importers.importStep(str(path)).solids().vals()
assert len(loaded) == len(parts) and all(s.isValid() for s in loaded)
with (OUT / "BOM.csv").open("w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["Component","Qty","Start_X_mm","Length_mm","Max_OD_mm"])
    for name, solid in parts:
        box = solid.BoundingBox()
        writer.writerow([name,1,round(box.xmin,2),round(box.xlen,2),round(box.ylen,2)])
print("STEP round trip OK:", len(loaded), "solids")

# True axial section in XZ at Y=0, including the viewing slot.
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 370">',
       '<rect width="1000" height="370" fill="#f3f7fa"/>',
       '<g font-family="sans-serif" fill="#153044">',
       '<text x="65" y="48" font-size="25" font-weight="bold">DentaMod / 01</text>',
       '<text x="935" y="47" font-size="16" text-anchor="end">AXIAL SECTION   ·   XZ   /   mm</text>']
colors = ['304960','76a596','9ad9f0','00af9e','b4c5d4','536e93','45bba8','304960']
for (name, solid), color in zip(parts, colors):
    section = cq.Workplane("XZ").add(solid).section()
    for wire in section.wires().vals():
        points = ' '.join(f'{65+5*v.X:.2f},{155-5*v.Z:.2f}' for v in wire.Vertices())
        svg.append(f'<polygon points="{points}" fill="#{color}" stroke="#17344b"/>')
svg += ['<path d="M45 155H955" stroke="#39566e" stroke-dasharray="8 4"/>',
        '<path d="M65 188V249M935 195V249M65 238H465M535 238H935" stroke="#39566e" fill="none"/>',
        '<text x="500" y="244" text-anchor="middle" font-size="19">174</text>']
for i, ((name, _), color) in enumerate(zip(parts, colors)):
    x, y = 65+222*(i%4), 292+34*(i//4)
    svg.append(f'<rect x="{x}" y="{y-13}" width="14" height="14" fill="#{color}"/>')
    svg.append(f'<text x="{x+22}" y="{y}" font-size="15">{name.replace("_","  ")}</text>')
(OUT / "Section.svg").write_text('\n'.join(svg+['</g></svg>']), encoding='utf-8')
