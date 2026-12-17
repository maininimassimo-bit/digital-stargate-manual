'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { preflight, readVerifier } = require('./preflight.cjs');

const [base, output] = process.argv.slice(2);
const work = name => path.join(base, name);
const subjectRaw = fs.readFileSync(work('BKL046-MARS-v12-ingresso-produzione-20261204/subject.json'));
const manifestRaw = fs.readFileSync(work('BKL046-MARS-v12-ingresso-produzione-20261204/manifest.json'));
const oldTrust = fs.readFileSync(work('BKL046-MARS-v334-emittente-candidato-20261203/trust-candidato.pub.json'));
const verifier = readVerifier(work('BKL046-MARS-v12-autorizzazione-transizione-20261204/verifica.cjs'));
const { bytes, hash } = verifier;
const oldTrustPin = '5a2fda295c373c1fb66cc8f09327def53f73a4ad1b6996be2ee5f9ca5c4632bb';
assert.equal(hash(oldTrust), oldTrustPin);
const subject = JSON.parse(subjectRaw);

const [arb, rq, issuer] = Array.from({ length: 3 }, () => crypto.generateKeyPairSync('ed25519'));
const publicDer = pair => pair.publicKey.export({ format: 'der', type: 'spki' }).toString('base64');
const trustRaw = bytes({ schema: 'BKL046_MARS_V12_TRANSITION_TRUST_V1', arb: publicDer(arb),
    rq: publicDer(rq), issuer: publicDer(issuer) });
const externalTrustPin = hash(trustRaw);
const sign = (body, pair) => bytes({ body, signature: crypto.sign(null, bytes(body), pair.privateKey).toString('base64') });
const subjectSha256 = hash(subjectRaw);
const baseReview = { schema: 'BKL046_MARS_V12_TRANSITION_REVIEW_V1', decision: 'APPROVED', subjectSha256 };
const arbRaw = sign({ ...baseReview, role: 'ARB' }, arb);
const rqBody = { ...baseReview, role: 'RQ', arbSha256: hash(arbRaw) };
const rqRaw = sign(rqBody, rq);
const nowMs = 1796400000000;
const grant = {
    schema: 'BKL046_MARS_V12_TRANSITION_GRANT_V1', mode: 'APPLY', host: subject.host,
    reservation: subject.reservation, bootId: subject.bootId, subjectSha256, trustSha256: externalTrustPin,
    arbSha256: hash(arbRaw), rqSha256: hash(rqRaw), issued: nowMs - 1000, expires: nowMs + 60000,
    startsService: false, touchesR4: false, startsPixInsight: false,
};
const grantRaw = sign(grant, issuer);
const common = { verifier, subjectRaw, manifestRaw, trustRaw, arbRaw, rqRaw, grantRaw, externalTrustPin, nowMs };
const positive = preflight(common);
assert(positive.signaturesVerified);
assert.equal(positive.candidateAnchorSha256, hash(bytes({
    schema: 'BKL046_MARS_V12_DEPLOYMENT_ANCHOR_V1',
    manifestSha256: hash(manifestRaw), subjectSha256, trustSha256: externalTrustPin,
})));
assert.equal(positive.authorizesDeployment, false);
assert.equal(positive.trustChannelAuthenticatedHere, false);
assert.equal(positive.productionAnchorInstalled, false);
const cases = [
    ['previous-owner-attested-v334-trust', { trustRaw: oldTrust, externalTrustPin: oldTrustPin }, /MARS_TRANSITION_TRUST_SCOPE/],
    ['candidate-trust-under-stale-pin', { externalTrustPin: oldTrustPin }, /MARS_TRANSITION_TRUST_PIN/],
    ['altered-manifest', { manifestRaw: bytes({}) }, /MARS_PREFLIGHT_MANIFEST_PIN/],
    ['other-reservation', { subjectRaw: bytes({ ...subject, reservation: '4cbfc473-7bd6-4314-a58c-92728127a9e8' }) }, /MARS_PREFLIGHT_SUBJECT_PIN/],
    ['rq-not-bound-to-arb', { rqRaw: sign({ ...rqBody, arbSha256: '0'.repeat(64) }, rq) }, /MARS_TRANSITION_SIGNATURE_SCOPE/],
    ['grant-expired', { nowMs: grant.expires }, /MARS_TRANSITION_GRANT_TIME/],
    ['grant-starts-service', { grantRaw: sign({ ...grant, startsService: true }, issuer) }, /MARS_TRANSITION_SIGNATURE_SCOPE/],
    ['grant-wrong-key', { grantRaw: sign(grant, rq) }, /MARS_TRANSITION_SIGNATURE_INVALID/],
];
for (const [, overrides, expected] of cases) assert.throws(() => preflight({ ...common, ...overrides }), expected);

const result = {
    schema: 'BKL046_MARS_V12_TRANSITION_STAGING_PREFLIGHT_TEST_V1',
    exactManifestSha256: hash(manifestRaw), exactSubjectSha256: subjectSha256,
    historicalOwnerAttestation: {
        olderReservation: '4cbfc473-7bd6-4314-a58c-92728127a9e8',
        trustSha256: oldTrustPin, trustSchema: JSON.parse(oldTrust).schema,
        currentTransitionTrustRejected: true,
    },
    stageRejected: cases.map(([name, , expected]) => ({ name, error: expected.source })),
    fixturePacketVerified: true, fixtureKeysGeneratedInMemoryOnly: true, authorizesDeployment: false,
    productionKeysUsed: false, productionAnchorInstalled: false, r4Changed: false, pixInsightStarted: false,
};
fs.writeFileSync(output, JSON.stringify(result, null, 2) + '\n', { flag: 'wx' });
