'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {compileFunction} = require('node:vm');

const SUBJECT = 'f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766';
const ENTRY = 'f1b81a2bb1f3c56f92e378b662db79dcbc2fbea5d77e406428c4f8f93224cd1f';
const DIGEST = value => crypto.createHash('sha256').update(value).digest('hex');
const BASE = 'O:\\BKL046-IGAPS-candidata-revisione-v6';

function readCandidate(bundle) {
  const entry = path.join(bundle, 'candidate_entry.cjs');
  const bytes = fs.readFileSync(entry);
  assert.equal(DIGEST(bytes), ENTRY, 'Pinned candidate entry changed');
  const slot = {exports: {}};
  compileFunction(bytes.toString('utf8'), ['require', 'module', 'exports'], {filename: entry})(
    require, slot, slot.exports);
  const {openCandidate} = slot.exports;
  assert.throws(() => openCandidate(bundle, '0'.repeat(64)), /IGAPS_CANDIDATE_HASH/);
  const result = openCandidate(bundle, SUBJECT);
  const members = Object.entries(result.source.modules).map(([name, raw]) => [name, DIGEST(raw)]);
  assert.deepEqual(Object.fromEntries(members), result.subject.memberSha256);
  assert.equal(members.length, 57);
  return {
    subjectSha256: result.source.subjectSha256,
    operation: result.subject.operation,
    pinnedMembers: members.length,
    installedR4: Object.fromEntries(Object.entries(result.r4Sources).map(([name, raw]) => [name, DIGEST(raw)])),
    bootstrappedModules: 0,
    wrongSubjectRejected: true
  };
}

assert.equal(process.platform, 'win32');
assert.equal(process.env.COMPUTERNAME?.toUpperCase(), 'DSG-SHARED');
const one = readCandidate(path.join(BASE, 'build-a'));
const two = readCandidate(path.join(BASE, 'build-b'));
assert.deepEqual(one, two);
console.log(JSON.stringify({
  schema: 'BKL046_IGAPS_V6_CANONICAL_LOADER_PREFLIGHT_V1',
  ...one,
  buildsVerified: 2,
  reviewAuthenticityVerified: false,
  enrollmentConsumed: false,
  admissionRequested: false,
  pixInsightStarted: false,
  scientificClosures: 0
}, null, 2));
