"""Verify the rendered Material skip links, including pages without a Markdown TOC."""
import html
import re
import sys
from pathlib import Path
from urllib.parse import unquote

site = Path(sys.argv[1])
checked = 0
added = 0
for path in site.rglob('*.html'):
    source = path.read_text(encoding='utf-8')
    if 'data-md-component="skip"' not in source:
        assert 'class="md-main"' not in source, path
        continue
    links = re.findall(r'<a href="#([^"]+)" class="md-skip" tabindex="0">', source)
    assert len(links) == 1, path
    target = unquote(html.unescape(links[0]))
    marker = f'id="{target}"'
    assert source.count(marker) == 1 and source.index(marker) > source.index('<main'), (path, target)
    if target == 'dsg-main-content':
        assert marker + ' tabindex="-1"' in source, path
        added += 1
    checked += 1
assert checked > 0 and added > 0
print(f'PASS: {checked} skip destinations, {added} without Markdown TOC')
