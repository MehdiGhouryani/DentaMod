"""Create reference sheets and loose components from the 0.7 STEP files."""
import csv
from pathlib import Path
import cadquery as cq
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

root = Path(__file__).resolve().parent
folder = root/"Parts"
folder.mkdir(exist_ok=True)
with (root/"BOM.csv").open() as f:
    rows = list(csv.DictReader(f))
items = cq.importers.importStep(str(root/"DentaMod07.step")).solids().vals()
wide = cq.importers.importStep(str(root/"DentaMod07_Wide.step")).solids().vals()
items.append(next(s for s in wide if abs(s.BoundingBox().xmin-62)<.001))
for row,s in zip(rows,items,strict=True):
    b=s.BoundingBox()
    for dim,val in zip(list(row.values())[2:],(b.xmin,b.xlen,b.ylen,b.zlen)):
        assert abs(float(dim)-val)<.01
    p=folder/(row["Component"]+".step")
    s.translate((-b.xmin,0,0)).exportStep(str(p))
    single,=cq.importers.importStep(str(p)).solids().vals()
    assert single.isValid() and abs(single.Volume(1e-9)-s.Volume(1e-9))<.001

pdf=Canvas(str(root/"Review07.pdf"),pagesize=(842,595),invariant=True)
pdf.setTitle("DentaMod 07 / assembly review")
colors="223649 c9dae5 94d4e5 00a798 e0e9ef 57728b 74a6ac 223649 223649 00a798 65eeff 00a798".split()
def txt(x,y,text,size=11,bold=False):
    pdf.setFillColor(HexColor("#122f42"))
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica",size)
    pdf.drawString(x,y,text)

def start(title,num):
    txt(40,540,"DentaMod   /   "+title,21,True)
    txt(710,543,"07    /    "+str(num)+" of 3")
    txt(40,32,"CONCEPT    /    mm    /    Not to scale    /    Academic review only",10)
    pdf.setStrokeColor(HexColor("#275465"))
    pdf.setLineWidth(.5)
    pdf.line(40,520,800,520)
    pdf.line(40,58,800,58)

def section(ids,x,y,k,cross=False):
    for i in ids:
        plane=cq.Workplane("YZ",origin=(81,0,0)) if cross else cq.Workplane("XZ")
        wires=plane.add(items[i]).section().wires().vals()
        path=pdf.beginPath()
        for w in wires:
            pts,_=w.sample(.004)
            for j,v in enumerate(pts):
                (path.lineTo if j else path.moveTo)(x+k*(v.y if cross else v.x),y+k*v.z)
            path.close()
        pdf.setFillColor(HexColor("#"+colors[i]))
        pdf.drawPath(path,fill=1,fillMode=0)

start("Axial section    /    XZ",1)
section(range(11),55,368,4.2)
pdf.line(55,280,785.8,280)
for x in (55,785.8):
    pdf.line(x,273,x,337)
txt(390,257,"174 mm",13,True)
txt(55,470,"01   Cover       02   Sleeve       03   Cartridge dummy       04   Grip       05   Housing       08   Rear cap")
txt(55,202,"06   Drive envelope        07   Power envelope        09   Fascia        10   Button        11   Indicator")
txt(55,151,"X = 0 at the front. Housing OD 22. The button reaches Z = 12.3 from the centreline.")
txt(55,125,"Window 34 × 6.6 on +Z. The control panel and rear recess are cosmetic.")
pdf.showPage()
start("Grip alignment    /    YZ at X = 81",2)
for x,i,label in [(215,3,"A    /    Ø19.2"),(615,11,"B    /    Ø20.0")]:
    section([i,4,5],x,350,13,True)
    txt(x-48,190,label,15,True)
txt(60,143,"Housing rib 2.0 wide, X = 72.5 to 99.5. Grip channel 2.4 wide, open at the rear.",12)
txt(60,118,"Nominal side space 0.2 per side. The guide indexes orientation only. No axial latch.",12)
txt(60,93,"Section between grooves. The dark inner disc represents the drive envelope.",12)
pdf.showPage()
start("Component bounds    /    local detail",3)
for i,row in enumerate(rows):
    for x,val in zip((48,295,378,477,578,680),row.values()):
        txt(x,450-25*i,val)
for x,val in zip((48,295,378,477,578,680),("Component","Qty A","Start X","Length","Width","Height")):
    txt(x,480,val,12,True)
txt(48,117,"In version B substitute 04_GripWide for 04_Grip. Both assemblies contain 11 components.")
txt(48,92,"Individual STEP files use local X = 0. Y and Z remain in assembly coordinates.")
pdf.showPage()
pdf.save()
