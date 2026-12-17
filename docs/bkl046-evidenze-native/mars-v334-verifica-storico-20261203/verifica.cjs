'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = 'O:/BKL046-MARS-v11-riconciliazione-4cbfc473';
const dir = path.join(root, 'attivazione-3b6fc471007c9368cf4dcdd1d937222c');
const evidence = 'O:/BKL046-MARS-v11-seq1-4cbfc473-riscontro';
const holder = 'C:/Program Files/DSG-MARS-Recovery-4cbfc473';
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const read = (folder, leaf) => fs.readFileSync(path.join(folder, leaf));
const pins = {
  verifier: 'bbfc4a2e3c64e07c2d897830a207a08bba45e5763789dbd159d36531fdda8b38',
  trust: '6f0d8e70001d89db66770e1c325b56db36581a9a2e37de39dcc897380e7d36e7',
  subject: '91665a21979ff73ca417c3358ebb1d7138233a82d9901038207911ead1ceeef2',
  issuance: '81e0c1d86aec54d91cafae6045ec69793b79a25a8d36c12ce0f78352e4f417e3',
};
const verifier = read(dir, 'verifica-autorizzazione.cjs');
assert.equal(digest(verifier), pins.verifier);
const moduleBox = {exports: {}};
vm.runInThisContext('(function(module,require){' + verifier.toString('utf8') + '\n})')(moduleBox, require);
const args = {
  trustRaw: read(dir, 'trust.json'), trustSha256: pins.trust,
  subjectRaw: read(dir, 'subject.json'), scriptRaw: read(dir, 'riconcilia.py'),
  inspectionRaw: read(dir, 'ispezione-registro.json'), arbRaw: read(dir, 'arb.json'),
  rqRaw: read(dir, 'rq.json'), issuanceRaw: read(dir, 'issuance.json'),
};
assert.equal(digest(args.subjectRaw), pins.subject);
assert.equal(digest(args.issuanceRaw), pins.issuance);
const {notBeforeMs, expiresAtMs} = JSON.parse(args.issuanceRaw).body;
const historical = moduleBox.exports.verify({...args, nowMs: notBeforeMs});
assert.equal(historical.subjectSha256, pins.subject);
assert.equal(historical.authorizationSha256, pins.issuance);
assert(Date.now() >= expiresAtMs);
assert.throws(() => moduleBox.exports.verify(args), /RECOVERY_TIME/);
const inspection = JSON.parse(args.inspectionRaw);
const nativeExit = read(evidence, 'uscita-amministrativa.json');
const prior = read(evidence, 'riscontro-v333.json');
assert.equal(digest(nativeExit), inspection.nativeExitEvidenceSha256);
assert.equal(digest(prior), inspection.priorEvidenceSha256);
const facts = JSON.parse(nativeExit);
const history = JSON.parse(prior);
assert(facts.reservation === historical.reservation && history.reservation === facts.reservation &&
  facts.administrativeClosure && facts.observedViaHeldHandle && facts.exitCode === 0 &&
  history.admitted && history.nativeStarted && history.markerProduced === false &&
  facts.ordinaryRelease === false && history.ordinaryRelease === false);

const run = path.join('O:/BKL046-MARS-UI-qualification/runs', historical.reservation);
const files = ['qualifica.js', 'start-intent.json', 'stdout.txt', 'stderr.txt'];
assert.deepEqual(fs.readdirSync(run, {withFileTypes: true}).filter(x => x.isFile()).map(x => x.name).sort(), files.sort());
for (const filename of files) assert.equal(digest(read(run, filename)), history.recordHashes[filename]);
const result = 'O:/BKL046-MARS-UI-qualification/results/mars-ui-8hvnud';
assert.deepEqual(fs.readdirSync(result), ['review-preflight.json']);
assert.equal(digest(read(result, 'review-preflight.json')),
  '42d80cd7f8ad0aa4e97cd491148f3003debe7a4bb8db45d24ba5555ca89a686a');
let protectedInstallPresent = true;
try { assert(fs.lstatSync(holder).isDirectory()); }
catch (error) {
  if (error.code !== 'ENOENT') throw error;
  protectedInstallPresent = false;
}
assert.equal(protectedInstallPresent, false);

console.log(JSON.stringify({
  schema: 'BKL046_MARS_V334_RECOVERY_HISTORICAL_AUTHORIZATION_READBACK_V1',
  subjectSha256: historical.subjectSha256, issuerAuthorizationSha256: historical.authorizationSha256,
  signedArbAndRqVerifiedAtIssue: true, issuerSignatureVerifiedAtIssue: true,
  expiresUtc: new Date(expiresAtMs).toISOString(), authorizationRejectedNow: 'RECOVERY_TIME',
  administrativeExitVerified: true, administrativeNativeExitCode: facts.exitCode,
  originalNativeRunEvidenceVerified: true, markerProduced: history.markerProduced, ordinaryRelease: false,
  recoveryProtectedInstallPresent: protectedInstallPresent,
  canonicalReconciliationApplied: false, newNativeAdmissionRequested: false
}, null, 2));
