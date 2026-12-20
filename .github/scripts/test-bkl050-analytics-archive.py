"""Check the frozen dashboard and generated alternatives against the chart itself."""
from pathlib import Path
import re
import runpy

root = Path(__file__).resolve().parents[2]
renderer = runpy.run_path(str(root / 'dsg-analytics/dashboard/build_dashboard.py'))


def verify(page):
    svg = re.search(r'<svg\b.*?</svg>', page, re.S)[0]
    bars = re.findall(r'<title>([^<:]+): ([\d.,]+) h; (\d+) sessioni; efficienza ([\d.,]+)%</title>', svg)
    points = re.findall(r'<title>Efficienza ([\d.,]+)%</title>', svg)
    assert bars and len(bars) == len(points) == svg.count('class="bar"')
    expected = []
    sections = svg.split('class="bar"')[1:]
    for (month, hours, count, efficiency), point, section in zip(bars, points, sections):
        assert point == efficiency
        rms = re.search(r'>RMS ([\d.,]+)\u2033</text>', section)
        value = rms[1] + ' arcsec' if rms else 'non disponibile'
        expected.append((month, f'Sessioni {count} \u00b7 Integrazione {hours} h \u00b7 '
                         f'Efficienza {efficiency}% \u00b7 RMS medio {value}'))
    values = re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', page)
    assert expected == values, (expected, values)
    return len(values)


archive = (root / 'docs/analytics/dashboard.html').read_text(encoding='utf8')
assert verify(archive) == 1
assert '2026-07-22T11:41:44+00:00' in archive
assert 'Lug 2026: 31,8 h; 3 sessioni; efficienza 81,6%' in archive
describe = renderer['monthly_description']
chart = renderer['build_monthly_chart']
assert describe([]) == ''
sample = [('2026-07', 3, 31.8, 81.6, 0.79), ('2026-08', 1, 0, 0, None)]
page = chart(sample) + describe(sample)
assert verify(page) == 2
assert '&lt;unsafe&gt;' in describe([('<unsafe>', 1, 1, 1, None)])
for change in ('Lug 2026', 'Sessioni 3', '31,8 h', '81,6%', '0,79 arcsec', 'non disponibile'):
    try:
        verify(chart(sample) + describe(sample).replace(change, 'changed'))
    except AssertionError:
        continue
    raise AssertionError(change)
monthly = renderer['monthly_aggregation'](renderer['read_csv'](root / renderer['SESSIONS_RELATIVE_PATH'], required=True))
months = verify(chart(monthly) + describe(monthly))
print('PASS: archive, missing values, six changes rejected, current monthly groups:', months)
