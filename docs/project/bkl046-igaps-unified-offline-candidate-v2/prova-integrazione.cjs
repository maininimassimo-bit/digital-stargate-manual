'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const {openCandidate, prepareCandidate} = require('./candidate_entry.cjs');

const [bundle, expected, kit, lab] = process.argv.slice(2);
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const candidate = openCandidate(bundle, expected);
assert.throws(() => openCandidate(bundle, '0'.repeat(64)), /IGAPS_CANDIDATE_HASH/);
assert.throws(() => prepareCandidate({bundle, subjectSha256: expected}), /IGAPS_CANDIDATE_QT_PROFILE_REQUIRED/);
assert.equal(typeof candidate.load('run_science.cjs').runScience, 'function');
assert.equal(typeof candidate.load('parent_operator.cjs').connect, 'function');
assert.equal(typeof candidate.load('postexit_handoff.cjs').verifyHandoff, 'function');
const {launchContext} = candidate.load('launch_context.cjs');
const {render} = candidate.load('source_factory.cjs');
const {verify} = candidate.load('ticket.cjs');

const requestId = '10000000-1000-4000-9000-000000000001';
const reservation = '20000000-2000-4000-9000-000000000001';
const layout = {root: path.join(lab, 'numerical'), dispatchRoot: path.join(lab, 'dispatch'),
  kit, moduleDir: bundle, trustFile: path.join(lab, 'trust.json'),
  nodeExecutable: fs.realpathSync.native(process.execPath)};
layout.nodeSha256 = sha(fs.readFileSync(layout.nodeExecutable));
const fixture = crypto.generateKeyPairSync('ed25519');
const publicKey = fixture.publicKey.export({type: 'spki', format: 'der'}).toString('base64');
const trust = Buffer.from(JSON.stringify({schema: 'BKL046_IGAPS_BOOTSTRAP_ROLE_TRUST_V1',
  subjectSha256: expected, supervisorPublic: publicKey}));
fs.writeFileSync(layout.trustFile, trust, {flag: 'wx'});
layout.trustSha256 = sha(trust);
const runDir = path.join(layout.dispatchRoot, requestId);
fs.mkdirSync(runDir, {recursive: true});
fs.mkdirSync(layout.root);
const grant = {status: 'ADMITTED', operation: candidate.subject.operation, requestId, reservation,
  subjectSha256: expected, r4ManifestSha256: candidate.subject.commonR4ManifestSha256,
  inputManifestSha256: candidate.subject.inputManifestSha256, bindingSha256: 'b'.repeat(64),
  witness: {originalParent: {pid: 3129, creationFiletime: '134400000010000001'},
    operatorPid: 1234, guardianPid: 4521, activeSha256: 'c'.repeat(64), originalSha256: 'd'.repeat(64)}};
const owned = {child: {pid: 3129},
  identity: {pid: 3129, creationFiletime: grant.witness.originalParent.creationFiletime, callerPid: 1234}};
const nativePeer = {pid: 2643, creationFiletime: '134400000020000001'};
const input = {layout, bundle, paths: {python: 'C:\\fixture\\python.exe',
  coordinator: 'K:\\fixture\\coordinator.py', state: 'K:\\fixture\\state'}};
const launch = launchContext(input, grant, owned, {runDir, nativePeer});
assert.deepEqual(launch.config.binding.nativePeer, nativePeer);
assert.equal(launch.config.binding.pid, owned.child.pid);
assert.throws(() => launchContext(input, grant, owned, {runDir: lab, nativePeer}),
  /IGAPS_CONTEXT_LAYOUT/);
assert.throws(() => launchContext(input, grant, owned, {runDir,
  nativePeer: {...nativePeer, pid: owned.child.pid}}), /IGAPS_CONTEXT_NATIVE_IDENTITY/);

const generated = render({...candidate.source, binding: launch.config.binding, layout: {...layout, runDir}});
const bridgeFile = path.join(runDir, 'bridge-entry.cjs');
fs.writeFileSync(bridgeFile, generated.entryBytes, {flag: 'wx'});
assert.equal(spawnSync(process.execPath, ['--check', bridgeFile]).status, 0);
const descriptor = JSON.parse(generated.descriptorBytes);
assert.equal(descriptor.policy.expected.admissionBindingSha256, grant.bindingSha256);
assert.equal(descriptor.policy.expected.reservation, reservation);
const now = Date.now();
const body = {schema: 'BKL046_IGAPS_BOOTSTRAP_TICKET_V1', operation: grant.operation,
  ticketId: crypto.randomUUID(), issuedMs: now - 10, expiresMs: now + 1000, launchContext: launch};
const signature = crypto.sign(null, Buffer.from(JSON.stringify(body)), fixture.privateKey).toString('base64');
fs.writeFileSync(descriptor.policy.ticketFile, JSON.stringify({body, signature}), {flag: 'wx'});
const policy = {...descriptor.policy, now, parentPid: nativePeer.pid};
assert.deepEqual(verify(policy).context, launch);
assert.throws(() => verify({...policy, parentPid: owned.child.pid}), /IGAPS_BOOTSTRAP_PROCESS_BINDING/);
console.log(JSON.stringify({verifiedMembers: Object.keys(candidate.source.modules).length,
  canonicalFilesMatched: Object.keys(candidate.r4Sources).length, parsedGeneratedBridge: true,
  ticketBoundToExactRequestAndNativePid: true, pendingQtBlocksProduction: true,
  nativeAdmissionRequested: false, pixInsightStarted: false}, null, 2));
