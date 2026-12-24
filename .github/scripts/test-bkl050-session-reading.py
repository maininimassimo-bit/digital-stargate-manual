"""Check reading order and rendering of the local BKL-050 prototype sets."""

import pypdfium2 as pdf
from pathlib import Path
from pypdf import PdfReader
from collections import Counter, defaultdict
import re, json, unicodedata


def norm(x):
    return re.sub(r"\s|[•\u200b]", "", unicodedata.normalize("NFKC", x))


def check_tables(root, tables):
    """Check the simple rectangular tables produced by the laboratory templates."""
    names = {}

    def index(node):
        if "/Kids" in node:
            assert "/Names" not in node
            for child in node["/Kids"]:
                index(child.get_object())
        else:
            pairs = node["/Names"]
            assert len(pairs) % 2 == 0
            for key, ref in zip(pairs[::2], pairs[1::2]):
                assert key not in names and ref.get_object()["/ID"] == key
                names[key] = ref.idnum

    def attribute(cell, key):
        values = [a[key] for a in cell["/A"] if a.get("/O") == "/Table" and key in a]
        assert len(values) == 1, (cell.get("/S"), key)
        return values[0]

    used = set()

    def header(cell, scope, corner=False):
        assert cell["/S"] == "/TH" and attribute(cell, "/Scope") == scope
        if corner and "/ID" not in cell:  # no TD in the row-label column
            return None
        key = cell["/ID"]
        assert key not in used and names.get(key) == cell.indirect_reference.idnum
        used.add(key)
        return key

    def children(node):
        # Direct marked content is checked by walk, not a row or cell.
        for ref in node["/K"]:
            obj = ref.get_object()
            if not isinstance(obj, int) and obj.get("/Type") != "/MCR":
                yield obj

    index(root["/IDTree"])
    count = 0
    for table in tables:
        rows = list(children(table))
        if rows and rows[0]["/S"] == "/Caption":
            rows = rows[1:]
        assert len(rows) >= 2
        for i, row in enumerate(rows):
            assert row["/S"] == "/TR"
            cells = list(children(row))
            assert len(cells) >= 2
            for cell in cells:
                assert attribute(cell, "/RowSpan") == attribute(cell, "/ColSpan") == 1
            if i == 0:
                columns = [header(c, "/Column", j == 0) for j, c in enumerate(cells)]
                continue
            assert len(cells) == len(columns)
            label = header(cells[0], "/Row")
            for j, cell in enumerate(cells[1:], 1):
                assert cell["/S"] == "/TD"
                refs = attribute(cell, "/Headers")
                assert len(refs) == 2 and set(refs) == {columns[j], label}, (i, j, refs)
                count += 1
    return count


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

    tables = []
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
        if obj.get("/Type") == "/OBJR":
            annotation = obj["/Obj"]
            assert owner["/S"] == "/Link"
            assert parents[annotation["/StructParent"]].indirect_reference.idnum == owner.indirect_reference.idnum
            annotations.append([annotation["/A"]["/URI"], annotation["/Contents"]])
            return
        if owner is not None:
            assert obj.raw_get("/P").idnum == owner.indirect_reference.idnum
        role = obj.get("/S")
        roles[role] += 1
        if role == "/Table":
            tables.append(obj)
        if role in {"/H1", "/H2", "/H3", "/H4", "/H5", "/H6"}:
            headings.append(int(role[-1]))
        if role == "/TH":
            scopes.update(a["/Scope"] for a in obj["/A"] if "/Scope" in a)
        if role == "/LI":
            assert [item.get_object()["/S"] for item in obj["/K"]] == ["/Lbl", "/LBody"]
        if "/K" in obj:
            walk(obj["/K"], obj)

    walk(root["/K"])
    cells = check_tables(root, tables)
    assert cells == roles["/TD"] > 0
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
        rows, columns, expected_tables, links = {
            "collaudo-powerwalker-vevor": (19, 12, 3, 4),
            "continuita-ups-avvisi-sms": (21, 19, 6, 10),
            "profili": (1539, 462, 57, 2),
            "audit-v11": (37, 31, 6, 14),
            "relazione-v10": (34, 38, 7, 31),
            "riepilogo-v10": (16, 23, 5, 13),
        }[f.stem]
        assert scopes == {"/Row": rows, "/Column": columns}
        assert roles["/Table"] == roles["/Caption"] == expected_tables
        if f.stem == "continuita-ups-avvisi-sms" and annotations and annotations[-1][0].endswith("/assets/DSG-Verbale-SMS.txt"):
            links += 1  # The original Rev 3.1 prototype predates the downloadable form.
        assert roles["/Link"] == len(annotations) == links
        assert annotations == json.loads((source / (f.stem + ".json")).read_text(encoding="utf8"))
    else:
        flagged = f.stem in ("2026-07-14_2026-07-15", "2026-07-15_2026-07-16", "2026-07-16_2026-07-17")
        assert roles["/Link"] == len(annotations) == int(flagged)
        if flagged:
            assert annotations == [["https://maininimassimo-bit.github.io/digital-stargate-manual/project/"
                                    "BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17/#q3-raw-01-sessioni-di-luglio",
                                    "Consulta la verifica dei file RAW"]]
        assert scopes == {"/Row": 29, "/Column": 2} and roles["/LI"] > 0
    if numbered:
        assert headings and headings[0] == 1 and headings.count(1) == 1, (f.name, headings[:10])
        assert all(y <= x + 1 for x, y in zip(headings, headings[1:])), f.name
        return dict(document=f.name, pages=len(doc.pages), headings=headings,
                    links=len(annotations), tables=len(tables), data_cells=cells, references=len(order), characters=len(a),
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
        **({"cells": cells} if f.stem in ("collaudo-powerwalker-vevor", "continuita-ups-avvisi-sms") else {}),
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
    if len(sys.argv) == 4 and sys.argv[1] in ("--ups", "--ups-numbered"):
        source, target = map(Path, sys.argv[2:])
        names = {"collaudo-powerwalker-vevor": (5, 65), "continuita-ups-avvisi-sms": (6, 48)}
        assert all({p.stem for p in folder.glob("*.pdf")} == set(names) for folder in (source, target))
        results = []
        for f in sorted(target.glob("*.pdf")):
            numbered = sys.argv[1] == "--ups-numbered"
            result = inspect(f, source, lte=True, numbered=numbered)
            counts = ((result["pages"], result["data_cells"]) if numbered else
                      (result["identical_pages"], result["cells"]))
            assert counts == names[f.stem]
            results.append(result)
        print(json.dumps(results, indent=2))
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
