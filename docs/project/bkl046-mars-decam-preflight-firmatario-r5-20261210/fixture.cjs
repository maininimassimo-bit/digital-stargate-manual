'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash, generateKeyPairSync, sign} = require('node:crypto');
const [root, trustPath, indexSha256] = process.argv.slice(2);
const digest = value => createHash('sha256').update(value).digest('hex');
const bytes = value => Buffer.from(JSON.stringify(value));
const read = leaf => fs.readFileSync(path.join(root, leaf));
const trustRaw = fs.readFileSync(trustPath);
const compositionRaw = read('BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/manifest-candidato.json');
const releaseRaw = read('BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/manifest-rilascio.json');
const {installedPins} = require(path.join(root, 'BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/avvia.cjs'));
const {prepareCandidate} = require(path.join(root, 'BKL046-MARS-DECam-Emissione-Ricevute-R5-20261210/ricevute.cjs'));
const prepared = prepareCandidate({pins: installedPins(), trustRaw, compositionRaw, releaseRaw});
const keys = Object.fromEntries(['arb', 'rq'].map(role => [role, generateKeyPairSync('ed25519')]));
const reviewers = Object.fromEntries(Object.entries(keys).map(([role, pair]) => [role, {
    identity: '/root/' + role + '_fixture',
    spki: pair.publicKey.export({format: 'der', type: 'spki'}).toString('base64'),
}]));
const request = bytes({schema: 'BKL046_DECAM_RECEIPT_REQUEST_R5_V1', role: 'arb', operation: 'review',
    trustRaw: trustRaw.toString('base64'), compositionRaw: compositionRaw.toString('base64'),
    releaseRaw: releaseRaw.toString('base64'), inputs: {}});
const policy = bytes({schema: 'BKL046_DECAM_REVIEW_KEY_POLICY_V1', fascicoloSha256: indexSha256, reviewers});
const report = Buffer.from('Independent verdict fixture for the measured package.');
const now = Date.now();
const subjects = Object.fromEntries(Object.entries(prepared.subjects).map(([name, value]) => [name, digest(value)]));
const body = bytes({schema: 'BKL046_DECAM_INDEPENDENT_REVIEW_V1', role: 'arb', reviewer: reviewers.arb.identity,
    decision: 'APPROVED', fascicoloSha256: indexSha256, requestSha256: digest(request), subjects, priorArbSha256: null,
    reportSha256: digest(report), notBeforeMs: now - 1000, expiresAtMs: now + 60000});
const verdict = bytes({body: body.toString('base64'), signature: sign(null, body, keys.arb.privateKey).toString('base64')});
const approval = bytes({schema: 'BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1', role: 'arb', operation: 'review',
    requestSha256: digest(request), subjects, evidenceSha256: digest(verdict), notBeforeMs: now - 1000, expiresAtMs: now + 60000});
const fields = Object.fromEntries(Object.entries({request, policy, verdict, report, approval})
    .map(([name, value]) => [name, value.toString('base64')]));
console.log(JSON.stringify({...fields, requestSha256: digest(request), policySha256: digest(policy), indexSha256}));
