'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const {next} = require('./revisioni.cjs');
const {canonical} = require('../BKL046-051-R4-Catalogo-Ricongelato-20261209/componi.cjs');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const encode = value => Buffer.from(canonical(value));
const pair = () => crypto.generateKeyPairSync('ed25519');
const pub = key => key.publicKey.export({format: 'der', type: 'spki'}).toString('base64');
const sign = (body,key) => encode({body,
    signature: crypto.sign(null, encode(body), key.privateKey).toString('base64')});
const arb = pair(), rq = pair(), foreign = pair();
const trust = {protocol: 'DSG_R4_R11_F06_COMMON_TRUST_V1', arbPublic: pub(arb), rqPublic: pub(rq)};
const body = {protocol: 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1', role: 'ARB', decision: 'APPROVED',
    manifestSha256: '1'.repeat(64), subjectSha256: '2'.repeat(64)};
const handoff = {stage: 'READY_FOR_ARB_REVIEW', authorizesAction: false, f06SubjectSha256: '3'.repeat(64),
    signingBody: canonical(body)};
const trustRaw = encode(trust);
const params = {trustRaw, trustedTrustSha256: sha(trustRaw), arbRaw: null, rqRaw: null};
const call = (fields = {}, scope = handoff) => next(scope, {...params,...fields}, canonical);
assert.equal(call().stage, 'REQUEST_ARB');
const arbRaw = sign(body, arb);
const request = call({arbRaw});
assert.equal(request.stage, 'REQUEST_RQ');
const rqBody = {...body, role: 'RQ', arbSha256: sha(arbRaw)};
assert.equal(request.signingBody, canonical(rqBody));
const rqRaw = sign(rqBody, rq);
const finished = call({arbRaw, rqRaw});
assert.equal(finished.stage, 'SIGNED_REVIEWS_VERIFIED');
assert.equal(finished.arbSha256, sha(arbRaw));
assert.equal(finished.rqSha256, sha(rqRaw));
assert.equal(finished.authorizesAction, false);
assert.equal(Object.hasOwn(finished, 'signingBody'), false);

const rejected = [];
function refuse(label, inputs, pattern, scope) {
    assert.throws(() => call(inputs, scope), pattern);
    rejected.push(label);
}
refuse('orphanRq', {rqRaw}, /R4_REVIEW_RQ_WITHOUT_ARB/);
refuse('wrongTrustPin', {trustedTrustSha256: '4'.repeat(64)}, /R4_REVIEW_TRUST_PIN/);
const commonKey = encode({...trust, rqPublic: trust.arbPublic});
refuse('sharedReviewKey', {trustRaw: commonKey, trustedTrustSha256: sha(commonKey)}, /R4_REVIEW_DISTINCT_KEYS/);
refuse('foreignArb', {arbRaw: sign(body, foreign)}, /R4_REVIEW_SIGNATURE:ARB/);
refuse('foreignRq', {arbRaw, rqRaw: sign(rqBody, foreign)}, /R4_REVIEW_SIGNATURE:RQ/);
refuse('historicalArb', {arbRaw: sign({...body, subjectSha256: '5'.repeat(64)}, arb)}, /R4_REVIEW_SCOPE:ARB/);
refuse('historicalRq', {arbRaw, rqRaw: sign({...rqBody, subjectSha256: '5'.repeat(64)}, rq)}, /R4_REVIEW_SCOPE:RQ/);
refuse('differentArbLink', {arbRaw, rqRaw: sign({...rqBody, arbSha256: '6'.repeat(64)}, rq)}, /R4_REVIEW_SCOPE:RQ/);
refuse('wrongManifest', {arbRaw: sign({...body, manifestSha256: '7'.repeat(64)}, arb)}, /R4_REVIEW_SCOPE:ARB/);
refuse('arbRejected', {arbRaw: sign({...body, decision: 'REJECTED'}, arb)}, /R4_REVIEW_SCOPE:ARB/);
refuse('extraByte', {arbRaw: Buffer.concat([arbRaw, Buffer.from('\n')])}, /R4_REVIEW_NONCANONICAL/);
refuse('waitingHandoff', {}, /R4_REVIEW_HANDOFF/, {stage: 'WAITING_FOR_ATTESTATION'});
console.log(JSON.stringify({fixtureOnly: true, steps: ['REQUEST_ARB', request.stage, finished.stage],
    rejected, authorizesAction: false, admissionRequested: false, pixInsightStarted: false}));
