"""Lock the reviewed PDF diagrams and verify the corresponding HTML transcription."""
import hashlib
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from pypdf import PdfReader

docs = Path(__file__).resolve().parents[2] / "docs"
pdf = docs / "assets/DSG-Notifiche-SMS.pdf"
assert hashlib.sha256(pdf.read_bytes()).hexdigest() == "9737a827afcc27d3db6c7b9e8ab700e65185e147e5781d2daad5e32a87a68a2a", "Review changed diagrams"
source = (docs / "operations/continuita-ups-avvisi-sms.md").read_text(encoding="utf-8")
sections = source.split("\n## ")[1:]
pages = PdfReader(pdf).pages
assert len(sections) == len(pages) == 6


def words(text):
    return " ".join(re.sub(r"<[^>]*>", " ", text).replace("_", " ").split()).casefold()


checked = 0
for number, (page, section) in enumerate(zip(pages, sections), 1):
    for index, line in enumerate(page.extract_text().splitlines()):
        if index in (0, 2) or (number == 4 and 7 <= index <= 11) or (number == 6 and index in (6, 7, 28)):
            continue  # Running header/footer, diagram connections and blank fields checked separately.
        assert words(line) in words(section), (number, index, line)
        checked += 1
    for link in page.get("/Annots", []):
        assert link.get_object()["/A"]["/URI"] in section
for a, b in [("L", "A1"), ("N", "A2"), ("11 COM", "6 GND1"), ("14 NO", "1 DIN1"), ("12 NC", "Libero")]:
    assert f'<th scope="row">{a}</th><td>{b}</td>' in sections[3]
assert all(term in words(sections[5]) for term in ("data", "tecnico", "sim", "esito e ora", "esito finale", "firma"))
assert len(re.findall(r"^### 0[1-7] ", sections[5], re.M)) == 7
sms_form = (docs / "assets/DSG-Verbale-SMS.txt").read_text(encoding="utf-8")
assert '](../assets/DSG-Verbale-SMS.txt)' in sections[5]
lines = pages[5].extract_text().splitlines()
assert len(lines) == 29
assert "27.12.2026 - Rev. 3.2" in sms_form
for line in [lines[1], *lines[3:6], *lines[22:28]]:
    assert line in sms_form, line
for field in ("Data", "Tecnico", "SIM", "Esito finale", "Firma"):
    assert len(re.findall(rf"^{field} _+$", sms_form, re.M)) == 1
steps = re.split(r"(?m)^(?=0[1-7] )", sms_form)[1:]
assert len(steps) == 7
for i, step in enumerate(steps):
    assert step.splitlines()[:2] == [lines[8+2*i], lines[9+2*i].split(" ___")[0]]
    fields = ("Esito", "Ora", "Ritardi e anomalie")
    assert re.findall(r"^(.+?) _+$", step.split("\n\n", 1)[0], re.M) == list(fields), i
    for field in fields:
        assert len(re.findall(rf"^{field} _+$", step, re.M)) == 1
assert re.findall(r"^(.+?) _+$", sms_form.split("Prove -", 1)[0], re.M) == ["Data", "Tecnico", "SIM"]
assert re.findall(r"^(.+?) _+$", sms_form.split("Accettare il servizio", 1)[-1], re.M) == [
    "S/N UPS, posa, W e VA, esito Park", "Esito finale", "Firma"
]
print("PASS: SMS form, seven ordered cases, warnings and blank fields")
for chapter in ("04", "22", "35"):
    text = next((docs / "chapters").glob(chapter + "-*.md")).read_text(encoding="utf-8")
    assert "../operations/continuita-ups-avvisi-sms.md" in text
print(f"PASS: {checked} PDF lines, reviewed revision, five terminal pairs, seven tests, three chapter links")


ups = docs / "assets/DSG-Collaudo-PowerWalker-VEVOR.pdf"
assert hashlib.sha256(ups.read_bytes()).hexdigest() == "e720b04230f7c035f6f3bddd55503e26a93326ddd98192474fc0181d2310aeac"
sections = (docs / "operations/collaudo-powerwalker-vevor.md").read_text(encoding="utf-8").split("\n## ")[1:]
form = (docs / "assets/DSG-Verbale-PowerWalker-VEVOR.txt").read_text(encoding="utf-8")
pages = PdfReader(ups).pages
assert len(sections) == len(pages) == 5
checked = 0
for number, (page, section) in enumerate(zip(pages, sections), 1):
    for index, line in enumerate(page.extract_text().splitlines()):
        if index in (0, 2):
            continue
        if number == 1 and index in (6, 9):
            assert all(words(part) in words(section.replace(". ", " ")) for part in re.split(r" {5,}", line))
        elif number == 5 and index in (3, 4, 5, 17, 18, 28, 29):
            assert words(line) in words(form), (index, line)
        elif number == 5 and index == 19:
            assert words(line) in words(section.replace("Dispositivo", ""))
        else:
            assert words(line) in words(section), (number, index, line)
        checked += 1
    for link in page.get("/Annots", []):
        uri = link.get_object()["/A"]["/URI"]
        if uri.startswith("https://ua.powerwalker.com/"):
            assert f"<!-- URI originale del PDF: {uri} -->" in section
            assert "](https://files.plytix.com/" in section and "Quick-Guide_EN.pdf#page=7)" in section
        else:
            assert f"]({uri})" in section
# Match each text block to its own printed row and the HTML column sequence.
# Aggregate field counts alone also pass when phases or devices are exchanged.
register = pages[4].extract_text().splitlines()
assert len(register) == 30
tables = re.findall(r"<table\b.*?</table>", sections[4], re.S)
assert len(tables) == 2


def grid(table, labels, fields):
    root = ET.fromstring(table.replace("<table data-dsg-document>", "<table>", 1))
    headers = root.findall("./thead/tr/th")
    assert all(c.get("scope") == "col" for c in headers)
    assert [c.text for c in headers[1:]] == fields
    rows = root.findall("./tbody/tr")
    assert len(rows) == len(labels)
    result = []
    for row, label in zip(rows, labels):
        assert len(row) == len(fields) + 1
        assert row[0].tag == "th" and row[0].get("scope") == "row" and row[0].text == label
        assert all(cell.tag == "td" and not cell.text and not len(cell) for cell in row[1:])
        result.append(label)
        result.extend(field + " __________" for field in fields)
    return result


measures = ["Ora", "ATS / UPS", "V in / out", "Hz in / out", "% batt. / min"]
outcomes = ["Blackout", "Rientro", "Note / log"]
assert register[7] == "Fase " + " ".join(measures)
legend = register[19].removesuffix(" " + " ".join(outcomes))
assert legend != register[19]
expected = [
    *register[3:7], *grid(tables[0], register[8:17], measures),
    *register[17:19], legend, *grid(tables[1], register[20:25], outcomes),
    " ".join(register[25:28]), *register[28:30],
]
assert [line for line in form.splitlines()[4:] if line.strip()] == expected, "Review UPS form order or blanks"
for chapter in ("04", "35"):
    text = next((docs / "chapters").glob(chapter + "-*.md")).read_text(encoding="utf-8")
    assert "../operations/collaudo-powerwalker-vevor.md" in text
print(f"PASS: {checked} UPS lines, 9 measurement phases, 5 outcomes, 2 chapter links")
