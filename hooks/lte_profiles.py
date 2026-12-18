"""Render the existing LTE plot series after search indexing, without changing source files."""
from html import escape
import json
from math import isfinite
from pathlib import Path

PAGE = 'operations/lte-manciano-2026-12-17/profili.md'
MARKER = '<!-- LTE-PROFILES -->'


def decimal(value, digits=2):
    return f'{value:.{digits}f}'.replace('.', ',')


def profile_table(p, number):
    name = escape(p['name'])
    source = escape(p['source'])
    bands = sorted(p['fresnel'], key=int)
    if bands not in (['800', '1800'], ['800', '1800', '2100']):
        raise ValueError(f'Unexpected frequency set for {name}')
    series = [p[key] for key in ('distance', 'dem', 'curved', 'los')]
    series.extend(p['fresnel'][band] for band in bands)
    if any(len(s) != 81 or not all(isfinite(x) for x in s) for s in series):
        raise ValueError(f'Incomplete LTE series for {name}')
    headers = ['Distanza (km)', 'Terreno (m)', 'Terreno con curvatura (m)', 'Linea di vista (m)']
    for band in bands:
        headers.extend([f'{band} MHz F1 (m)', f'{band} MHz 60% F1 (m)'])
    rows = []
    for distance, dem, curved, los, *radii in zip(*series):
        values = [dem, curved, los]
        for radius in radii:
            values.extend([los - radius, los - 0.6 * radius])
        cells = ''.join(f'<td>{decimal(v)}</td>' for v in values)
        rows.append(f'<tr><th scope="row">{decimal(distance / 1000, 3)}</th>{cells}</tr>')
    columns = ''.join(f'<th scope="col">{h}</th>' for h in headers)
    return (
        f'<details><summary>{number}. {name} · {decimal(series[0][-1] / 1000, 3)} km</summary>'
        f'<p>Fonte del modello del terreno (DEM) — {source}</p>'
        f'<div class="dsg-lte-samples" role="region" aria-label="Campioni di {name}" tabindex="0" style="overflow-x:auto">'
        f'<table><caption>Profilo {number} · {name}</caption><thead><tr>{columns}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div></details>'
    )


def on_post_page(output, *, page, **kwargs):
    if page.file.src_uri != PAGE:
        return output
    path = Path(page.file.abs_src_path).with_name('Profili-DEM-Fresnel.json')
    profiles = json.loads(path.read_text(encoding='utf-8'))
    if len(profiles) != 19 or output.count(MARKER) != 1:
        raise ValueError('Check LTE profile inventory and insertion point')
    return output.replace(MARKER, ''.join(profile_table(p, i) for i, p in enumerate(profiles, 1)))
