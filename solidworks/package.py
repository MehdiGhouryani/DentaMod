"""Run after check.py. Package tested reference STEP files, local parts and VBA."""
import csv
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import cadquery as cq

root = Path(__file__).resolve().parent.parent
output = root / "downloads/DentaMod-SOLIDWORKS.zip"
output.parent.mkdir(exist_ok=True)
with (root / "BOM.csv").open() as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 8
files = ["DentaMod.step", "WideGrip.step", "Exploded.step", "BOM.csv",
         "drawings/DentaMod.pdf", "solidworks/DentaMod.bas", "solidworks/README.md"]


def read(path):
    items = cq.importers.importStep(str(path)).solids().vals()
    assert all(s.isValid() and s.Volume()>0 for s in items)
    return items


def same(a,b):
    assert a.cut(b).Volume()+b.cut(a).Volume() < 1e-4


with TemporaryDirectory() as tmp:
    work = Path(tmp)
    archive = work / output.name
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        intro = (root/"solidworks/START.txt").read_text(encoding="utf8")
        z.writestr("START.txt",intro.replace("\n","\r\n").encode("utf-8-sig"))
        for f in files:
            z.write(root/f,f)
        for f in files[:3]:
            items = read(root/f)
            assert len(items) == 8
            for a,b in combinations(items,2):
                assert a.intersect(b).Volume() < 1e-6
            if f == "Exploded.step":
                ordered = sorted(items,key=lambda s:s.BoundingBox().xmin)
                for i,s in enumerate(ordered):
                    same(s.translate((-s.BoundingBox().xmin,0,0)),base[i])
                continue
            if f == "DentaMod.step":
                base = []
            for i,row in enumerate(rows):
                x = float(row["Start_X_mm"])
                length = float(row["Length_mm"])
                part, = [s for s in items if abs(s.BoundingBox().xmin-x)<1e-4
                         and abs(s.BoundingBox().xlen-length)<1e-4]
                local = part.translate((-x,0,0))
                name = row["Component"]
                if f == "WideGrip.step":
                    if i!=3:
                        same(local,base[i])
                        continue
                    name += "_B"
                else:
                    base.append(local)
                path = work/(name+".step")
                local.exportStep(str(path))
                single, = read(path)
                same(single.translate((x,0,0)),part)
                z.write(path,"Parts/"+path.name)
    with ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist())==17
        for f in files:
            assert z.read(f)==(root/f).read_bytes()
    output.write_bytes(archive.read_bytes())
    print(output.name, output.stat().st_size, "bytes. All checks passed.")
