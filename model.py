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


def export_checked(name, components):
    result = cq.Assembly(name=name)
    for key, shape in components:
        result.add(shape, name=key, color=assembly.objects[key].color)
    target = OUT / (name + ".step")
    result.export(str(target))
    imported = cq.importers.importStep(str(target)).solids().vals()
    assert len(imported) == len(components)
    for item, (_, original) in zip(sorted(imported, key=lambda s: s.Volume()),
                                   sorted(components, key=lambda p: p[1].Volume())):
        assert item.isValid() and abs(item.Volume(1e-9)-original.Volume(1e-9)) < 1e-4
        assert (item.Center() - original.Center()).Length < 1e-5


# Keep the same stepped bore and both end faces.
wide = turned([(62,6.4),(62,9),(65,10.5),(69,10.5),(73,10),
               (89,10),(97,10.5),(102,10.5),(102,8.2),(68,8.2),(68,6.4)]).val()
alternate = parts.copy()
alternate[3] = (parts[3][0], wide)
for i, (_, other) in enumerate(parts):
    if i != 3:
        assert wide.intersect(other).Volume() < 1e-6
export_checked("WideGrip", alternate)


def check_removal(items, moving, fixed, travel):
    # Sample along X at 1 mm spacing, including both endpoints.
    group = cq.Compound.makeCompound([items[i-1][1] for i in moving])
    rest = cq.Compound.makeCompound([items[i-1][1] for i in fixed])
    sign = 1 if travel > 0 else -1
    for distance in range(0, travel+sign, sign):
        shifted = group.translate((distance,0,0))
        assert shifted.intersect(rest).Volume() < 1e-6, (moving, distance)
    left, right = (shifted, rest) if sign < 0 else (rest, shifted)
    assert left.BoundingBox().xmax < right.BoundingBox().xmin


for variant in (parts, alternate):
    check_removal(variant, [1,2,3], [4,5,6,7,8], -15)
    check_removal(variant, [4], [5,6,7,8], -42)
check_removal(parts, [8], [1,2,3,4,5,6,7], 12)
check_removal(parts, [7], [1,2,3,4,5,6], 50)
check_removal(parts, [6], [1,2,3,4,5], 105)
print("Sampled removal checks passed")

# Space parts by their actual bounds for an explanatory layout.
exploded = []
cursor = 0
for name, solid in parts:
    bounds = solid.BoundingBox()
    exploded.append((name, solid.translate((cursor-bounds.xmin,0,0))))
    cursor += bounds.xlen + 9
export_checked("Exploded", exploded)

sheet = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 480">',
         '<rect width="1200" height="480" fill="#f3f7fa"/>',
         '<g font-family="sans-serif" fill="#153044" font-size="18">',
         '<text x="42" y="45" font-size="25" font-weight="bold">DentaMod / 02</text>',
         '<text x="1158" y="45" text-anchor="end">EXPLODED SECTION   /   XZ</text>']


def draw_section(shape, x, y, scale, fill):
    for loop in cq.Workplane("XZ").add(shape).section().wires().vals():
        coords = " ".join(f"{x+scale*v.X:.2f},{y-scale*v.Z:.2f}" for v in loop.Vertices())
        sheet.append(f'<polygon points="{coords}" stroke="#17344b" fill="#{fill}"/>')


scale = 1116 / (cursor-9)
for (key, part), fill in zip(exploded, colors):
    draw_section(part, 42, 145, scale, fill)
    mid = 42 + scale * part.BoundingBox().center.x
    sheet.append(f'<text x="{mid}" y="95" text-anchor="middle">{key[:2]}</text>')
sheet += ['<path d="M28 145H1172" stroke="#63798b" stroke-dasharray="9 5"/>',
          '<path d="M42 218H1158" stroke="#b4c5d4"/>',
          '<text x="42" y="256">04   /   INTERCHANGEABLE GRIPS</text>']
for grip, center, label in [(parts[3][1],310,"A   /   18 mm"),(wide,890,"B   /   20 mm")]:
    draw_section(grip, center-82*7, 353, 7, colors[3])
    sheet.append(f'<text x="{center}" y="458" text-anchor="middle">{label}   ·   waist diameter</text>')
(OUT / "Exploded.svg").write_text("\n".join(sheet+["</g></svg>"]), encoding="utf-8")
