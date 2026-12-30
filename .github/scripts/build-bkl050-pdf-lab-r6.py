"""Repair row labels in the verified r5 LTE action table, outside the checkout."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, TextStringObject

lab = runpy.run_path(str(Path(__file__).with_name('build-bkl050-pdf-lab-r4.py')))
TARGET = 'audit-v11.pdf'


def collect(o, role):
    if isinstance(o, list):
        for v in o:
            yield from collect(v, role)
    elif hasattr(o, 'get_object'):
        x = o.get_object()
        if isinstance(x, dict):
            if x.get('/S') == role:
                yield x
            else:
                yield from collect(x.get('/K'), role)


def repair(data):
    writer = PdfWriter(clone_from=BytesIO(data))
    root = writer.root_object['/StructTreeRoot']
    tables = list(collect(root, '/Table'))
    rows = list(collect(tables[-1], '/TR'))
    leaf, = root['/IDTree']['/Kids']
    names = leaf.get_object()['/Names']
    if len(tables) != 6 or len(rows) != 9 or len(names) != 124:
        raise ValueError('Unexpected LTE table or ID tree')
    priority, action, check = [c.get_object() for c in rows[0]['/K']]
    new_id = TextStringObject('node00000435')
    if '/ID' in priority or new_id in names or action['/ID'] != 'node00000437':
        raise ValueError('Unexpected column identifiers')
    priority[NameObject('/ID')] = new_id
    pos = names.index(action['/ID'])
    names.insert(pos, priority.indirect_reference)
    names.insert(pos, new_id)
    for row in rows[1:]:
        first, second, third = [c.get_object() for c in row['/K']]
        label = first['/ID']
        if (first['/A'][0]['/Scope'] != '/Row'
                or second['/A'][0]['/Headers'] != [action['/ID'], label]
                or third['/A'][0]['/Headers'] != [check['/ID'], label]):
            raise ValueError('Unexpected cell associations')
        for field in ('/S', '/A'):
            key = NameObject(field)
            first[key], second[key] = second[key], first[key]
        second[NameObject('/ID')] = first.pop('/ID')
        names[names.index(label) + 1] = second.indirect_reference
        first['/A'][0]['/Headers'][0] = new_id
    if names[::2] != sorted(set(names[::2])) or any(
            ref.get_object()['/ID'] != key for key, ref in zip(names[::2], names[1::2])):
        raise ValueError('Broken header ID mapping')
    result = lab['serialize'](writer)
    def streams(content):
        return [page.get_contents().get_data() for page in PdfReader(BytesIO(content)).pages]
    if streams(data) != streams(result):
        raise ValueError('Changed page contents')
    return result


def build(source, dest):
    if dest.exists() or dest.is_relative_to(lab['ROOT']):
        raise ValueError('Choose a new directory outside the checkout')
    reference = json.loads((lab['EVIDENCE'] / 'BKL-050-PDF-GROUPS-2026-12-27.json').read_bytes())['documents']
    reference['continuita-ups-avvisi-sms.pdf']['sha256'] = '9b31fb40eb72a756042f4739a74203f21b547bd7e060697d108595dd4b90edd4'
    if len(reference) != 33 or set(reference) != {p.name for p in source.glob('*.pdf')}:
        raise ValueError('Expected complete r5 set')
    files = {name: (source / name).read_bytes() for name in reference}
    for name, data in files.items():
        if sha256(data).hexdigest() != reference[name]['sha256']:
            raise ValueError('Unexpected r5 input: ' + name)
    files[TARGET] = repair(files[TARGET])
    dest.mkdir()
    for name, data in files.items():
        with (dest / name).open('xb') as stream:
            stream.write(data)
    print(TARGET, sha256(files[TARGET]).hexdigest())


if __name__ == '__main__':
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
