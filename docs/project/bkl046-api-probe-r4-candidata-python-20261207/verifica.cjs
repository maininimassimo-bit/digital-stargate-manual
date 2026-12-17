'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

const audit = JSON.parse(fs.readFileSync(path.join(__dirname, 'riscontro.json')));
const candidate = path.join(__dirname, 'candidata');
const { FrozenProbePackage } = require(path.join(candidate, 'probe_root_package_r4.cjs'));
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const logicalRoot = audit.candidateRoot + '/';
const result = [];

for (const descriptor of audit.descriptors) {
  function verify(scenario) {
    const virtualFiles = new Map();
    const pin = (name, value) => {
      const file = logicalRoot + name;
      const bytes = Buffer.from(JSON.stringify(value));
      virtualFiles.set(file, bytes);
      return { path: file, byteLength: bytes.length, sha256: sha(bytes) };
    };
    const read = filename => {
      assert(!filename.includes('/state/'), 'Register access in static test');
      if (virtualFiles.has(filename)) return virtualFiles.get(filename);
      if (filename.startsWith(logicalRoot)) {
        const name = filename.slice(logicalRoot.length);
        const data = fs.readFileSync(path.join(candidate, name));
        if (scenario === 'changedModule' && name === 'probe_common_owner_r3.cjs') data[0] ^= 1;
        return data;
      }
      return fs.readFileSync(filename);
    };
    const descriptorPath = logicalRoot + descriptor.name;
    const bytes = read(descriptorPath);
    assert.equal(sha(bytes), descriptor.candidateSha256);
    const descriptorPin = { path: descriptorPath, byteLength: bytes.length, sha256: descriptor.candidateSha256 };
    const review = role => pin('memory-only-test-witness-' + role + '.json', {
      role, decision: 'APPROVED', scope: 'FULL_API_PROBE_OPERATION',
      subjectSha256: role === 'RQ' && scenario === 'historicReview'
        ? descriptor.oldDescriptorSha256 : descriptorPin.sha256,
      nativeStarted: false,
    });
    const host = { fs: { readFileSync: read }, crypto, require,
      cp: { spawn() { throw Error('Process launch in static test'); } } };
    const open = () => new FrozenProbePackage(host, descriptorPin, { ARB: review('ARB'), RQ: review('RQ') });
    if (scenario === 'historicReview') {
      assert.throws(open, /EXACT_WHOLE_OPERATION_REVIEW/);
    } else if (scenario === 'changedModule') {
      assert.throws(open, /PIN_CHANGED/);
    } else {
      const frozen = open();
      frozen.assertCurrent();
      assert.equal(frozen.rootLoaded, false);
    }
    return { scenario, qualified: scenario === 'matchingWitnesses' };
  }

  result.push({
    descriptorSha256: descriptor.candidateSha256,
    cases: ['matchingWitnesses', 'historicReview', 'changedModule'].map(verify),
  });
}

console.log(JSON.stringify({ cases: result, reviewWitnessesInMemoryOnly: true,
  gateAccessed: false, processStarted: false }, null, 2));