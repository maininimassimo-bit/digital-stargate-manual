'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {createHash, generateKeyPairSync, randomBytes, sign} = require('node:crypto');
const {build} = require('../BKL046-MARS-DECam-Identita-Revisori-R5-20261210/politica.cjs');
const {keyBody, packageSignature, prepare} = require('./firma.cjs');
const [root] = process.argv.slice(2);
const digest = value => createHash('sha256').update(value).digest('hex');
const bytes = value => Buffer.from(JSON.stringify(value));
const read = leaf => fs.readFileSync(path.join(root, leaf));
const indexRaw = read('commissioning-index.json');
const trustRaw = read('BKL046-MARS-DECam-Identita-V4-20261210/trust-candidato.json');
const compositionRaw = read('BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/manifest-candidato.json');
const releaseRaw = read('BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/manifest-rilascio.json');
const {installedPins} = require(path.join(root, 'BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/avvia.cjs'));
const {prepareCandidate} = require(path.join(root, 'BKL046-MARS-DECam-Emissione-Ricevute-R5-20261210/ricevute.cjs'));
const candidate = prepareCandidate({pins: installedPins(), trustRaw, compositionRaw, releaseRaw});
const keys = Object.fromEntries(['arb', 'rq'].map(role => [role, generateKeyPairSync('ed25519')]));
const now = Date.now();
const challenge = {schema: 'BKL046_DECAM_REVIEWER_CHALLENGES_V1', indexSha256: digest(indexRaw), expiresAtMs: now + 60000,
    reviewers: Object.fromEntries(Object.keys(keys).map(role => [role, {identity: '/root/' + role + '_fixture',
        nonce: randomBytes(32).toString('hex')}]))};
const responses = Object.fromEntries(Object.entries(keys).map(([role, pair]) => {
    const spki = pair.publicKey.export({format: 'der', type: 'spki'}).toString('base64');
    const body = keyBody(challenge, role, spki);
    return [role, packageSignature(body, sign(null, body, pair.privateKey), spki)];
}));
const policyRaw = build({indexRaw, challenge, responses, now});
const requestRaw = bytes({schema: 'BKL046_DECAM_RECEIPT_REQUEST_R5_V1', role: 'arb', operation: 'review',
    trustRaw: trustRaw.toString('base64'), compositionRaw: compositionRaw.toString('base64'),
    releaseRaw: releaseRaw.toString('base64'), inputs: {}});
const reportRaw = Buffer.from('Independent signer interface test on the measured installation.');
const packet = prepare({requestRaw, policyRaw, indexRaw, reportRaw, subjectBuffers: candidate.subjects,
    notBeforeMs: now - 1000, expiresAtMs: now + 60000, now});
assert.throws(() => packet.finish(sign(null, packet.body, keys.rq.privateKey)), /DECAM_REVIEW_SIGNING_SIGNATURE/);
process.stdout.write(packet.finish(sign(null, packet.body, keys.arb.privateKey)));
