'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {createHash, generateKeyPairSync, sign} = require('node:crypto');
const [root] = process.argv.slice(2);
const digest = value => createHash('sha256').update(value).digest('hex');
const read = leaf => fs.readFileSync(path.join(root, leaf));
const {validateIssuance} = require(path.join(root, 'admin/preflight.cjs'));
const {installedPins} = require(path.join(root, 'BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/avvia.cjs'));
const {prepareReplica, issueReviews} = require(path.join(root, 'BKL046-MARS-DECam-Emissione-Ricevute-R5-20261210/ricevute.cjs'));
const {encode} = require(path.join(root, 'BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/verifica.cjs'));
const keys = Object.fromEntries(['arb', 'rq', 'deployment', 'operator', 'observer'].map(role => [role, generateKeyPairSync('ed25519')]));
const trustRaw = encode({schema: 'DECAM_ORION_ROLE_TRUST_V2', ...Object.fromEntries(Object.entries(keys)
    .map(([role, pair]) => [role, pair.publicKey.export({format: 'der', type: 'spki'}).toString('base64')]))});
const prepared = prepareReplica({pins: installedPins(), trustRaw, trustedPin: digest(trustRaw),
    compositionRaw: read('BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/manifest-candidato.json'),
    releaseRaw: read('BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/manifest-rilascio.json')});
const receipts = issueReviews(prepared, {role: 'arb', authority: {
    guard: () => true, consume: () => true, sign: raw => sign(null, raw, keys.arb.privateKey),
}});
const arb = Object.fromEntries(Object.entries(receipts).map(([role, raw]) => [role, raw.toString('base64')]));
const subjects = Object.fromEntries(Object.entries(prepared.subjects).map(([kind, raw]) => [kind, digest(raw)]));
const request = {role: 'rq', inputs: {arb}};
let guards = 0;
const guard = {guard: envelope => {
    guards++;
    return Object.entries(subjects).every(([kind, pin]) => envelope.subjects[kind] === pin);
}};
validateIssuance(request, prepared, guard, issueReviews);
assert.equal(guards, 1);
for (const kind of Object.keys(arb)) {
    const invalid = JSON.parse(receipts[kind]);
    invalid.signature = Buffer.alloc(64).toString('base64');
    const changed = {...arb, [kind]: encode(invalid).toString('base64')};
    assert.throws(() => validateIssuance({role: 'rq', inputs: {arb: changed}}, prepared, guard, issueReviews),
        /DECAM_ISSUANCE_RECEIPT/);
}
assert.equal(guards, 1);
console.log(JSON.stringify({validArbReceipts: 3, corruptArbReceiptsRefused: 3, rqSignOrConsumeCalled: false}));
