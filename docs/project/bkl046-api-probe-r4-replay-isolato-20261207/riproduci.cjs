'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { spawnSync } = require('node:child_process');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const normalize = filename => filename.replaceAll('\\', '/').toLowerCase();
const bundle = process.argv[2] || __dirname;
const manifests = JSON.parse(fs.readFileSync(path.join(bundle, 'ingressi.json'), 'utf8'));
const entries = new Map();
for (const row of manifests) {
  assert.match(row.sha256, /^[a-f0-9]{64}$/);
  const key = normalize(row.path);
  assert(!entries.has(key));
  const bytes = fs.readFileSync(path.join(bundle, row.sha256));
  assert.equal(sha(bytes), row.sha256, row.path);
  entries.set(key, bytes);
}

const prior = 'O:/BKL046-API-probe-R4-Catena-Figli-Reali-20261207';
const current = 'O:/BKL046-API-probe-R4-Rilascio-Incerto-20261207';
const nodePin = 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const node = fs.readFileSync(process.execPath);
assert.equal(sha(node), nodePin);

if (process.argv[3] === 'worker') {
  const virtualFs = Object.freeze({
    readFileSync(filename) {
      if (filename === process.execPath) return Buffer.from(node);
      const bytes = entries.get(normalize(filename));
      assert(bytes, 'Unlisted fixture input: ' + filename);
      return Buffer.from(bytes);
    },
    existsSync(filename) {
      assert.equal(path.basename(filename), 'missing-child-for-custody-test.exe');
      return false;
    },
  });
  const fixtureRequire = name => {
    assert.match(name, /^node:(assert\/strict|crypto|fs|path|vm|events|module|stream|child_process)$/);
    return name === 'node:fs' ? virtualFs : require(name);
  };
  const entry = virtualFs.readFileSync(current + '/collauda.cjs').toString('utf8');
  vm.runInThisContext('(function(require,__dirname){\n' + entry + '\n})',
    { filename: 'pinned-release-fixture.cjs' })(fixtureRequire, bundle);
} else {
  const expected = entries.get(normalize(current + '/riscontro.json'));
  const outputs = [];
  for (let attempt = 0; attempt < 2; attempt++) {
    const run = spawnSync(process.execPath, [__filename, bundle, 'worker'],
      { windowsHide: true, timeout: 90000 });
    if (run.error) throw run.error;
    assert.equal(run.status, 0, run.stderr.toString('utf8'));
    assert.equal(run.stderr.length, 0);
    assert.deepEqual(run.stdout, expected);
    outputs.push(sha(run.stdout));
  }
  const fixture = JSON.parse(expected);
  assert.equal(fixture.baselineCaseCount, 9);
  assert.equal(fixture.releaseCases.length, 6);
  assert(entries.has(normalize(prior + '/riscontro.json')));
  console.log(JSON.stringify({
    schema: 'BKL046_API_PROBE_R4_ISOLATED_REPLAY_V1',
    githubInputs: manifests.filter(row => row.origin === 'github').length,
    vmInputsInVerifiedBundle: manifests.filter(row => row.origin === 'pinned-vm-input').length,
    nodeSha256: nodePin,
    runs: outputs,
    baselineCases: fixture.baselineCaseCount,
    releaseCases: fixture.releaseCases.length,
    authoritativeRegistryAccessesDuringReplay: fixture.authoritativeRegistryAccesses,
    admissionRequested: fixture.admissionRequested,
    pixInsightStarted: fixture.pixInsightStarted,
  }, null, 2));
}