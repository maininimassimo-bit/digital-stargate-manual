"""Check every rendered LTE sample against the archived plot data."""
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

folder = Path('operations/lte-manciano-2026-12-17')
data = json.loads((Path('docs') / folder / 'Profili-DEM-Fresnel.json').read_text(encoding='utf-8'))
page = (Path(sys.argv[1]) / folder / 'profili/index.html').read_text(encoding='utf-8')
groups = re.findall(r'<details><summary>\d+\. .*?</details>', page, re.S)
assert len(groups) == len(data) == 19
total = 0
for number, (fragment, p) in enumerate(zip(groups, data), 1):
    root = ET.fromstring(fragment)
    assert root.findtext('summary').startswith(f'{number}. {p["name"]} · ')
    assert p['source'] in root.findtext('p')
    region = root.find('div')
    assert region.get('tabindex') == '0' and region.get('role') == 'region'
    assert p['name'] in region.get('aria-label')
    table = region.find('table')
    assert table.findtext('caption') == f'Profilo {number} · {p["name"]}'
    bands = ['800', '1800'] + (['2100'] if '2100' in p['fresnel'] else [])
    assert set(bands) == set(p['fresnel'])
    headers = table.findall('thead/tr/th')
    assert len(headers) == 4 + 2 * len(bands)
    assert all(h.get('scope') == 'col' for h in headers)
    assert [h.text for h in headers[4:]] == [
        f'{band} MHz {limit} (m)' for band in bands for limit in ('F1', '60% F1')]
    rows = table.findall('tbody/tr')
    assert len(rows) == len(p['distance']) == 81
    for i, row in enumerate(rows):
        assert row[0].tag == 'th' and row[0].get('scope') == 'row'
        assert row[0].text == format(p['distance'][i] / 1000, '.3f').replace('.', ',')
        heights = [p[key][i] for key in ('dem', 'curved', 'los')]
        heights.extend(p['los'][i] - factor * p['fresnel'][band][i]
                       for band in bands for factor in (1, 0.6))
        assert [c.text for c in row.findall('td')] == [
            format(value, '.2f').replace('.', ',') for value in heights], (number, i)
        total += len(row)
print(f'PASS: {len(groups)} profiles, {len(groups)*81} samples, {total} cells')
