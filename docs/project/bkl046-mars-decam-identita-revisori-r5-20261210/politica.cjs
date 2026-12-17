'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash, createPublicKey, verify} = require('node:crypto');
const HASH = /^[a-f0-9]{64}$/;
const NONCE = /^[a-f0-9]{64}$/;
const IDENTITY = /^\/root(?:\/[a-z][a-z0-9_]*)+$/;
const roles = ['arb', 'rq'];
const fields = ['schema', 'role', 'identity', 'indexSha256', 'nonce', 'expiresAtMs', 'spki'];
const utf8 = new TextDecoder('utf-8', {fatal: true});
const bytes = value => Buffer.from(JSON.stringify(value));
const digest = value => createHash('sha256').update(value).digest('hex');
function need(ok, reason) { if (!ok) throw Error(reason); }

function exact(value, keys) {
    return value !== null && typeof value === 'object' && !Array.isArray(value) &&
        Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value, key));
}

function decode(text, limit) {
    need(typeof text === 'string' && text.length <= Math.ceil(limit / 3) * 4, 'DECAM_REVIEW_IDENTITY_ENCODING');
    const raw = Buffer.from(text, 'base64');
    need(raw.length > 0 && raw.length <= limit && raw.toString('base64') === text, 'DECAM_REVIEW_IDENTITY_ENCODING');
    return raw;
}

function parse(raw, max) {
    need(Buffer.isBuffer(raw) && 0 < raw.length && raw.length <= max, 'DECAM_REVIEW_IDENTITY_LENGTH');
    return JSON.parse(utf8.decode(raw));
}

function build({indexRaw, challenge, responses, now = Date.now()}) {
    const index = parse(indexRaw, 4096);
    need(index.schema === 'BKL046_DECAM_RECEIPT_COMMISSIONING_INDEX_V1' &&
        HASH.test(index.runtimeManifestSha256) && HASH.test(index.releaseSha256) &&
        exact(index.administration, ['admin/avvia.py', 'admin/layout.py', 'admin/preflight.cjs']) &&
        Object.values(index.administration).every(pin => typeof pin === 'string' && HASH.test(pin)),
        'DECAM_REVIEW_IDENTITY_INDEX');
    const indexPin = digest(indexRaw);
    need(exact(challenge, ['schema', 'indexSha256', 'expiresAtMs', 'reviewers']) &&
        challenge.schema === 'BKL046_DECAM_REVIEWER_CHALLENGES_V1' && challenge.indexSha256 === indexPin &&
        Number.isSafeInteger(challenge.expiresAtMs) && Number.isSafeInteger(now) &&
        now < challenge.expiresAtMs && challenge.expiresAtMs - now <= 86400000 &&
        exact(challenge.reviewers, roles) && exact(responses, roles), 'DECAM_REVIEW_IDENTITY_CHALLENGE');
    const reviewers = {};
    for (const role of roles) {
        const expected = challenge.reviewers[role];
        need(exact(expected, ['identity', 'nonce']) && typeof expected.identity === 'string' &&
            IDENTITY.test(expected.identity) && typeof expected.nonce === 'string' && NONCE.test(expected.nonce),
            'DECAM_REVIEW_IDENTITY_EXPECTED');
        const envelope = parse(responses[role], 4096);
        need(exact(envelope, ['body', 'signature']), 'DECAM_REVIEW_IDENTITY_PROOF');
        const raw = decode(envelope.body, 2048);
        const proof = parse(raw, 2048);
        need(exact(proof, fields) && bytes(Object.fromEntries(fields.map(key => [key, proof[key]]))).equals(raw) &&
            proof.schema === 'BKL046_DECAM_REVIEWER_KEY_PROOF_V1' && proof.role === role &&
            proof.identity === expected.identity && proof.nonce === expected.nonce &&
            proof.indexSha256 === indexPin && proof.expiresAtMs === challenge.expiresAtMs,
            'DECAM_REVIEW_IDENTITY_SCOPE');
        const der = decode(proof.spki, 44);
        const key = createPublicKey({key: der, type: 'spki', format: 'der'});
        const signature = decode(envelope.signature, 64);
        need(key.asymmetricKeyType === 'ed25519' && key.export({type: 'spki', format: 'der'}).equals(der) &&
            signature.length === 64 && verify(null, raw, key, signature), 'DECAM_REVIEW_IDENTITY_SIGNATURE');
        reviewers[role] = {identity: expected.identity, spki: proof.spki};
    }
    need(reviewers.arb.identity !== reviewers.rq.identity && reviewers.arb.spki !== reviewers.rq.spki &&
        challenge.reviewers.arb.nonce !== challenge.reviewers.rq.nonce, 'DECAM_REVIEW_IDENTITY_INDEPENDENCE');
    return bytes({schema: 'BKL046_DECAM_REVIEW_KEY_POLICY_V1', fascicoloSha256: indexPin, reviewers});
}

function read(file, max) {
    const absolute = path.resolve(file);
    const status = fs.lstatSync(absolute);
    need(status.isFile() && status.nlink === 1 && status.size > 0 && status.size <= max &&
        fs.realpathSync.native(absolute).toLowerCase() === absolute.toLowerCase(), 'DECAM_REVIEW_IDENTITY_PATH');
    return fs.readFileSync(absolute);
}

if (require.main === module) {
    try {
        const [index, challenges, arb, rq, output] = process.argv.slice(2);
        need(process.argv.length === 7, 'DECAM_REVIEW_IDENTITY_ARGUMENTS');
        const policy = build({indexRaw: read(index, 4096), challenge: parse(read(challenges, 4096), 4096),
            responses: {arb: read(arb, 4096), rq: read(rq, 4096)}});
        fs.writeFileSync(output, policy, {flag: 'wx', flush: true});
        console.log(JSON.stringify({policySha256: digest(policy), ownerAttested: false}));
    } catch (error) {
        console.error(/^DECAM_REVIEW_IDENTITY_[A-Z_]+$/.test(error.message) ? error.message : 'DECAM_REVIEW_IDENTITY_FAILED');
        process.exitCode = 13;
    }
}
module.exports = {build};
