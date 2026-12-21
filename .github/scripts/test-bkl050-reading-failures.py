"""Exercise reading-order failures only on disposable numbered prototypes."""
from pathlib import Path
import runpy
import sys
import tempfile

from pypdf import PdfWriter
from pypdf.generic import NameObject, TextStringObject

inspect_pdf = runpy.run_path(str(Path(__file__).with_name("test-bkl050-session-reading.py")))["inspect"]
if not __debug__:
    raise RuntimeError("Assertions required")
source, numbered = map(Path, sys.argv[1:])
sample = numbered / "audit-v11.pdf"
inspect_pdf(sample, source, lte=True, numbered=True)


def elements(item):
    obj = item.get_object()
    if isinstance(obj, list):
        for part in obj:
            yield from elements(part)
    elif isinstance(obj, dict):
        yield obj
        if "/K" in obj:
            yield from elements(obj["/K"])


for defect in ("unmarked", "wrong number", "wrong level", "wrong link", "read twice", "wrong column", "wrong row", "missing header", "duplicate ID", "misdirected ID"):
    writer = PdfWriter(clone_from=sample)
    root = writer.root_object["/StructTreeRoot"]
    footer = writer.pages[0]["/Contents"][-1].get_object()
    data = footer.get_data()
    if defect == "unmarked":
        footer.set_data(data.replace(b"/Artifact", b"/Span"))
    elif defect == "wrong number":
        footer.set_data(data.replace(b"Pagina 1 ", b"Pagina 2 "))
    elif defect == "wrong level":
        heading = next(x for x in elements(root) if x.get("/S") == "/H1")
        heading[NameObject("/S")] = NameObject("/H3")
    elif defect == "wrong link":
        link = next(x for x in elements(root) if x.get("/S") == "/Link")
        link[NameObject("/S")] = NameObject("/Span")
    elif defect == "read twice":
        heading = next(x for x in elements(root) if x.get("/S") == "/H1")
        heading["/P"]["/K"].append(heading.indirect_reference)
    elif defect == "misdirected ID":
        tree = root["/IDTree"]
        while "/Kids" in tree:
            tree = tree["/Kids"][0].get_object()
        names = tree["/Names"]
        names[1], names[3] = names[3], names[1]
    elif defect == "duplicate ID":
        heads = [x for x in elements(root) if x.get("/S") == "/TH" and "/ID" in x]
        heads[1][NameObject("/ID")] = heads[0]["/ID"]
    else:
        cells = [x for x in elements(root) if x.get("/S") == "/TD"]
        refs = [next(a["/Headers"] for a in c["/A"] if "/Headers" in a) for c in cells]
        if defect == "missing header":
            refs[0].pop()
        else:
            index = 0 if defect == "wrong column" else 1
            refs[0][index] = TextStringObject(next(r[index] for r in refs if r[index] != refs[0][index]))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / sample.name
        writer.write(path)
        try:
            inspect_pdf(path, source, lte=True, numbered=True)
        except AssertionError:
            print("rejected", defect)
        else:
            raise AssertionError(defect)
