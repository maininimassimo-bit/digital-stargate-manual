"""Number only the isolated, tagged BKL-050 laboratory copies."""
from io import BytesIO
from pathlib import Path
import re
import sys
import reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, NameObject as N

repo = Path(__file__).resolve().parents[2]
ups = sys.argv[1:2] == ['--ups']
if ups:
    source, target = (Path(s).resolve() for s in sys.argv[2:])
    if not __debug__ or source.is_relative_to(repo) or target.is_relative_to(repo):
        raise ValueError('Use isolated paths outside repository with assertions enabled')
    reports = []
    studies = sorted(source.glob('*.pdf'))
    assert {p.stem for p in studies} == {'collaudo-powerwalker-vevor', 'continuita-ups-avvisi-sms'}
else:
    sessions, lte, target = (Path(s).resolve() for s in sys.argv[1:])
    if not __debug__ or any(p.is_relative_to(repo) for p in (sessions, lte, target)):
        raise ValueError('Use isolated paths outside repository with assertions enabled')
    reports = sorted(sessions.glob('*.pdf'))
    studies = sorted(lte.glob('*.pdf'))
    assert len(reports) == 27 and all(re.fullmatch(r'\d{4}-\d\d-\d\d_\d{4}-\d\d-\d\d', p.stem) for p in reports)
    assert {p.stem for p in studies} == {'audit-v11', 'relazione-v10', 'riepilogo-v10', 'profili'}
target.mkdir()

# Use an embedded TrueType subset and its Unicode map, without changing body fonts.
font_path = Path(reportlab.__file__).parent / 'fonts' / 'Vera.ttf'
pdfmetrics.registerFont(TTFont('Footer', str(font_path)))
buffer = BytesIO()
canvas = Canvas(buffer)
canvas.setFont('Footer', 10)
canvas.drawString(0, 0, 'Pagina 0123456789 di')
canvas.save()
sample = PdfReader(buffer)
fonts = sample.pages[0]['/Resources']['/Font']
font, = (f.get_object() for f in fonts.values() if f.get_object()['/Subtype'] == '/TrueType')
assert '/ToUnicode' in font and '/FontFile2' in font['/FontDescriptor']
key = N('/DSGFooter')

for path in reports + studies:
    doc = PdfReader(path)
    prefix = 'Prova locale - ' if path in reports else 'Prova locale LTE - '
    if ups:
        prefix = 'Prova locale UPS - '
    assert doc.metadata.title == prefix + path.stem
    assert doc.outline and '/StructTreeRoot' in doc.root_object
    writer = PdfWriter(clone_from=doc)
    embedded = font.clone(writer).indirect_reference
    for i, page in enumerate(writer.pages, 1):
        assert page.rotation == 0 and page.cropbox == page.mediabox
        assert page.mediabox.left == page.mediabox.bottom == 0
        resources = page['/Resources']['/Font']
        if key in resources:
            assert resources.raw_get(key) == embedded
        resources[key] = embedded
        label = f'Pagina {i} di {len(doc.pages)}'
        x = (float(page.mediabox.width) - pdfmetrics.stringWidth(label, 'Footer', 10)) / 2
        # Align the footer with the left margin on the LTE report. A distant footer
        # makes PDFium read the narrow final link list as vertical text.
        if path.name == 'relazione-v10.pdf':
            x = 46
        # Chromium leaves its scaled, inverted coordinate system active.
        save = DecodedStreamObject()
        save.set_data(b'q\n')
        footer = DecodedStreamObject()
        footer.set_data((
            '\nQ\n/Artifact <</Type /Pagination /Subtype /Footer>> BDC\n'
            f'q 0.12 0.20 0.31 rg BT /DSGFooter 10 Tf 1 0 0 1 {x:.2f} 16 Tm ({label}) Tj ET Q\nEMC\n'
        ).encode('ascii'))
        original = page.raw_get('/Contents')
        streams = original.get_object()
        parts = list(streams) if isinstance(streams, ArrayObject) else [original]
        page[N('/Contents')] = ArrayObject([writer._add_object(save), *parts, writer._add_object(footer)])
    with (target / path.name).open('xb') as output:
        writer.write(output)
    print(path.stem, len(doc.pages))
