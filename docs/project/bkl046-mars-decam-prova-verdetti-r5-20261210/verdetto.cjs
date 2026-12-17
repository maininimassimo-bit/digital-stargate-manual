'use strict';
const {createHash, createPublicKey, verify} = require('node:crypto');
const HASH = /^[a-f0-9]{64}$/;
const APPROVAL = 'BKL046_DECAM_INDEPENDENT_REVIEW_V1';
const decisions = ['arb', 'rq'];
const fields = ['schema', 'role', 'reviewer', 'decision', 'fascicoloSha256', 'requestSha256',
    'subjects', 'priorArbSha256', 'reportSha256', 'notBeforeMs', 'expiresAtMs'];
const subjects = ['science', 'composition', 'release'];
const digest = value => createHash('sha256').update(value).digest('hex');
const utf8 = new TextDecoder('utf-8', {fatal: true});

function need(ok, reason) {
    if (!ok) throw Error(reason);
}

function exact(value, keys) {
    return value !== null && typeof value === 'object' && !Array.isArray(value) &&
        Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value, key));
}

function parseBytes(raw, limit) {
    need(Buffer.isBuffer(raw) && raw.length > 0 && raw.length <= limit, 'DECAM_REVIEW_LENGTH');
    return JSON.parse(utf8.decode(raw));
}

function decode(text, limit) {
    need(typeof text === 'string' && text.length <= Math.ceil(limit / 3) * 4, 'DECAM_REVIEW_ENCODING');
    const raw = Buffer.from(text, 'base64');
    need(raw.length > 0 && raw.length <= limit && raw.toString('base64') === text, 'DECAM_REVIEW_ENCODING');
    return raw;
}

function verifier(policyRaw, policySha256) {
    // The calling service must obtain both values from its commissioned protected configuration.
    const policy = parseBytes(policyRaw, 4096);
    need(digest(policyRaw) === policySha256 && exact(policy, ['schema', 'fascicoloSha256', 'reviewers']) &&
        policy.schema === 'BKL046_DECAM_REVIEW_KEY_POLICY_V1' && HASH.test(policy.fascicoloSha256) &&
        exact(policy.reviewers, decisions), 'DECAM_REVIEW_POLICY');
    const keys = {};
    for (const role of decisions) {
        const row = policy.reviewers[role];
        need(exact(row, ['identity', 'spki']) && typeof row.identity === 'string' &&
            /^\/root(?:\/[a-z][a-z0-9_]*)+$/.test(row.identity), 'DECAM_REVIEW_IDENTITY');
        const der = decode(row.spki, 44);
        const key = createPublicKey({key: der, type: 'spki', format: 'der'});
        need(key.asymmetricKeyType === 'ed25519' && key.export({type: 'spki', format: 'der'}).equals(der),
            'DECAM_REVIEW_KEY');
        keys[role] = {identity: row.identity, pin: digest(der), key};
    }
    need(keys.arb.identity !== keys.rq.identity && keys.arb.pin !== keys.rq.pin, 'DECAM_REVIEW_INDEPENDENCE');

    return function check(envelopeRaw, {role, requestSha256, expectedSubjects, priorArbSha256, reportRaw, now}) {
        need(decisions.includes(role), 'DECAM_REVIEW_ROLE');
        const envelope = parseBytes(envelopeRaw, 4096);
        need(exact(envelope, ['body', 'signature']), 'DECAM_REVIEW_FORMAT');
        const raw = decode(envelope.body, 2048);
        const signature = decode(envelope.signature, 64);
        need(signature.length === 64 && verify(null, raw, keys[role].key, signature), 'DECAM_REVIEW_SIGNATURE');
        const row = parseBytes(raw, 2048);
        // Exact canonical bytes prevent duplicate keys and ambiguous encodings at the signing boundary.
        const canonical = Object.fromEntries(fields.map(key => [key, row[key]]));
        if (exact(row.subjects, subjects)) {
            canonical.subjects = Object.fromEntries(subjects.map(key => [key, row.subjects[key]]));
        }
        need(exact(row, fields) && Buffer.from(JSON.stringify(canonical)).equals(raw), 'DECAM_REVIEW_FORMAT');
        need(row.schema === APPROVAL && row.role === role && row.reviewer === keys[role].identity &&
            row.decision === 'APPROVED' && row.fascicoloSha256 === policy.fascicoloSha256 &&
            HASH.test(requestSha256) && row.requestSha256 === requestSha256 &&
            exact(row.subjects, subjects) && exact(expectedSubjects, subjects) &&
            subjects.every(key => HASH.test(row.subjects[key]) && row.subjects[key] === expectedSubjects[key]) &&
            (role === 'arb' ? priorArbSha256 === null : typeof priorArbSha256 === 'string' &&
                HASH.test(priorArbSha256)) && row.priorArbSha256 === priorArbSha256, 'DECAM_REVIEW_SCOPE');
        need(Buffer.isBuffer(reportRaw) && reportRaw.length > 0 && reportRaw.length <= 262144 &&
            row.reportSha256 === digest(reportRaw), 'DECAM_REVIEW_REPORT');
        need([now, row.notBeforeMs, row.expiresAtMs].every(Number.isSafeInteger) &&
            row.notBeforeMs <= now && now < row.expiresAtMs &&
            row.expiresAtMs - row.notBeforeMs <= 86400000, 'DECAM_REVIEW_TIME');
        return Object.freeze({role, identity: row.reviewer, verdictSha256: digest(envelopeRaw),
            reportSha256: row.reportSha256, requestSha256: row.requestSha256, expiresAtMs: row.expiresAtMs});
    };
}

module.exports = {verifier};
