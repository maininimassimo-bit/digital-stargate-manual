'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const cp = require('node:child_process');
const pin = 'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6';
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const subjectRoot = 'O:\\BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208';
const reviewerRoot = 'O:\\BKL046-API-probe-R4-Revisioni-Comune-R18-R2-20261208';
const reader = (root, leaf) => fs.readFileSync(path.join(root, leaf));
const preflight = reader(__dirname, 'preflight.cjs');
assert.equal(hash(preflight), 'bccfa60154440728b6c77bbab247a0696672499288e2c28c39966432eff410ba');
const report = JSON.parse(cp.execFileSync(process.execPath, ['-e', preflight.toString('utf8')]));
const arbRaw = reader(__dirname, 'arb-body-to-sign.json');
assert.equal(hash(arbRaw), report.arbDraftSha256);
assert.deepEqual(JSON.parse(arbRaw), report.arbDraft);

const raw = fs.readFileSync('O:\\BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208\\common_review.cjs');
assert.equal(hash(raw), pin);
const env = {module: {exports: {}}, Buffer, require(id) {
    assert.equal(id, 'node:crypto');
    return crypto;
}};
vm.runInNewContext(raw.toString('utf8'), env);
const arb = crypto.generateKeyPairSync('ed25519');
const rq = crypto.generateKeyPairSync('ed25519');
const asPublic = pair => pair.publicKey.export({format:'der',type:'spki'}).toString('base64');
const policy = Buffer.from(JSON.stringify({
    arbPublic: asPublic(arb), protocol: 'DSG_R4_COMMON_REVIEW_TRUST_V1',
    rqPublic: asPublic(rq), scope: report.arbDraft.scope
}));
const sign = (body, key) => {
    const sig = JSON.stringify(crypto.sign(null, body, key).toString('base64'));
    return Buffer.from('{"body":' + body.toString('utf8') + ',"signature":' + sig + '}');
};
const signedArb = sign(arbRaw, arb.privateKey);
const technicalRqRaw = reader(reviewerRoot,'RQ-tecnica-r2.json');
const rqBody = digest => Buffer.from(JSON.stringify({
    decision: report.arbDraft.decision,
    manifestSha256: report.arbDraft.manifestSha256,
    protocol: report.arbDraft.protocol,
    role:'RQ',
    scope:report.arbDraft.scope,
    signedArbSha256:digest,
    subjectSha256:report.subjectSha256,
    technicalReviewSha256:hash(technicalRqRaw)
}));
const assemble = env.module.exports.createCommonReviewAssembler(policy,hash(policy));
const input = {
    subjectRaw: reader(subjectRoot,'soggetto.json'),
    manifestRaw: reader(subjectRoot,'MANIFEST-R4.proposto.json'),
    currentDraftRaw: reader(subjectRoot,'CURRENT.proposto.json'),
    binaries: Object.fromEntries(['coordinator.py','original-parent-adapter.cjs','handoff.cjs']
        .map(name => [name,reader(subjectRoot,name)])),
    technicalArbRaw: reader(reviewerRoot,'ARB-tecnica-r2.json'), technicalRqRaw,
    signedArbRaw:signedArb, signedRqRaw:sign(rqBody(hash(signedArb)),rq.privateKey)
};
assert.equal(Object.keys(assemble(input).files).length,7);
assert.throws(() => assemble({...input, signedArbRaw:arbRaw}), /F06_AUTHORITY_FIELDS/);
assert.throws(() => assemble({...input, signedRqRaw:sign(rqBody('0'.repeat(64)),rq.privateKey)}),
    /R4_COMMON_REVIEW_SIGNED_RQ_ARB_LINK/);
assert.throws(() => assemble({...input, signedArbRaw:sign(arbRaw,rq.privateKey)}), /F06_AUTHORITY_SIGNATURE/);
process.stdout.write(JSON.stringify({
    schema: 'BKL046_R18_R2_UNSIGNED_ARB_HANDOFF_FIXTURE_V1',
    arbDraftSha256: hash(arbRaw),
    exactArbDraftAcceptedAfterTestSignature: true,
    unsignedArbDraftRejected: true,
    rqOverOtherSignedArbRejected: true,
    foreignArbSignatureRejected: true,
    candidateFilesComposedInMemory: 7,
    signingKeysEphemeral: true,
    productionAuthorityEstablished: false,
    admissionRequested: false
})+'\n');