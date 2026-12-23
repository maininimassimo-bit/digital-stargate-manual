"""Lock the reviewed PDF diagrams and verify the corresponding HTML transcription."""
import hashlib
from pathlib import Path
import re
from pypdf import PdfReader

docs = Path(__file__).resolve().parents[2] / "docs"
pdf = docs / "assets/DSG-Notifiche-SMS.pdf"
assert hashlib.sha256(pdf.read_bytes()).hexdigest() == "11f25cb246054a0ae338b89a6be7c5e6a7d6dd677633a6660ff569849c1e7a50", "Review changed diagrams"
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
assert "22.12.2026 - Rev. 3.1" in sms_form
for line in [lines[1], *lines[3:6], *lines[22:28]]:
    assert line in sms_form, line
for field in ("Data", "Tecnico", "SIM", "Esito finale", "Firma"):
    assert len(re.findall(rf"^{field} _+$", sms_form, re.M)) == 1
steps = re.split(r"(?m)^(?=0[1-7] )", sms_form)[1:]
assert len(steps) == 7
for i, step in enumerate(steps):
    assert step.splitlines()[:2] == [lines[8+2*i], lines[9+2*i].split(" ___")[0]]
    for field in ("Esito", "Ora", "Ritardi e anomalie"):
        assert len(re.findall(rf"^{field} _+$", step, re.M)) == 1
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
for field in ("Ora", "ATS / UPS", "V in / out", "Hz in / out", "% batt. / min"):
    assert form.count("\n" + field + " __________") == 9
for field in ("Blackout", "Rientro", "Note / log"):
    assert form.count("\n" + field + " __________") == 5
for chapter in ("04", "35"):
    text = next((docs / "chapters").glob(chapter + "-*.md")).read_text(encoding="utf-8")
    assert "../operations/collaudo-powerwalker-vevor.md" in text
print(f"PASS: {checked} UPS lines, 9 measurement phases, 5 outcomes, 2 chapter links")
