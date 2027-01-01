const assert = require('node:assert/strict');
const verify = require('./check-bkl050-compatibility.cjs');
const current = require('../../docs/project/evidence/BKL-050-BROWSER-EXTENDED-2027-01-01.json');
const historical = require('../../docs/project/evidence/BKL-050-BROWSER-EXTENDED-2026-12-17.json');
verify(current);
assert.throws(() => verify(historical), /ResizeObserver/);
const {rows} = current;
assert.throws(() => verify({rows: rows.slice(0, 72)}), /Missing cases 60/);
assert.throws(() => verify({rows: [rows[1], ...rows.slice(1)]}), /Duplicate/);
for (const [field, value, reason] of [
  ['status', 404, /HTTP/], ['title', rows[1].title, /Title/], ['scheme', 'slate', /Theme/],
  ['navigation', false, /Navigation/], ['width', 1024, /Viewport/], ['version', '1.0', /Mixed versions/],
  ['scrollWidth', rows[0].width + 2, /Width/], ['overflow', true, /Overflow/],
  ['errors', ['unhandled exception'], /Page errors/], ['route', 'missing/', /unexpected case/],
]) {
  const changed = [{...rows[0], [field]: value}, ...rows.slice(1)];
  assert.throws(() => verify({rows: changed}), reason);
}
console.log('PASS current matrix and 13 negative checks');
