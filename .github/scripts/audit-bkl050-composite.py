"""Compare browser-composited highlight fills with the text-free background."""
import collections
import json
from pathlib import Path
import sys
from PIL import Image


def luminance(rgb):
    def linear(channel):
        v = channel / 255
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return sum(a * linear(b) for a, b in zip((.2126, .7152, .0722), rgb))


def measure(file, row):
    info = {key: row[key] for key in ('i', 'reason', 'sel')}
    if 'skip' in row:
        return dict(info, skip=row['skip'])
    images = []
    for kind in ('bg', 'fg', 'control'):
        with Image.open(file.with_name(f"{file.stem}-{row['i']}-{kind}.png")) as im:
            images.append(im.convert('RGB'))
    samples = []
    for point in row['points']:
        bg, fg, control = (im.getpixel(tuple(point)) for im in images)
        if max(abs(x-y) for x, y in zip(bg, control)) < 32:
            continue
        a, b = sorted((luminance(bg), luminance(fg)))
        samples.append(((b+.05)/(a+.05), fg, bg))
    if not samples:
        return dict(info, skip='control')
    low, fg, bg = min(samples)
    return dict(info, sampled=len(samples), total=len(row['points']), fill=row['fill'],
                minimum=round(low, 3), threshold=row['threshold'], below=low < row['threshold'],
                foreground=fg, background=bg)


def audit(folder):
    results = {}
    for file in sorted(folder.glob('*.json')):
        rows = [measure(file, row) for row in json.loads(file.read_text(encoding='utf8'))]
        results[file.stem] = rows
        print(file.stem, len(rows), collections.Counter(
            r.get('skip') or ('below' if r['below'] else 'above') for r in rows))
    return results


if __name__ == '__main__':
    data = audit(Path(sys.argv[1]))
    if len(data) != 16:
        raise ValueError('Expected the complete 16-case matrix')
    Path(sys.argv[2]).write_text(json.dumps(data, indent=2)+'\n', encoding='utf8')
    invalid = [(case, row['i']) for case, rows in data.items() for row in rows
               if (row.get('skip') and not (row['skip'] == 'no-direct-text' and row['sel'] == ':root'))
               or row.get('sampled') != row.get('total')]
    if invalid:
        raise ValueError(f'Incomplete samples, inspect or repeat affected cases: {invalid}')
