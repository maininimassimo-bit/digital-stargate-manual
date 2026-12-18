"""Check reading order and rendering of the two local BKL-050 prototype sets."""

import pypdfium2 as pdf
from pathlib import Path
from pypdf import PdfReader
from collections import Counter, defaultdict
import re, json, unicodedata


def norm(x):
    return re.sub(r"\s|[•\u200b]", "", unicodedata.normalize("NFKC", x))


def inspect(f, source=Path("session-ua-local"), *, lte=False):
    doc = PdfReader(f)
    root = doc.root_object["/StructTreeRoot"]
    nums = root["/ParentTree"]["/Nums"]
    parents = {nums[i]: nums[i + 1].get_object() for i in range(0, len(nums), 2)}
    runs = defaultdict(list)
    missing = []
    for page in doc.pages:
        stack = []

        def before(op, args, cm, tm):
            if op == b"BDC":
                stack.append(args[1].get("/MCID"))
            if op == b"BMC":
                stack.append(None)
            if op == b"EMC":
                stack.pop()

        def text(t, *args):
            if not norm(t):
                return
            if not stack or stack[-1] is None:
                missing.append(t)
                return
            runs[page.indirect_reference.idnum, stack[-1]].append(t)

        page.extract_text(visitor_operand_before=before, visitor_text=text)
        assert not stack
    order = []
    scopes = Counter()
    roles = Counter()

    annotations = []

    def walk(x, owner=None):
        if isinstance(x, int):
            page = owner["/Pg"]
            key = (page.indirect_reference.idnum, x)
            assert (
                parents[page["/StructParents"]][x].idnum
                == owner.indirect_reference.idnum
            )
            order.append(key)
            return
        obj = x.get_object()
        if isinstance(obj, list):
            for item in obj:
                walk(item, owner)
            return
        if lte and obj.get("/Type") == "/MCR":
            page = obj["/Pg"]
            index = obj["/MCID"]
            assert parents[page["/StructParents"]][index].idnum == owner.indirect_reference.idnum
            order.append((page.indirect_reference.idnum, index))
            return
        if lte and obj.get("/Type") == "/OBJR":
            annotation = obj["/Obj"]
            assert owner["/S"] == "/Link"
            assert parents[annotation["/StructParent"]].indirect_reference.idnum == owner.indirect_reference.idnum
            annotations.append([annotation["/A"]["/URI"], annotation["/Contents"]])
            return
        if owner is not None:
            assert obj.raw_get("/P").idnum == owner.indirect_reference.idnum
        role = obj.get("/S")
        roles[role] += 1
        if role == "/TH":
            scopes.update(a["/Scope"] for a in obj["/A"] if "/Scope" in a)
        if role == "/LI":
            assert [item.get_object()["/S"] for item in obj["/K"]] == ["/Lbl", "/LBody"]
        if "/K" in obj:
            walk(obj["/K"], obj)

    walk(root["/K"])
    logical = "".join("".join(runs.get(k, [])) for k in order)
    expected = (
        (source / f.name)
        .with_suffix(".txt")
        .read_text(encoding="utf8")
    )
    a, b = norm(logical), norm(expected)
    assert a and a == b
    assert not missing and not set(runs) - set(order) and len(order) == len(set(order))
    if lte:
        rows, columns, tables, links = {
            "profili": (1539, 462, 57, 2),
            "audit-v11": (37, 31, 6, 14),
            "relazione-v10": (34, 38, 7, 31),
            "riepilogo-v10": (16, 23, 5, 13),
        }[f.stem]
        assert scopes == {"/Row": rows, "/Column": columns}
        assert roles["/Table"] == roles["/Caption"] == tables
        assert roles["/Link"] == len(annotations) == links
        assert annotations == json.loads((source / (f.stem + ".json")).read_text(encoding="utf8"))
    else:
        assert scopes == {"/Row": 29, "/Column": 2} and roles["/LI"] > 0
    with (
        pdf.PdfDocument(f) as candidate,
        pdf.PdfDocument(source / f.name) as baseline,
    ):
        assert len(candidate) == len(baseline) > 0
        if not lte:
            assert len(candidate) == 2
        for i in range(len(candidate)):
            actual = candidate[i].render(scale=2).to_pil().copy()
            expected_image = baseline[i].render(scale=2).to_pil().copy()
            assert (
                actual.size == expected_image.size
                and actual.mode == expected_image.mode
            )
            assert actual.tobytes() == expected_image.tobytes()
    return dict(
        session=f.stem,
        logical_text_match=True,
        identical_pages=len(doc.pages),
        scopes=scopes,
        items=roles["/LI"],
        references=len(order),
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    import sys
    if len(sys.argv) == 4 and sys.argv[1] == "--lte":
        source, target = map(Path, sys.argv[2:])
        names = {"profili", "relazione-v10", "riepilogo-v10", "audit-v11"}
        assert all({p.stem for p in folder.glob("*.pdf")} == names for folder in (source, target))
        print(json.dumps([inspect(f, source, lte=True) for f in sorted(target.glob("*.pdf"))], indent=2))
        sys.exit(0)
    files = sorted(Path("session-ua-lab").glob("*.pdf"))
    assert len(files) == 27 and {f.name for f in files} == {
        f.name for f in Path("session-ua-local").glob("*.pdf")
    }
    print(json.dumps([inspect(f) for f in files], indent=2))
