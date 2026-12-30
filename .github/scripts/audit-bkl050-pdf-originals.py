"""Read-only comparison of 33 public originals with the external r6 lab set."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys

import pypdf

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs'
LTE = DOCS / 'operations/lte-manciano-2026-12-17'
PROFILES = 'Profili-DEM-Fresnel.pdf'
SPECIAL = {
    'audit-v11.pdf': LTE / 'Audit-router-2026-12-17.pdf',
    'relazione-v10.pdf': LTE / 'Relazione-tecnica.pdf',
    'riepilogo-v10.pdf': LTE / 'Riepilogo-tecnico.pdf',
    'profili.pdf': LTE / PROFILES,
    'collaudo-powerwalker-vevor.pdf': DOCS / 'assets/DSG-Collaudo-PowerWalker-VEVOR.pdf',
    'continuita-ups-avvisi-sms.pdf': DOCS / 'assets/DSG-Notifiche-SMS.pdf',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compact(text):
    return ''.join(text.split())


def scale(ticks):
    require(len(ticks) >= 3, 'Missing axis labels')
    (x, y), (end, value) = ticks[0], ticks[-1]

    def read(v):
        return y + (v - x) * (value - y) / (end - x)

    require(max(abs(read(p) - v) for p, v in ticks) < 1e-5, 'Nonlinear axis')
    return read


def paths(ops):
    # This producer draws one filled polygon and six or eight stroked paths.
    # Position offsets apply only to the pinned historical PDF.
    ticks = [[], []]
    strokes, fill = [], []
    for i, (args, op) in enumerate(ops):
        if (op == b'TJ' and i >= 9 and ops[i-9][1] == b'm'
                and ops[i-8][1] == b'l' and ops[i-7][1] == b'B'):
            start, end = ops[i-9][0], ops[i-8][0]
            axis = int(start[1] == end[1])
            label = ''.join(v for v in args[0] if isinstance(v, str))
            ticks[axis].append((float(start[axis]), float(label.replace('\u2212', '-'))))
        if op == b'S' and i >= 81 and ops[i-81][1] == b'm':
            require(all(b == b'l' for _, b in ops[i-80:i]), 'Unexpected stroke')
            strokes.append([p for p, _ in ops[i-81:i]])
        if op == b'h' and i >= 164 and ops[i-164][1] == b'm':
            require(all(b == b'l' for _, b in ops[i-163:i-82]), 'Unexpected polygon')
            fill.append([p for p, _ in ops[i-163:i-82]])
    x, y = map(scale, ticks)
    require(len(fill) == 1 and len(strokes) in (6, 8), 'Unexpected diagram')
    return [[(x(float(a)), y(float(b))) for a, b in line]
            for line in [strokes[0], fill[0], *strokes[1:]]]


def profiles(reader, pages):
    require(len(reader.pages) == 19 and len(pages) == 58, 'Profile inventory')
    require('Le posizioni sono provvisorie.' in pages[0], 'Missing model limitation')
    results = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        name = text.split('Quota (m)\n')[1].split(' \u2014 posizione provvisoria')[0]
        curves = paths(page.get_contents().operations)
        bands = re.findall(r'Banda (\d+) MHz limite F1', text)
        require(len(curves) == 3 + 2 * len(bands), 'Frequency count')
        rows = []
        for index, part in enumerate(pages[1+3*i:4+3*i]):
            if index == 0:
                require(part.startswith(f'{i+1}. {name} '), 'Profile title')
            label = f'Profilo {i+1} \u00b7 {name} \u00b7 campioni {1+27*index}\u2013{27*(index+1)}'
            require(label in part, 'Profile caption')
            require(name in part and re.findall(r'(\d+) MHz F1', part) == bands, 'Site or band')
            samples = [line.split() for line in part.splitlines() if re.match(r'^\d+,\d{3} ', line)]
            require(len(samples) == 27 and all(len(r) == 1+len(curves) for r in samples), 'Sample count')
            rows.extend([[float(v.replace(',', '.')) for v in row] for row in samples])
        dx = max(abs(x - rows[j][0]) for line in curves for j, (x, _) in enumerate(line))
        dy = max(abs(y - rows[j][k+1]) for k, line in enumerate(curves)
                 for j, (_, y) in enumerate(line))
        # Half a displayed unit plus 0.00001 m for PDF coordinate quantization.
        require(dx <= 0.00050001 and dy <= 0.00501, f'Profile {i+1} mismatch')
        results.append(dict(page=i+1, heights=81*len(curves), maxDistanceErrorM=round(dx*1000, 7),
                            maxHeightErrorM=round(dy, 8)))
    return results


def session(original, candidate):
    old = compact(''.join(original).replace('\x7f', ''))
    new = compact(re.sub(r'Pagina [12] di 2', '', '\n'.join(candidate)))
    status = old.split('Stato:')[1].split('KPI')[0]
    require(status in ('GREEN', 'YELLOW', 'ORANGE', 'RED') and 'Stato:'+status in new, 'Session status')
    notes = old.split('Anomalieeosservazioni')[1].split('Nota:')[0]
    require(notes and notes == new.split('Anomalieeosservazioni')[1].split('Notemetodologiche')[0],
            'Session observations')
    window = old.split('Finestramanifest:')[1].split('(Europe/Rome)')[0]
    require('(Europe/Rome)' in new and
            window == new.split('Finestradichiarata:')[1].split('(Europe/Rome)')[0].replace('\u2192', '-'), 'Session time window')
    count = re.search(r'AvviiLIGHTesterniesclusi:\d+\.', old)[0]
    require(count in new and 'DSG-MANIFEST-LIGHT-1.0' in new, 'Session attribution')
    technical = 'PacchettotecnicosenzanuoveacquisizioniLIGHT'
    require((technical in old) == (technical in new), 'Technical session')
    return dict(status=status, technical=technical in old, observations=''.join(original).count('\x7f'))


def compare(src, data, name):
    original = pypdf.PdfReader(BytesIO(src))
    candidate = [p.extract_text() for p in pypdf.PdfReader(BytesIO(data)).pages]
    if name == 'profili.pdf':
        require(sha256(src).hexdigest() == 'fb2251e18e4db9b9c55f20a117f2bf2e007735230b2d26029c271e3fc2c9232a',
                'Review the diagram producer')
        return dict(profiles=profiles(original, candidate))
    pages = [p.extract_text() for p in original.pages]
    if name not in SPECIAL:
        return session(pages, candidate)
    if SPECIAL[name].parent == LTE:
        require(all(p.startswith('Digital StarGate  |  Manciano') for p in pages), 'LTE header')
        body = compact(''.join(p.split('\n', 1)[1] for p in pages).replace('\u2022', ''))
        stream = iter(compact(''.join(p.rsplit('Pagina ', 1)[0] for p in candidate)))
        require(body and all(c in stream for c in body), 'LTE character order')
        return dict(orderedBodyCharacters=len(body))
    # UPS diagrams and blank forms need editorial review even when the words match.
    target = compact(''.join(candidate))
    unmatched = {}
    for i, page in enumerate(pages, 1):
        lines = [j for j, line in enumerate(page.splitlines(), 1)
                 if j > 3 and compact(line) not in target]
        if lines:
            unmatched[str(i)] = lines
    return dict(reviewLinesByPage=unmatched)


def audit(directory):
    reference = json.loads((DOCS / 'project/evidence/BKL-050-R6-CELLS-2026-12-30.json').read_bytes())
    inputs = {p.parent.name+'.pdf': p for p in (DOCS / 'session-reports').rglob('*.pdf')}
    inputs.update(SPECIAL)
    names = {row['file']: row['sha256'] for row in reference['results']}
    require(len(names) == 33 and set(names) == set(inputs) == {p.name for p in directory.glob('*.pdf')},
            'Expected the reviewed 33 pairs')
    results = {}
    for name, path in sorted(inputs.items()):
        src, data = path.read_bytes(), (directory / name).read_bytes()
        require(sha256(data).hexdigest() == names[name], 'Unexpected r6 input: '+name)
        results[name] = dict(source=path.relative_to(DOCS).as_posix(), originalSHA256=sha256(src).hexdigest(),
                             **compare(src, data, name))
    return dict(pypdf=pypdf.__version__, scope='Partial editorial checks only, no approval', results=results)


if __name__ == '__main__':
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
