"""Create the mixed r9 review bundle from the exact v2 archive, outside the checkout."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

V2 = '130ebdc22f649c47f70b9f8b8eb7fc5d62e2057dcc53558e720c8da104581860'
PINS = {
    'audit-v11.pdf': 'd71d6fa207f50bda0084186f078802ff1f206f55e4af4f7c30bb8dfb277efac6',
    'profili.pdf': 'ede9050043c915eefafe870e973903270e3b3a2156fe7eff7d7eb9aed50b2058',
}
GUIDE = (b'<p>Revisione del 1 gennaio 2027. Audit LTE e Profili in versione r9, altri 31 PDF in versione r6. '
         b'Con un lettore di schermo verifica spazi, unit&agrave; e possibili ripetizioni nelle intestazioni '
         b'e nelle celle. Annota documento, pagina, cella, software e frase ascoltata.</p>')


def replace_once(data, old, new):
    if data.count(old) != 1:
        raise ValueError('Unexpected template')
    return data.replace(old, new)


def build(source, folder, dest):
    if dest.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Use an external destination')
    with source.open('rb') as stream:
        if sha256(stream.read()).hexdigest() != V2:
            raise ValueError('Expected frozen v2')
        with ZipFile(stream) as z:
            files = {name: z.read(name) for name in z.namelist()}
    for name, digest in PINS.items():
        data = (folder / name).read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(name)
        files[name] = data
        html = name[:-4] + '.html'
        files[html] = replace_once(files[html], b'PDF r6 locale', b'PDF r9 locale')
    files['index.html'] = replace_once(files['index.html'], b'</header>', b'</header>' + GUIDE)
    with ZipFile(dest, 'x') as out:
        for name, data in files.items():
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data, compress_type=ZIP_DEFLATED)


if __name__ == '__main__':
    build(*(Path(x) for x in sys.argv[1:]))
