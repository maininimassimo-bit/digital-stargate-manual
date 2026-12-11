'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {once} = require('node:events');
const {compileFunction} = require('node:vm');
const {openCandidate, prepareCandidate} = require('./candidate_entry.cjs');
const [subject, python, fixture, lab, kit] = process.argv.slice(2);
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const pinned = openCandidate(__dirname, subject);
const {bridge} = pinned.load('admission_bridge.cjs');
const {attachParent} = pinned.load('attach_parent.cjs');
const {launchContext} = pinned.load('launch_context.cjs');
const {stageTicket} = pinned.load('launcher.cjs');
assert.throws(() => prepareCandidate({bundle: __dirname, subjectSha256: '0'.repeat(64)}), /IGAPS_CANDIDATE_HASH/);
const operation = pinned.subject.operation;
const coordinator = 'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1\\coordinator.py';
const adapter = pinned.r4Sources['original-parent-adapter.cjs'].toString();
const oldEntry = "const ENTRY='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py';";
assert(adapter.includes(oldEntry));
const slot = {exports: {}};
compileFunction(adapter.replace(oldEntry, 'const ENTRY=' + JSON.stringify(path.join(fixture, 'guard_replica.py')) + ';'),
  ['require', 'module'])(require, slot);
process.env.DSG_IGAPS_TEST_COORD = coordinator;

async function trial(mode) {
  const home = path.join(lab, mode);
  fs.mkdirSync(home);
  const state = path.join(home, 'state-replica');
  process.env.DSG_IGAPS_TEST_STATE = state;
  const nonce = crypto.randomBytes(16).toString('hex');
  const key = crypto.generateKeyPairSync('ed25519');
  const trust = Buffer.from(JSON.stringify({schema: 'BKL046_IGAPS_PARENT_CHANNEL_TRUST_V1',
    subjectSha256: subject, channelNonce: nonce,
    operatorPublic: key.publicKey.export({type: 'spki', format: 'der'}).toString('base64')}));
  const trustPath = path.join(home, 'parent-trust.json');
  fs.writeFileSync(trustPath, trust, {flag: 'wx'});
  const nodeExecutable = fs.realpathSync.native(process.execPath);
  const nodeSha256 = sha(fs.readFileSync(nodeExecutable));
  const layout = {root: path.join(home, 'numerical'), dispatchRoot: path.join(home, 'dispatch'),
    kit, nodeExecutable, nodeSha256, moduleDir: __dirname, trustFile: trustPath, trustSha256: sha(trust)};
  for (const folder of [layout.root, layout.dispatchRoot]) fs.mkdirSync(folder);
  let owned, stderr = '', ended, reads = 0;
  const requestId = '10000000-1000-4000-9000-000000000001';
  const run = path.join(layout.dispatchRoot, requestId);
  const manifest = pinned.subject.commonR4ManifestSha256;
  const inputManifestSha256 = pinned.subject.inputManifestSha256;
  const readRegistry = async ack => {
    if (++reads === 3 && mode === 'altered')
      fs.appendFileSync(path.join(run, 'native.js'), '// altered fixture');
    const bytes = fs.readFileSync(path.join(state, 'active.json'));
    const active = JSON.parse(bytes);
    return {operation, commonR4ManifestSha256: manifest, reservation: active.reservation,
      activeSha256: sha(bytes), originalSha256: sha(fs.readFileSync(path.join(state, active.reservation + '-original.json'))),
      originalParent: {pid: ack.pid, creationFiletime: ack.creationFiletime},
      operatorPid: ack.callerPid, guardianPid: active.coordinatorPid};
  };
  const admission = bridge({python, startOriginal: slot.exports.startOriginal, readRegistry,
    onOwned(value) { owned = value; },
    start() {
      const child = spawn(python, ['-I', '-S', '-B', path.join(__dirname, 'prova-padre.py'),
        layout.dispatchRoot, layout.root, nodeExecutable, trustPath, state, nodeSha256, sha(trust)],
        {windowsHide: true, stdio: ['pipe', 'pipe', 'pipe', 'pipe']});
      child.stderr.on('data', item => { stderr = (stderr + item).slice(-10000); });
      ended = once(child, 'close');
      return child;
    }});
  const grant = await admission({requestId, operation, subjectSha256: subject,
    deploymentSha256: 'd'.repeat(64), enrollmentSha256: 'e'.repeat(64),
    r4ManifestSha256: manifest, inputManifestSha256});
  const hooks = attachParent({source: pinned.source, layout, readRegistry, signer: key.privateKey, nonce,

    buildLaunchContext: (g, o, prepared) => launchContext({layout, bundle: __dirname,
      paths: {python, coordinator, state}}, g, o, prepared),
    async verifyNativePostExit({window, observeTerminal, verifyLease}) {
      await verifyLease();
      const bindingPin = 'b'.repeat(64), inventorySha256 = 'c'.repeat(64);
      const seal = Buffer.from(JSON.stringify({schema:'BKL046_IGAPS_NUMERICAL_SEAL_V1',
        bindingSha256: bindingPin, manifestSha256: inventorySha256, images: 2660}));
      const output = path.join(layout.root, requestId);
      fs.mkdirSync(output);
      fs.writeFileSync(path.join(output, 'numerical-seal.json'), seal, {flag: 'wx'});
      return observeTerminal({requestId, reservation: grant.reservation, subjectSha256: subject,
        admissionBindingSha256: grant.bindingSha256, process: window, sealSha256: sha(seal),
        storageBindingSha256: bindingPin, inventorySha256});
    }});
  if (mode === 'altered') {
    await assert.rejects(hooks.observeNative(grant, owned), /IGAPS_OPERATOR_ORIGINAL_CLOSED/);
    assert.deepEqual(await ended, [1, null]);
    assert.match(stderr, /IGAPS_STARTUP_SOURCE_CHANGED/);
    assert(!fs.existsSync(path.join(run, 'startup-launch-claim.json')));
    assert(fs.existsSync(path.join(state, 'active.json')));
    assert(!fs.existsSync(path.join(state, grant.reservation + '-released.json')));
    return {editedScriptRefused: true, replicaLeaseRetained: true};
  }

  const context = await hooks.observeNative(grant, owned);
  assert.equal(hooks.ticketRoot(grant), run);
  assert(fs.existsSync(path.join(run, 'startup-launch-claim.json')));
  assert(!fs.existsSync(path.join(run, 'ticket.json')));
  const payload = Buffer.from(JSON.stringify({fixture: true, binding: context.config.binding}));
  const staged = stageTicket(run, payload, sha(payload));
  assert(fs.existsSync(path.join(run, 'ticket.ready')));
  const ticket = {requestId, reservation: grant.reservation, ticketSha256: staged.sha256};
  if (mode === 'ambiguous') {
    const giveUp = performance.now() + 5000;
    while (!fs.existsSync(path.join(run, 'witness-ready'))) {
      assert(performance.now() < giveUp, 'TEST_WITNESS_NOT_READY');
      await require('node:timers/promises').setTimeout(40);
    }
    await assert.rejects(hooks.verifyPostExit({ticket, grant, owned}), /IGAPS_OPERATOR_ORIGINAL_CLOSED/);
    assert.deepEqual(await ended, [1, null]);
    assert.match(stderr, /no unique original top-level window, candidates=2/);
    assert(!fs.existsSync(path.join(run, 'frame.bmp')));
    assert(fs.existsSync(path.join(state, 'active.json')));
    assert(!fs.existsSync(path.join(state, grant.reservation + '-released.json')));
    return {ambiguousWindowRefused: true, replicaLeaseRetained: true};
  }
  const terminal = await hooks.verifyPostExit({ticket, grant, owned});
  assert(terminal.exit.sameHandle && terminal.exit.normalClose && terminal.exit.code === 0 && terminal.exit.pid === context.config.binding.nativePeer.pid);
  assert.equal(sha(fs.readFileSync(path.join(run, 'frame.bmp'))), terminal.exit.captureSha256);
  await hooks.finishOriginal(owned, {requestId, reservation: grant.reservation,
    readbackVerified: true, archiveSha256: 'a'.repeat(64), receiptSha256: 'f'.repeat(64)}, grant);
  assert.deepEqual(await ended, [0, null]);
  assert.equal((await owned.release()).status, 'LEASE_RELEASED');
  assert(!fs.existsSync(path.join(state, 'active.json')));
  return {launchClaimBeforeTicket: true, sameWitnessHandle: true, originalExit: 0,
    replicaLeaseReleased: true, fixtureTicketAndArchive: true};
}

(async () => {
  const positive = await trial('positive');
  const altered = await trial('altered');
  const ambiguous = await trial('ambiguous');
  const report = JSON.stringify({subject, positive, altered, ambiguous, nativePixInsightStarted: false,
    canonicalRegistryChanged: false}, null, 2);
  process.stdout.write(report + '\n', () => process.exit(0));
})().catch(error => { console.error(error); process.exit(1); });
