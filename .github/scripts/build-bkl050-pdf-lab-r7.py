"""Reorder action and priority in the single verified r6 lab audit, outside the checkout."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import runpy
import sys

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject

previous = runpy.run_path(str(Path(__file__).with_name('build-bkl050-pdf-lab-r6.py')))
digest = '01d4e4a0935bd67295202a423bfbe1569e7420f087777c547894a93b94f5d818'


def move_columns(content):
    # These coordinates belong only to the pinned Chromium print stream.
    def block(match):
        key = int(match[2])
        body = match[3]
        if key == 0 or 3 <= key <= 10:
            body = re.sub(r'(?m)^9 (\d+) 45 ', r'336 \1 44 ', body)
        elif key == 1:
            body = body.replace('54 3207 326 ', '9 3207 326 ')
        elif key == 11:
            body = re.sub(r'(?m)^53 (\d+) 1 ', r'335 \1 1 ', body)
            body = re.sub(r'(?m)^8 (\d+) 46 ', r'8 \1 327 ', body)
            body = re.sub(r'(?m)^54 (\d+) 327 ', r'335 \1 46 ', body)
        elif 16 <= key <= 41 and key % 3 == 1:
            body = body.replace('1 0 0 -1 13 ', '1 0 0 -1 340 ')
        elif 16 <= key <= 41 and key % 3 == 2:
            body = body.replace('1 0 0 -1 58.234375 ', '1 0 0 -1 13.234375 ')
        return match[1] + body + 'EMC'

    stream = re.sub(r'(/\w+ <</MCID (\d+) >>BDC)(.*?)EMC', block, content.decode('latin1'), flags=re.S)
    # Keep marked-content IDs with their original structure nodes.
    for i in range(16, 42, 3):
        pattern = rf'(/NonStruct <</MCID {i} >>BDC.*?EMC)\n(/NonStruct <</MCID {i+1} >>BDC.*?EMC)'
        stream, n = re.subn(pattern, r'\2\n\1', stream, flags=re.S)
        if n != 1:
            raise ValueError('Unexpected cell order')
    return stream.encode('latin1')


def build(source, dest):
    if dest.exists() or dest.is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Use a new file outside the checkout')
    original = source.read_bytes()
    if sha256(original).hexdigest() != digest:
        raise ValueError('Expected the verified r6 audit')
    writer = PdfWriter(clone_from=BytesIO(original))
    collect = previous['collect']
    table = list(collect(writer.root_object['/StructTreeRoot'], '/Table'))[-1]
    rows = list(collect(table, '/TR'))
    if len(rows) != 9:
        raise ValueError('Expected the eight actions and their column headers')
    for row in rows:
        cells = row['/K']
        cells[0], cells[1] = cells[1], cells[0]
    page = writer.pages[3]
    stream = DecodedStreamObject()
    stream.set_data(move_columns(page.get_contents().get_data()))
    page.replace_contents(stream)
    data = previous['lab']['serialize'](writer)
    with dest.open('xb') as f:
        f.write(data)
    print(sha256(data).hexdigest())


if __name__ == '__main__':
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
