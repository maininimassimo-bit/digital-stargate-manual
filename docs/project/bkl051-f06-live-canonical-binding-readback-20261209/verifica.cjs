'use strict';
const fs = require('node:fs');
const crypto = require('node:crypto');
const path = require('node:path');
const assert = require('node:assert/strict');

const stage = process.argv[2];
const target = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const read = (file) => fs.readFileSync(file);
const digest = (raw) => crypto.createHash('sha256').update(raw).digest('hex');
const subjectBytes = read(path.join(stage, 'review-subject.json'));
const subject = JSON.parse(subjectBytes);
const candidate = JSON.parse(read(path.join(stage, 'composizione.json')));
assert.equal(digest(subjectBytes), candidate.subjectSha256);
assert.equal(candidate.subjectSha256, '98750a03d7b83b721edce3f0c588e9c4e8b37ae5f868a14b860ee1128139d759');
assert.equal(candidate.holdsProductionAuthorization, false);
const launch = path.join(stage, 'launcher');
const launcherFiles = Object.entries(subject.launcherMembersSha256);
for (const [file, pin] of launcherFiles) assert.equal(digest(read(path.join(launch, file))), pin, file);
const { verifyInstalled } = require(path.join(launch, 'coordinator-binding.cjs'));
const seen = [];
const readCandidate = {
  readFileSync(p) {
    assert(p.startsWith(target + '/'));
    const rel = p.slice(target.length + 1);
    seen.push(rel);
    return read(path.join(stage, 'common', rel));
  },
};
const checked = verifyInstalled({ fs: readCandidate, crypto });
assert.equal(checked.size, 8);
assert.equal(new Set(seen).size, checked.size);
const evaluation = [];
for (const rel of seen) {
  const local = digest(read(path.join(stage, 'common', rel)));
  try {
    const canonical = digest(read(path.join(target, rel)));
    evaluation.push({ relative: rel, outcome: canonical === local ? 'MATCH' : 'DIFFERENT',
                      candidateSha256: local, installedSha256: canonical });
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    evaluation.push({ relative: rel, outcome: 'MISSING', candidateSha256: local });
  }
}
let live;
try {
  verifyInstalled({ fs, crypto });
  live = 'MATCH';
} catch (error) {
  if (!/^COORDINATION_(SOURCE_CHANGED|CURRENT|REVIEW_SCOPE|CURRENT_REVIEW|MANIFEST|OVERLAY_SOURCE_CHANGED)/.test(error.message)
      && error.code !== 'ENOENT') throw error;
  live = error.code === 'ENOENT' ? 'FILE_MISSING' : error.message;
}
assert.equal(live, 'COORDINATION_SOURCE_CHANGED:CURRENT.json');
assert.equal(evaluation.find(r => r.relative === 'CURRENT.json').installedSha256,
             JSON.parse(process.argv[3]).currentSha256);
process.stdout.write(JSON.stringify({
  candidateSha256: candidate.subjectSha256,
  launcherMembersVerified: launcherFiles.length,
  commonFilesVerifiedInReplica: checked.size,
  liveBinding: live,
  evaluation,
  validationOnly: true,
  admissionRequested: false,
  pixInsightStarted: false,
}) + '\n');

