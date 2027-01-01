// Resolve pinned laboratory replacements without touching the original r6 inventory.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');

module.exports = function replacements() {
  const {DSG_UIA_AUDIT_R7:r7, DSG_UIA_AUDIT_R8:r8, DSG_UIA_LTE_R9:r9} = process.env;
  assert([r7,r8,r9].filter(Boolean).length <= 1, 'Choose one laboratory revision');
  const files = {};
  function add(name, file, digest) {
    assert(fs.lstatSync(file).isFile());
    assert.equal(createHash('sha256').update(fs.readFileSync(file)).digest('hex'), digest);
    files[name] = {file, digest};
  }
  if (r7) add('audit-v11.pdf', r7, '66b2248c076f70f461bc28e795f5e3b28ded0a7d722c4d23ff0752c906dcef09');
  if (r8) add('audit-v11.pdf', r8, '959ccc021513faeeac3026ad5c4672d2fd9fb51ef249d5ce264ce284343708d6');
  if (r9) {
    add('audit-v11.pdf', path.join(r9,'audit-v11.pdf'), 'd71d6fa207f50bda0084186f078802ff1f206f55e4af4f7c30bb8dfb277efac6');
    add('profili.pdf', path.join(r9,'profili.pdf'), 'ede9050043c915eefafe870e973903270e3b3a2156fe7eff7d7eb9aed50b2058');
  }
  return files;
};
