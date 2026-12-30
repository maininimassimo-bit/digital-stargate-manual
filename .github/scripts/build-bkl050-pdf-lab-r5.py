"""Refresh only the SMS transcript in a verified external r4 laboratory set."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys

from pypdf import PdfWriter

HERE = Path(__file__).resolve().parent
lab = runpy.run_path(str(HERE / 'build-bkl050-pdf-lab-r4.py'))
audit = runpy.run_path(str(HERE / 'audit-bkl050-ups-transcript.py'))


def build(site, source, numbered, dest):
    if dest.exists() or dest.is_relative_to(lab['ROOT']):
        raise ValueError('Choose a new directory outside the checkout')
    reference = json.loads((lab['EVIDENCE'] / 'BKL-050-PDF-GROUPS-2026-12-27.json').read_bytes())['documents']
    if len(reference) != 33 or set(reference) != {p.name for p in source.glob('*.pdf')}:
        raise ValueError('Expected the complete r4 inventory')
    files = {name: (source / name).read_bytes() for name in reference}
    for name, data in files.items():
        if sha256(data).hexdigest() != reference[name]['sha256']:
            raise ValueError(f'Unexpected r4 input: {name}')
    expected = json.loads((HERE / 'bkl050-sms-rev32.json').read_bytes())
    slug = expected['slug']
    record = audit['check'](site, numbered, slug)
    digest = record.pop('pdf_sha256')
    if record != expected:
        raise ValueError('Check the reviewed SMS revision')
    name = slug + '.pdf'
    data = (numbered / name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError('SMS input changed during review')
    writer = PdfWriter(clone_from=BytesIO(data))
    if lab['walk'](writer, writer.root_object['/StructTreeRoot']) != 6:
        raise ValueError('Review SMS table count')
    files[name] = lab['adjust_links'](lab['serialize'](writer))
    dest.mkdir()
    for filename, data in files.items():
        with (dest / filename).open('xb') as stream:
            stream.write(data)
    for document in audit['DOCS']:
        audit['check'](site, dest, document)
    print('SMS revision 3.2 and 32 unchanged copies', sha256(files[name]).hexdigest())


if __name__ == '__main__':
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
