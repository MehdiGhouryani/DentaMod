"""Generate concept sheets from the two STEP files. Run with Python without -O."""
import csv
from pathlib import Path
import cadquery as cq
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
with (ROOT / "BOM.csv").open() as stream:
    bom = list(csv.DictReader(stream))
titles = ["Blunt cover", "Window sleeve", "Dummy cartridge", "Grip A",
          "Housing", "Drive envelope", "Power envelope", "Rear cap", "Grip B"]
# Local X and outside diameter at each change of slope. Repeated X = shoulder.
profiles = [
 [(0,6),(2,8),(10,14),(14,14),(14,11.8),(18,11.8)],
 [(0,14),(48,14),(48,12.4),(54,12.4)],
 [(0,11.6),(44,11.6)],
 [(0,18),(3,20),(7,20),(11,18),(27,18),(35,21),(40,21)],
 [(0,16),(34,16),(34,21),(36,22),(97,22)],
 [(0,13.6),(55,13.6)],
 [(0,13.6),(37,13.6)],
 [(0,13.6),(5,13.6),(5,22),(10,22),(13,18),(14,12)],
 [(0,18),(3,21),(7,21),(11,20),(27,20),(35,21),(40,21)]]
grip_bore = [(0,12.8),(6,12.8),(6,16.4),(40,16.4)]
bores = [[],[(0,12),(54,12)],[],grip_bore,[(0,14),(97,14)],[],[],[],grip_bore]


def load(filename):
    solids = cq.importers.importStep(str(ROOT / filename)).solids().vals()
    assert len(solids) == len(bom) == 8
    ordered = []
    for row in bom:
        start, length, diameter = map(float, (row['Start_X_mm'],row['Length_mm'],row['Max_OD_mm']))
        def matches(s):
            b = s.BoundingBox()
            return max(abs(b.xmin-start), abs(b.xlen-length), abs(b.ylen-diameter),
                       abs(b.zlen-diameter)) < 1e-4
        solid, = filter(matches, solids)
        assert solid.isValid()
        ordered.append(solid.translate((-start,0,0)))
    return ordered


solids = load("DentaMod.step")
solids.append(load("WideGrip.step")[3])
for i, solid in enumerate(solids):
    section = cq.Workplane("XY").add(solid).section()
    stations = {(round(v.X,4),round(2*v.Y,4)) for v in section.vertices().vals() if v.Y > 1e-5}
    assert stations == set(profiles[i]+bores[i]), (i,stations)
ends = []
for face in solids[1].Faces():
    if face.geomType() == "CYLINDER":
        surface = face._geomAdaptor().Cylinder()
        if abs(surface.Axis().Direction().Z()) > .9999:
            ends.append(tuple(round(v,4) for v in (surface.Location().X(),
                                                   surface.Location().Y(),surface.Radius())))
assert sorted(ends) == [(12,0,3),(38,0,3)]
print("Verified 9 profiles and window ends")

pdf = Canvas(str(HERE/"DentaMod.pdf"), pagesize=landscape(A4), invariant=1)
pdf.setTitle("DentaMod | Concept dimensions | 0.3")
ink, teal, muted, pale = map(HexColor, ["#153044","#00796f","#486375","#d2eeeb"])


def label(x,y,text,size=10,color=ink,bold=False,center=False):
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica",size)
    pdf.setFillColor(color)
    (pdf.drawCentredString if center else pdf.drawString)(x,y,str(text))


def line(x,y,u,v,color=muted):
    pdf.setStrokeColor(color)
    pdf.setLineWidth(.7)
    pdf.line(x,y,u,v)


def tick(x,y):
    line(x-3,y-3,x+3,y+3,ink)


for i, solid in enumerate(solids):
    code = "04B" if i==8 else ("04A" if i==3 else f"{i+1:02}")
    pdf.bookmarkPage(code)
    pdf.addOutlineEntry(code+"  "+titles[i],code)
    label(36,546,"DentaMod",23,teal,True)
    label(198,546,code+"   /   "+titles[i],20,ink,True)
    label(700,548,"CONCEPT    /    0.3",10,muted,True)
    line(36,525,805,525)
    label(36,500,"AXIAL SECTION     /     XZ",10,teal,True)
    length = profiles[i][-1][0]
    diameter = max(d for x,d in profiles[i])
    scale = min(445/length,190/diameter)
    x0, cy = 283-length*scale/2, 363
    x1, top = x0+length*scale,cy+diameter*scale/2
    for wire in cq.Workplane("XZ").add(solid).section().wires().vals():
        path = pdf.beginPath()
        for j,v in enumerate(wire.Vertices()):
            (path.lineTo if j else path.moveTo)(x0+v.X*scale,cy+v.Z*scale)
        path.close()
        pdf.setFillColor(pale)
        pdf.setStrokeColor(ink)
        pdf.drawPath(path,fill=1)
    pdf.setDash([9,3,2,3])
    line(x0-18,cy,x1+18,cy)
    pdf.setDash()
    for x,d in (profiles[i][0],profiles[i][-1]):
        xx = x0+x*scale
        line(xx,cy-d*scale/2-3,xx,230)
        tick(xx,236)
    line(x0,236,x1,236)
    label(283,217,f"{length} mm",12,ink,True,True)
    peak = x0+max(x for x,d in profiles[i] if d==diameter)*scale
    for y in (top,2*cy-top):
        line(peak+2,y,549,y)
        tick(543,y)
    line(543,2*cy-top,543,top)
    pdf.saveState()
    pdf.translate(560,cy)
    pdf.rotate(90)
    label(0,0,f"Ø{diameter} max",11,ink,True,True)
    pdf.restoreState()
    line(582,192,582,510)
    y = 500
    for title, data in [("OUTSIDE",profiles[i]),("BORE",bores[i])]:
        label(603,y,title,10,teal,True)
        label(701,y,"X",10,muted,True)
        label(762,y,"Ø",10,muted,True)
        y -= 7
        line(603,y,803,y)
        if not data:
            label(603,y-16,"Solid section",10,muted)
        for n,(x,d) in enumerate(data,1):
            y -= 18
            label(604,y,f"{n:02}",9,muted)
            label(701,y,x,11)
            label(762,y,d,11)
        y -= 30
    line(36,188,805,188)
    label(36,164,"PROFILE DATUM",10,teal,True)
    label(36,143,"X = 0 at the left face. Read stations from left to right.")
    label(36,126,"Join stations linearly. Repeated X denotes a radial shoulder.")
    label(36,109,"Diameters refer to the turned profile before cutouts.")
    if i == 1:
        label(410,164,"TOP WINDOW    /    +Z",10,teal,True)
        pdf.setStrokeColor(ink)
        pdf.roundRect(411,113,160,30,15)
        label(590,137,"32 × 6   /   ends R3")
        label(590,120,"Centre X = 25, Y = 0")
        label(590,103,"Top wall only")
    else:
        label(410,164,"ASSEMBLY REFERENCE",10,teal,True)
        row = bom[3 if i==8 else i]
        label(410,143,row['Component']+"     /     X origin "+row['Start_X_mm']+" mm")
        label(410,123,"Use either 04A or 04B." if i in (3,8) else "Shared by both grip variants.")
    line(36,80,805,80)
    label(36,51,"A4    /    mm    /    NOT TO SCALE",10,muted,True)
    label(300,51,"Nominal study dimensions only. Not for manufacture or clinical use.",10,muted)
    label(763,51,f"{i+1} / 9",10,teal,True)
    pdf.showPage()
pdf.save()
