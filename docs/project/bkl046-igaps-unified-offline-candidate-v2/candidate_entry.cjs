'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {compileFunction} = require('node:vm');

const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const hex = /^[a-f0-9]{64}$/;
const r4 = 'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1';
const state = path.join(r4, 'state');
const installed = {
  'CURRENT.json': 'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd',
  'MANIFEST-R4.json': '61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
  'coordinator.py': 'd09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335',
  'original-parent-adapter.cjs': '2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2'
};

function exact(file, pin, limit = 131072) {
  assert(hex.test(pin) && path.isAbsolute(file) &&
    fs.realpathSync.native(file) === path.normalize(file), 'IGAPS_CANDIDATE_EXACT_PATH');
  const ref = fs.lstatSync(file, {bigint: true});
  assert(ref.isFile() && !ref.isSymbolicLink() && ref.nlink === 1n &&
    ref.size > 0n && ref.size <= BigInt(limit), 'IGAPS_CANDIDATE_FILE');
  const same = row => ['dev', 'ino', 'size', 'mtimeNs', 'birthtimeNs', 'nlink']
    .every(key => ref[key] === row[key]);
  const fd = fs.openSync(file, 'r');
  try {
    assert(same(fs.fstatSync(fd, {bigint: true})), 'IGAPS_CANDIDATE_FILE_MOVED');
    const raw = fs.readFileSync(fd);
    assert(BigInt(raw.length) === ref.size && same(fs.fstatSync(fd, {bigint: true})) &&
      same(fs.lstatSync(file, {bigint: true})), 'IGAPS_CANDIDATE_FILE_CHANGED');
    assert.equal(sha(raw), pin, 'IGAPS_CANDIDATE_HASH');
    return raw;
  } finally {
    fs.closeSync(fd);
  }
}

function openCandidate(bundle, subjectSha256) {
  const subjectPath = path.join(bundle, 'launcher-subject.json');
  const subjectBytes = exact(subjectPath, subjectSha256);
  const subject = JSON.parse(subjectBytes);
  assert(subject.scope === 'BKL046_IGAPS_COMPLETE_VM_LAUNCHER' &&
    subject.operation === 'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001' &&
    subject.commonR4ManifestSha256 === installed['MANIFEST-R4.json'], 'IGAPS_CANDIDATE_SCOPE');
  const modules = Object.create(null);
  for (const [name, digest] of Object.entries(subject.memberSha256)) {
    assert(/^[A-Za-z0-9_-]+\.(?:cjs|js|py|ps1)$/.test(name), 'IGAPS_CANDIDATE_MEMBER_NAME');
    modules[name] = exact(path.join(bundle, name), digest);
  }
  assert(modules['candidate_entry.cjs'] && modules['run_science.cjs'], 'IGAPS_CANDIDATE_ENTRY');
  const r4Sources = Object.fromEntries(Object.entries(installed)
    .map(([name, pin]) => [name, exact(path.join(r4, name), pin)]));
  const canonical = JSON.parse(r4Sources['CURRENT.json']);
  assert(canonical.sharedState === state && canonical.manifestSha256 === installed['MANIFEST-R4.json'],
    'IGAPS_CANDIDATE_CURRENT');
  const cache = new Map();
  function load(name) {
    assert(Object.hasOwn(modules, name) && name.endsWith('.cjs'), 'IGAPS_CANDIDATE_IMPORT');
    if (cache.has(name)) return cache.get(name).exports;
    const file = path.join(bundle, name);
    const slot = {exports: {}};
    cache.set(name, slot);
    compileFunction(modules[name].toString('utf8'),
      ['require', 'module', 'exports', '__filename', '__dirname'], {filename: file})(spec => {
      if (spec.startsWith('node:')) return require(spec);
      assert(spec.startsWith('./'), 'IGAPS_CANDIDATE_IMPORT');
      return load(spec.slice(2));
    }, slot, slot.exports, file, bundle);
    return slot.exports;
  }
  return {subject, subjectPath, source: {subjectBytes, subjectSha256, modules}, load, r4Sources};
}

function prepareCandidate({bundle, subjectSha256, layout, parent, authorization, archiveRoots, claimsRoot, onRetained}) {
  const candidate = openCandidate(bundle, subjectSha256);
  const {subject, subjectPath, source, load, r4Sources} = candidate;
  const profile = subject.windowProfile;
  assert(profile?.status === 'QUALIFIED_FOR_REVIEW' && typeof profile.title === 'string' &&
    profile.selector && hex.test(profile.evidenceSha256), 'IGAPS_CANDIDATE_QT_PROFILE_REQUIRED');
  assert(process.env.COMPUTERNAME?.toUpperCase() === 'DSG-SHARED' &&
    layout.moduleDir === bundle && subjectSha256 === authorization.expected.subjectSha256 &&
    layout.trustSha256 === authorization.pins.bootstrapTrust &&
    typeof onRetained === 'function', 'IGAPS_CANDIDATE_AUTH_SCOPE');
  const policy = JSON.parse(exact(parent.policy, parent.policySha256, 65536));
  const trust = JSON.parse(exact(policy.parentTrustFile, policy.parentTrustSha256, 8192));
  const publicKey = crypto.createPublicKey(authorization.signer).export({type: 'spki', format: 'der'}).toString('base64');
  assert(policy.subjectFile === subjectPath && policy.subjectSha256 === subjectSha256 &&
    policy.dispatchRoot === layout.dispatchRoot && policy.numericalRoot === layout.root &&
    policy.node === layout.nodeExecutable && policy.nodeSha256 === layout.nodeSha256 &&
    policy.pythonSha256 === parent.pythonSha256 && trust.operatorPublic === publicKey &&
    trust.subjectSha256 === subjectSha256, 'IGAPS_CANDIDATE_PARENT_SCOPE');
  assert(archiveRoots.length === 2 && archiveRoots.every(item =>
    policy.archiveRoots[item.role]?.path === item.resolved), 'IGAPS_CANDIDATE_ARCHIVE_ROOTS');
  exact(parent.python, parent.pythonSha256, 16 * 1024 * 1024);
  exact(layout.nodeExecutable, layout.nodeSha256, 256 * 1024 * 1024);
  const bootstrap = JSON.parse(exact(layout.trustFile, layout.trustSha256, 8192));
  assert(bootstrap.schema === 'BKL046_IGAPS_BOOTSTRAP_ROLE_TRUST_V1' &&
    bootstrap.subjectSha256 === subjectSha256 && bootstrap.supervisorPublic === publicKey,
    'IGAPS_CANDIDATE_BOOTSTRAP_SCOPE');

  const pins = subject.memberSha256;
  const readRegistry = ack => {
    const probe = path.join(bundle, 'read_registry.py');
    exact(probe, pins['read_registry.py']);
    return JSON.parse(execFileSync(parent.python, ['-I', '-B', '-S', probe], {
      windowsHide: true, input: JSON.stringify(ack), timeout: 15000, maxBuffer: 8192,
      stdio: ['pipe', 'pipe', 'pipe']
    }));
  };
  const slot = {exports: {}};
  compileFunction(r4Sources['original-parent-adapter.cjs'].toString('utf8'),
    ['require','module'])(require, slot);
  const {launchContext} = load('launch_context.cjs');
  const {runScience} = load('run_science.cjs');
  const paths = {python: parent.python, coordinator: path.join(r4, 'coordinator.py'), state};
  const runtime = {python: parent.python, pythonSha256: parent.pythonSha256, kit: layout.kit,
    deps: path.join(path.dirname(parent.python), 'Lib', 'site-packages'),
    entry: path.join(bundle, 'postexit_cli.py'), entrySha256: pins['postexit_cli.py'],
    compare: path.join(bundle, 'confronta.py'), post: path.join(bundle, 'postexit.py')};
  return () => runScience({bundle, layout, source, authorization, claimsRoot, archiveRoots, runtime,
    parent: {...parent, entry: path.join(bundle, 'parent_entry.py'), entrySha256: pins['parent_entry.py'], subjectSha256},
    nonce: trust.channelNonce, title: profile.title, selector: profile.selector, readRegistry, onRetained,
    startOriginal: slot.exports.startOriginal,
    freezeScript: path.join(bundle, 'freeze_outputs.py'), freezeSha256: pins['freeze_outputs.py'],
    buildLaunchContext: (grant, owned, prepared) => launchContext({bundle, layout, paths}, grant, owned, prepared)});
}

module.exports = {openCandidate, prepareCandidate};
