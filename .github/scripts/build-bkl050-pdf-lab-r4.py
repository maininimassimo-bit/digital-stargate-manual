"""Reproduce the 33 BKL-050 lab PDFs from verified r2 inputs. No publication."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from urllib.parse import urlparse

from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, RectangleObject

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'docs/project/evidence'


def group_rows(writer, table):
    children = table['/K']
    rows = [r for r in children if isinstance(r.get_object(), dict)
            and r.get_object().get('/S') == '/TR']
    start = children.index(rows[0])
    end = start + len(rows)
    if len(rows) < 2 or list(children[start:end]) != rows:
        raise ValueError('Expected consecutive header and body rows')
    groups = []
    for role, members in [('/THead', rows[:1]), ('/TBody', rows[1:])]:
        group = DictionaryObject({
            NameObject('/Type'): NameObject('/StructElem'),
            NameObject('/S'): NameObject(role),
            NameObject('/P'): table.indirect_reference,
            NameObject('/K'): ArrayObject(members),
        })
        ref = writer._add_object(group)
        groups.append(ref)
        for member in members:
            row = member.get_object()
            if row.raw_get('/P') != table.indirect_reference:
                raise ValueError('Unexpected row parent')
            row[NameObject('/P')] = ref
    # Retain captions and marked content on either side of the rows.
    table[NameObject('/K')] = ArrayObject(list(children[:start]) + groups + list(children[end:]))


def walk(writer, node):
    if node.get('/S') == '/Table':
        group_rows(writer, node)
        return 1
    children = node.get('/K', [])
    if not isinstance(children, list):
        children = [children]
    return sum(walk(writer, v.get_object()) for v in children
               if hasattr(v, 'get_object') and isinstance(v.get_object(), dict))


def adjust_links(data):
    writer = PdfWriter(clone_from=BytesIO(data))
    expected = {'www.octo24.com', 'www.ollo.it'}
    for ref in writer.pages[1]['/Annots']:
        annotation = ref.get_object()
        host = urlparse(annotation['/A']['/URI']).hostname
        if host not in expected:
            continue
        x, y, right, top = map(float, annotation['/Rect'])
        if '/QuadPoints' in annotation or x != 49.5 or right >= 155 or top - y >= 12:
            raise ValueError('Unexpected annotation bounds')
        annotation[NameObject('/Rect')] = RectangleObject([x, y - 0.5, right + 4, top + 0.5])
        expected.remove(host)
    if expected:
        raise ValueError('Missing supplier links')
    return serialize(writer)


def serialize(writer):
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def build(source, dest):
    if dest.is_relative_to(ROOT) or dest.exists():
        raise ValueError('Choose a new directory outside the checkout')
    reference = json.loads((EVIDENCE / 'BKL-050-PDF-READERS-2026-12-24.json').read_bytes())['documents']
    files = sorted(source.glob('*.pdf'))
    if len(files) != 33 or {p.name for p in files} != set(reference):
        raise ValueError('Expected the complete r2 inventory')
    results = {}
    total = 0
    for path in files:
        data = path.read_bytes()
        if sha256(data).hexdigest() != reference[path.name]['sha256']:
            raise ValueError(f'Unexpected r2 input: {path.name}')
        writer = PdfWriter(clone_from=BytesIO(data))
        total += walk(writer, writer.root_object['/StructTreeRoot'])
        result = serialize(writer)
        if path.name == 'continuita-ups-avvisi-sms.pdf':
            result = adjust_links(result)
        results[path.name] = result
    if total != 111:
        raise ValueError('Unexpected table count')
    dest.mkdir()
    for name, result in results.items():
        with (dest / name).open('xb') as stream:
            stream.write(result)
    print(f'{len(results)} laboratory PDFs, {total} tables')


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve())
