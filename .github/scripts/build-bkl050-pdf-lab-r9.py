"""Write two lab-only copies with names from the verified HTML/PDF.js comparison."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys

from pypdf import PdfWriter
from pypdf.generic import NameObject, TextStringObject

HERE = Path(__file__).resolve().parent
collect = runpy.run_path(str(HERE / 'build-bkl050-pdf-lab-r6.py'))['collect']
INPUTS = {
    'audit-v11.pdf': '959ccc021513faeeac3026ad5c4672d2fd9fb51ef249d5ce264ce284343708d6',
    'profili.pdf': 'fca7da6e62d4cbf4914b410a510a50c6b17bcaeacfe181f35e25a20aad8e4268',
}


def build(audit, profiles, dest):
    if dest.exists() or dest.is_relative_to(HERE.parents[1]):
        raise ValueError('Choose a new folder outside the checkout')
    data = (HERE / 'bkl050-pdf-lab-r9-labels.json').read_text('utf8').encode()
    if sha256(data).hexdigest() != 'e038b88af78a7939b75fc92678c5f6b23ff1e74ba5c94f92f64f8491fe2ffa48':
        raise ValueError('Review the label inventory before rebuilding')
    labels = json.loads(data)
    outputs = {}
    for name, source in zip(INPUTS, (audit, profiles), strict=True):
        original = source.read_bytes()
        if sha256(original).hexdigest() != INPUTS[name]:
            raise ValueError('Unexpected source for ' + name)
        writer = PdfWriter(clone_from=BytesIO(original))
        tables = list(collect(writer.root_object['/StructTreeRoot'], '/Table'))
        # One-based table and column indices. Row zero contains column headings.
        for table, row, column, text in labels[name]:
            rows = list(collect(tables[table-1], '/TR'))
            target = rows[row]['/K'][column-1].get_object()
            role = '/TH' if row == 0 or column == 1 else '/TD'
            if target['/S'] != role or '/Alt' in target or not text.strip():
                raise ValueError((name, table, row, column))
            target[NameObject('/Alt')] = TextStringObject(text)
        result = BytesIO()
        writer.write(result)
        outputs[name] = result.getvalue()
    dest.mkdir()
    for name, content in outputs.items():
        with (dest / name).open('xb') as f:
            f.write(content)
        print(name, sha256(content).hexdigest())


if __name__ == '__main__':
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
