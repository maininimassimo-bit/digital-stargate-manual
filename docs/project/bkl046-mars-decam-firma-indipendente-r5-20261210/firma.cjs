'use strict';
const {createHash, createPublicKey, verify} = require('node:crypto');
const {verifier} = require('../BKL046-MARS-DECam-Prova-Verdetti-R5-20261210/verdetto.cjs');
const {priorArb} = require('../BKL046-MARS-DECam-Guardia-Verdetti-R5-20261210/guardia.cjs');
const HASH = /^[a-f0-9]{64}$/;
const roles = ['arb', 'rq'];
const kinds = ['science', 'composition', 'release'];
const bytes = value => Buffer.from(JSON.stringify(value));
const digest = value => createHash('sha256').update(value).digest('hex');
function need(ok, reason) { if (!ok) throw Error(reason); }

function decode(raw, limit) {
    need(Buffer.isBuffer(raw) && 0 < raw.length && raw.length <= limit, 'DECAM_REVIEW_SIGNING_LENGTH');
    return JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(raw));
}

function keyBody(challenge, role, spki) {
    need(challenge.schema === 'BKL046_DECAM_REVIEWER_CHALLENGES_V1' && roles.includes(role) &&
        HASH.test(challenge.indexSha256) && Number.isSafeInteger(challenge.expiresAtMs) &&
        typeof spki === 'string' && spki.length === 60, 'DECAM_REVIEW_SIGNING_CHALLENGE');
    const identity = challenge.reviewers[role];
    need(identity && /^\/root(?:\/[a-z][a-z0-9_]*)+$/.test(identity.identity) &&
        HASH.test(identity.nonce), 'DECAM_REVIEW_SIGNING_IDENTITY');
    return bytes({schema: 'BKL046_DECAM_REVIEWER_KEY_PROOF_V1', role, identity: identity.identity,
        indexSha256: challenge.indexSha256, nonce: identity.nonce, expiresAtMs: challenge.expiresAtMs, spki});
}

function packageSignature(body, signature, spki) {
    const der = Buffer.from(spki, 'base64');
    const key = createPublicKey({type: 'spki', format: 'der', key: der});
    need(der.toString('base64') === spki && key.asymmetricKeyType === 'ed25519' &&
        Buffer.isBuffer(signature) && signature.length === 64 && verify(null, body, key, signature),
        'DECAM_REVIEW_SIGNING_SIGNATURE');
    return bytes({body: body.toString('base64'), signature: signature.toString('base64')});
}

function prepare({requestRaw, policyRaw, indexRaw, reportRaw, subjectBuffers, notBeforeMs, expiresAtMs, now = Date.now()}) {
    const request = decode(requestRaw, 262144);
    const policy = decode(policyRaw, 4096);
    const index = decode(indexRaw, 4096);
    const role = request.role;
    const policySha256 = digest(policyRaw);
    need(roles.includes(role) && request.schema === 'BKL046_DECAM_RECEIPT_REQUEST_R5_V1' &&
        request.operation === 'review', 'DECAM_REVIEW_SIGNING_REQUEST');
    need(index.schema === 'BKL046_DECAM_RECEIPT_COMMISSIONING_INDEX_V1' &&
        digest(indexRaw) === policy.fascicoloSha256, 'DECAM_REVIEW_SIGNING_INDEX');
    need(Buffer.isBuffer(reportRaw) && 0 < reportRaw.length && reportRaw.length <= 8192 &&
        kinds.every(name => Buffer.isBuffer(subjectBuffers[name]) && subjectBuffers[name].length > 0),
        'DECAM_REVIEW_SIGNING_SUBJECTS');
    need([notBeforeMs, expiresAtMs, now].every(Number.isSafeInteger) && notBeforeMs <= now && now < expiresAtMs &&
        expiresAtMs - notBeforeMs <= 86400000, 'DECAM_REVIEW_SIGNING_TIME');
    const subjects = Object.fromEntries(kinds.map(kind => [kind, digest(subjectBuffers[kind])]));
    const requestSha256 = digest(requestRaw);
    const predecessor = role === 'rq' ? priorArb(request.inputs.arb) : null;
    const reviewer = policy.reviewers[role];
    const check = verifier(policyRaw, policySha256);
    const body = bytes({schema: 'BKL046_DECAM_INDEPENDENT_REVIEW_V1', role, reviewer: reviewer.identity,
        decision: 'APPROVED', fascicoloSha256: policy.fascicoloSha256, requestSha256, subjects,
        priorArbSha256: predecessor, reportSha256: digest(reportRaw), notBeforeMs, expiresAtMs});
    return {body, finish(signature) {
        const verdict = packageSignature(body, signature, reviewer.spki);
        const result = check(verdict, {role, requestSha256, expectedSubjects: subjects, priorArbSha256: predecessor,
            reportRaw, now});
        const approval = bytes({schema: 'BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1', role, operation: 'review',
            requestSha256, subjects, evidenceSha256: result.verdictSha256, notBeforeMs, expiresAtMs});
        const entries = {request: requestRaw, approval, policy: policyRaw, verdict, report: reportRaw};
        return bytes(Object.fromEntries(Object.entries(entries).map(([field, raw]) => [field, raw.toString('base64')])));
    }};
}

module.exports = {keyBody, packageSignature, prepare};
