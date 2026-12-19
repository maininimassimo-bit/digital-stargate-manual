"""Negative controls for rendered reports. No historical file is changed."""
import runpy
import tempfile
from pathlib import Path

checks = runpy.run_path(str(Path(__file__).with_name('test-bkl050-report-html.py')))


def rejected(check, *args):
    try:
        check(*args)
    except AssertionError:
        return
    raise AssertionError('Changed content was accepted')


with tempfile.TemporaryDirectory() as work:
    source = Path(work) / 'report-sessione.md'
    source.write_text('# Sessione\n\n**Stato:** `YELLOW`\n\n## Note\n\n- Prima\n- Seconda\n', encoding='utf-8')
    content = ('<article><h1>Sessione<a class="headerlink">¶</a></h1>'
               '<p><strong>Stato:</strong> <code>YELLOW</code></p>'
               '<h2>Note</h2><ul><li>Prima</li><li>Seconda</li></ul></article>')
    compare = checks['compare_content']
    assert compare(source, content) == 5
    for altered in (
        content.replace('YELLOW', 'GREEN'),
        content.replace('<li>Seconda</li>', ''),
        content.replace('Prima</li><li>Seconda', 'Seconda</li><li>Prima'),
        content.replace('h2>', 'p>'),
    ):
        rejected(compare, source, altered)

rows = ''.join(f'<tr><td><a href="{html}">HTML</a><a href="{pdf}">PDF</a></td></tr>'
               for pdf, html in checks['LTE_ALTERNATIVES'].items())
table = f'<table>{rows}</table>'
verify = checks['verify_lte_links']
verify(table)
rejected(verify, table.replace('profili/', 'audit-v11/'))
rejected(verify, table.replace('relazione-v10/', ''))
rejected(verify, table + table)
print('PASS: changed status, omitted or reordered notes, heading loss and incorrect LTE row associations rejected')
