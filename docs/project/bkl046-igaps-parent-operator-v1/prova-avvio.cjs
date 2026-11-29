'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {makeParentStart} = require('./start_parent.cjs');
const {runWithParent} = require('./run_with_parent.cjs');
const [python, entry, dir] = process.argv.slice(2);
const sha = file => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const policy = path.join(dir, 'policy.json');
const parent = {python, pythonSha256: sha(python), entry, entrySha256: sha(entry),
  policy, subjectSha256: 'a'.repeat(64)};
fs.writeFileSync(policy, JSON.stringify({schema: 'BKL046_IGAPS_PRODUCTION_PARENT_POLICY_V1',
  host: 'DSG-SHARED', pythonSha256: parent.pythonSha256, subjectSha256: 'b'.repeat(64)}),
  {flag: 'wx'});
parent.policySha256 = sha(policy);
const mismatched = makeParentStart(parent);
assert.throws(mismatched, /IGAPS_START_POLICY_BINDING/);
assert.throws(mismatched, /IGAPS_START_USED/);
assert.throws(makeParentStart({...parent, policySha256: '0'.repeat(64)}), /IGAPS_START_PIN/);
assert.throws(() => runWithParent({parent, source: {subjectSha256: 'c'.repeat(64)}}),
  /IGAPS_RUN_SUBJECT_OR_LAYOUT/);
console.log(JSON.stringify({foreignSubjectRejected: true, badPolicyPinRejected: true,
  repeatRejected: true, mismatchedBundleRejected: true, productionParentStarted: false}));