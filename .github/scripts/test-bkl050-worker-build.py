"""Verify the Pages search worker and fallback without changing theme files."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hooks import search_worker as hook

site = Path(sys.argv[1])
source_path = next((name for name in hook.SOURCES if (site / name).exists()), next(iter(hook.SOURCES)))
source = site / source_path
expected = '62dc0c1abf895888fdeff423c930f86fa476fbe58c30b50e148329a675567c95'
if source_path.endswith('search.a7633da7.min.js'):
    expected = '11a6e5d20af3aee8ef41f8f558afdf4783922964e1b69d83a2e58efce3fc9ee7'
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
    if source_path.endswith('search.a7633da7.min.js'):
        # Both inputs have been pinned above. Exercise the actual TokenSet.
        subprocess.run(['node', '-e', """
const vm = require('node:vm');
const assert = require('node:assert/strict');
function keys(file) {
  const context = { self: {}, addEventListener() {} };
  vm.runInNewContext(require('node:fs').readFileSync(file, 'utf8'), context);
  const Node = context.self.lunr.TokenSet;
  const one = new Node(), two = new Node();
  one.edges['0'] = { id: 123 };
  two.edges['0'] = { id: 1 };
  two.edges['2'] = { id: 3 };
  return [one.toString(), two.toString()];
}
const [a, b] = keys(process.argv[1]);
const [c, d] = keys(process.argv[2]);
assert.equal(a, b);
assert.notEqual(c, d);
""", str(source), str(site / name)], check=True)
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
