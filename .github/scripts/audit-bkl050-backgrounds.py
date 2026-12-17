"""Screen unresolved text backgrounds. Samples are triage, not a WCAG pass."""
import collections
import json
from pathlib import Path
import sys
from PIL import Image


def luminance(rgb):
    def linear(c):
        value = c / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
    return sum(weight * linear(c) for weight, c in zip((0.2126, 0.7152, 0.0722), rgb))


def ratio(a, b):
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def audit(file):
    row = json.loads(file.read_text(encoding='utf-8'))
    skips = collections.Counter()
    below = []
    items = row.pop('items')
    with Image.open(file.with_suffix('.png')) as image:
        for item in items:
            if 'skip' in item:
                skips[item['skip']] += 1
                continue
            fg = luminance(item['color'])
            samples = []
            for x, y, w, h in item['rects']:
                for dx in (.15, .32, .5, .68, .85):
                    for dy in (.3, .5, .7):
                        px, py = int(x+w*dx), int(y+h*dy)
                        if 0 <= px < image.width and 0 <= py < image.height:
                            bg = image.getpixel((px, py))[:3]
                            samples.append((ratio(fg, luminance(bg)), bg, px, py))
            if not samples:
                skips['outside'] += 1
                continue
            worst, bg, px, py = min(samples)
            if 'hits' in row:
                row['minimum'] = round(worst, 3)
                row['selector'] = item['sel']
            if worst < item['threshold']:
                below.append(dict(selector=item['sel'], fg=item['color'], bg=bg, xy=[px,py],
                                  minimum=round(worst, 3), threshold=item['threshold']))
    return dict(case=file.stem, nodes=len(items), skipped=dict(skips),
                sampled=len(items)-sum(skips.values()), below=below, **row)


rows = [audit(p) for p in sorted(Path(sys.argv[1]).glob('*.json'))]
if '--spot' in sys.argv:
    assert rows and all('hits' in r and r['sampled'] == 1 for r in rows)
else:
    assert len(rows) == 16 and len({row['case'] for row in rows}) == 16
for r in rows:
    print(r['case'], r['nodes'], r['sampled'], len(r['below']), r.get('pending', r.get('hits')))
Path(sys.argv[2]).write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
