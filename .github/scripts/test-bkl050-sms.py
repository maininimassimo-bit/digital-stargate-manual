"""Lock the reviewed PDF diagrams and verify the corresponding HTML transcription."""
import hashlib
from pathlib import Path
import re
from pypdf import PdfReader

docs = Path(__file__).resolve().parents[2] / "docs"
pdf = docs / "assets/DSG-Notifiche-SMS.pdf"
assert hashlib.sha256(pdf.read_bytes()).hexdigest() == "fb839911aac7f63b4dff4c10f091aa9d6770d8aa9eba6b0c36c2abe29d76294c", "Review changed diagrams"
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
for chapter in ("04", "22", "35"):
    text = next((docs / "chapters").glob(chapter + "-*.md")).read_text(encoding="utf-8")
    assert "../operations/continuita-ups-avvisi-sms.md" in text
print(f"PASS: {checked} PDF lines, reviewed revision, five terminal pairs, seven tests, three chapter links")
