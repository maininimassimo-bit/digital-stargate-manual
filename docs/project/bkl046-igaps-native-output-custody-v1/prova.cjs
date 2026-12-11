'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {makePostExit} = require('./native_postexit.cjs');
const {createPublisher} = require('./publish_archive.cjs');

const [source, output, python, post, compare, deps, kit, storeH] = process.argv.slice(2);
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const shaFile = file => sha(fs.readFileSync(file));
const readJson = name => JSON.parse(fs.readFileSync(name));
const saved = readJson(path.join(source, 'context-exact.json'));
const fixture = path.join(source, 'finestra', 'positive');
const exit = readJson(path.join(fixture, 'exit.json'));
const observation = readJson(path.join(fixture, 'observation.json'));
const entry = path.join(__dirname, 'postexit_cli.py');
const freezeScript = path.join(__dirname, 'freeze_outputs.py');
const runtime = {python, pythonSha256: shaFile(python), entry, entrySha256: shaFile(entry),
  post, compare, deps, kit};
const pair = crypto.generateKeyPairSync('ed25519');
const publicKey = pair.publicKey.export({type: 'spki', format: 'der'}).toString('base64');
const {requestId, reservation, operation, subjectSha256, inputManifestSha256, originalParent,
  activeSha256, originalSha256, startedUtc} = saved;
const witness = {originalParent, activeSha256, originalSha256};
const grant = {requestId, reservation, operation, subjectSha256, inputManifestSha256, witness,
  bindingSha256: saved.admissionBindingSha256};
const ticket = {requestId, reservation};
const owned = {identity: originalParent};
const result = {};

async function trial(name, changes = {}) {
  const layout = {root: path.join(output, 'numerical'), dispatchRoot: path.join(output, name)};
  const target = path.join(layout.dispatchRoot, requestId);
  fs.mkdirSync(target, {recursive: true});
  const call = makePostExit({layout, runtime, freezeScript, freezeSha256: shaFile(freezeScript),
    publicKey, signer: pair.privateKey, clock: () => Date.parse(exit.exitedUtc) + 1000});
  let observed = 0;
  const promise = call({grant: {...grant, ...changes.grant}, ticket, owned,
    window: saved.process, startedUtc, dispatch: {status: 'DISPATCH_QUEUED_AWAIT_NATIVE_TERMINAL'},
    async verifyLease() {
      if (changes.leaseLost && observed) throw Error('TEST_LEASE_LOST');
      return witness;
    },
    async observeTerminal(context) {
      observed++;
      for (const key of ['requestId', 'reservation', 'storageBindingSha256', 'inventorySha256', 'sealSha256'])
        assert.equal(context[key], saved[key]);
      for (const name of ['console.txt', 'frame.bmp'])
        fs.copyFileSync(path.join(fixture, name), path.join(target, name), fs.constants.COPYFILE_EXCL);
      if (changes.badFrame) fs.appendFileSync(path.join(target, 'frame.bmp'), 'fixture alteration');
      return {exit, observation};
    }
  });
  if (changes.error) {
    await assert.rejects(promise, changes.error);
    assert.equal(observed, changes.observed);
    assert(!fs.existsSync(path.join(target, 'postexit-proof.json')));
    result[name] = {rejected: true, observed};
  } else {
    const terminal = await promise;
    assert.equal(terminal.numeric.images, 2660);
    assert.equal(terminal.numeric.comparisons, 3990);
    assert.equal(terminal.numeric.archiveSha256, shaFile(terminal.archivePath));
    assert.equal(terminal.numeric.scientificClosure, false);
    assert.equal(observed, 1);
    const storeK = path.join(output, 'store-K');
    fs.mkdirSync(storeK);
    const roots = [['H_PHYSICAL', storeH], ['K_HOSTED_VM', storeK]].map(([role, folder]) =>
      ({role, path: folder, resolved: fs.realpathSync.native(folder)}));
    const receipt = createPublisher(roots)({terminal, grant,
      ticket: {...ticket, ticketSha256: 'a'.repeat(64)}});
    assert.equal(receipt.copiesVerified, 2);
    assert.equal(receipt.archiveSha256, terminal.numeric.archiveSha256);
    result[name] = {images: terminal.numeric.images, comparisons: terminal.numeric.comparisons,
      archiveSha256: terminal.numeric.archiveSha256, verifierReceiptReadBack: true, copiesVerified: receipt.copiesVerified};
  }
}

(async () => {
  await trial('valid');
  await trial('wrongBinding', {grant: {bindingSha256: '0'.repeat(64)},
    error: /IGAPS_FREEZE_BINDING/, observed: 0});
  await trial('badFrame', {badFrame: true, error: /IGAPS_EXIT_TERMINAL_OBSERVATION/, observed: 1});
  await trial('lostLease', {leaseLost: true, error: /TEST_LEASE_LOST/, observed: 1});
  console.log(JSON.stringify({cases: result, arithmeticSource: 'prior synthetic fixture',
    observationSource: 'prior Win32 test witness', canonicalGateAccessed: false, pixInsightStarted: false}, null, 2));
})().catch(error => { console.error(error); process.exitCode = 1; });
