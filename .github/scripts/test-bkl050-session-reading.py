"""Check reading order and rendering of the two local BKL-050 prototype sets."""

import pypdfium2 as pdf
from pathlib import Path
from pypdf import PdfReader
from collections import Counter, defaultdict
import re, json, unicodedata


def norm(x):
    return re.sub(r"\s|[•\u200b]", "", unicodedata.normalize("NFKC", x))


def inspect(f, source=Path("session-ua-local"), *, lte=False, numbered=False):
    doc = PdfReader(f)
    root = doc.root_object["/StructTreeRoot"]
    nums = root["/ParentTree"]["/Nums"]
    parents = {nums[i]: nums[i + 1].get_object() for i in range(0, len(nums), 2)}
    runs = defaultdict(list)
    missing = []
    headings = []
    for number, page in enumerate(doc.pages, 1):
        footer = []
        artifacts = []
        stack = []

        def before(op, args, cm, tm):
            if op == b"BDC":
                props = args[1]
                if numbered and args[0] == "/Artifact" and props.get("/Type") == "/Pagination":
                    assert not stack and "/MCID" not in props and props.get("/Subtype") == "/Footer"
                    artifacts.append(True)
                    stack.append("footer")
                else:
                    stack.append(props.get("/MCID"))
            if op == b"BMC":
                stack.append(None)
            if op == b"EMC":
                stack.pop()

        def text(t, *args):
            if not norm(t):
                return
            if stack and stack[-1] == "footer":
                footer.append(t)
                return
            if not stack or stack[-1] is None:
                missing.append(t)
                return
            runs[page.indirect_reference.idnum, stack[-1]].append(t)

        page.extract_text(visitor_operand_before=before, visitor_text=text)
        assert not stack
        if numbered:
            assert artifacts == [True]
            assert "".join(footer).strip() == f"Pagina {number} di {len(doc.pages)}"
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
        if role in {"/H1", "/H2", "/H3", "/H4", "/H5", "/H6"}:
            headings.append(int(role[-1]))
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
    if numbered:
        assert headings and headings[0] == 1 and headings.count(1) == 1, (f.name, headings[:10])
        assert all(y <= x + 1 for x, y in zip(headings, headings[1:])), f.name
        return dict(document=f.name, pages=len(doc.pages), headings=headings,
                    links=len(annotations), references=len(order), characters=len(a),
                    logical_text_match=True, scopes=scopes)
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
    if len(sys.argv) == 5 and sys.argv[1] == "--numbered":
        sessions, studies, target = map(Path, sys.argv[2:])
        reports = sorted(sessions.glob("*.pdf"))
        lte_files = sorted(studies.glob("*.pdf"))
        assert len(reports) == 27 and len(lte_files) == 4
        assert {p.name for p in reports + lte_files} == {p.name for p in target.glob("*.pdf")}
        results = [inspect(target / p.name, sessions, numbered=True) for p in reports]
        results.extend(inspect(target / p.name, studies, lte=True, numbered=True) for p in lte_files)
        print(json.dumps(results))
        sys.exit(0)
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
