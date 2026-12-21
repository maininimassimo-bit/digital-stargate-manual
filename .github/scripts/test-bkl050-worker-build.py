"""Verify the Pages search worker and fallback without changing theme files."""
import hashlib
import json
from pathlib import Path
import re
import sys
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hooks import search_worker as hook

site = Path(sys.argv[1])
source_path = next((name for name in hook.SOURCES if (site / name).exists()), next(iter(hook.SOURCES)))
source = site / source_path
expected = '62dc0c1abf895888fdeff423c930f86fa476fbe58c30b50e148329a675567c95'
if source_path.endswith('search.a7633da7.min.js'):
    expected = 'b488b85fc715d78701e507de7531d5d158d6f8ae564845e03b8474dc951bb3ac'
pattern = re.compile(r'<script id="__config" type="application/json">([^<]+)</script>')
configured = []
for page in site.rglob('*.html'):
    configs = pattern.findall(page.read_text(encoding='utf8'))
    if configs:
        assert len(configs) == 1, page
        configured.append(json.loads(configs[0])['search'])
assert configured
original = source.read_bytes() if source.exists() else b''
variant = hook.optimize(source_path, original)
if variant is None:
    assert not any('dsg-search.' in path for path in configured)
    print('Unknown Material version, original worker retained')
else:
    assert hashlib.sha256(variant).hexdigest() == expected
    name = hook.ROOT + 'dsg-search.' + expected[:16] + '.js'
    assert (site / name).read_bytes() == variant
    assert all(path.endswith(name) for path in configured)
    print('PASS: generated worker verified on', len(configured), 'pages')

# Alternate runs in the same interpreter must not carry a previous selection.
html = '<script id="__config" type="application/json">{"search": "../' + source_path + '"}</script>'
for source_file in [None, Mock(content_bytes=original+b'changed')]:
    hook._variants[source_path] = 'previous.js'
    files = Mock()
    files.get_file_from_path.return_value = source_file
    hook.on_files(files, config=None)
    files.append.assert_not_called()
    assert hook.on_post_page(html) == html
print('PASS: missing and changed source leave original URLs intact')
