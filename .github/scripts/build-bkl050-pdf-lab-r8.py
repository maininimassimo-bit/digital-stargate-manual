"""Keep the verified r7 priority label on one baseline in a new laboratory copy."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import sys

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject

R7 = '66b2248c076f70f461bc28e795f5e3b28ded0a7d722c4d23ff0752c906dcef09'


def build(source, dest):
    if dest.exists() or dest.is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Use a new file outside the checkout')
    data = source.read_bytes()
    if sha256(data).hexdigest() != R7:
        raise ValueError('Expected the verified r7 audit')
    writer = PdfWriter(clone_from=BytesIO(data))
    page = writer.pages[3]
    stream = page.get_contents().get_data()
    # The source embeds a subset of Arial Bold. Keep its glyph codes and
    # vertical size, combining the two lines in the same marked-content span.
    label = (b'/NonStruct <</MCID 16 >>BDC\nBT\n/F4 14.6599998 Tf\n'
             b'.78 0 0 -1 338 3235 Tm\n<00330055004C00520055004C0057006A> Tj\nET\nEMC')
    updated, count = re.subn(rb'/NonStruct <</MCID 16 >>BDC.*?EMC', label, stream, flags=re.S)
    if count != 1:
        raise ValueError('Unexpected label count')
    result = DecodedStreamObject()
    result.set_data(updated)
    page.replace_contents(result)
    with dest.open('xb') as output:
        writer.write(output)
    print(sha256(dest.read_bytes()).hexdigest())


if __name__ == '__main__':
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
