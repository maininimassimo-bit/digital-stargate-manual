const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { createHash } = require('node:crypto');
const evidence = require('../../docs/project/evidence/BKL-050-PDF-GROUPS-2026-12-27.json');

module.exports = function verify(dir, r5) {
  const documents = structuredClone(evidence.documents);
  const entries = Object.entries(documents);
  if (r5) {
    // Only the archived SMS revision changes. Its table roles must remain identical.
    documents['continuita-ups-avvisi-sms.pdf'].sha256 =
      '9b31fb40eb72a756042f4739a74203f21b547bd7e060697d108595dd4b90edd4';
  }
  assert.equal(entries.length, 33);
  for (const [name, expected] of entries) {
    assert.ok(fs.lstatSync(path.join(dir, name)).isFile(), name);
    const bytes = fs.readFileSync(path.join(dir, name));
    assert.equal(createHash('sha256').update(bytes).digest('hex'), expected.sha256, name);
  }
  return documents;
};
