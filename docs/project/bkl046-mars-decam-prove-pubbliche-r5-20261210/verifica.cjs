'use strict';
const fs = require('node:fs');
const crypto = require('node:crypto');
const roles = ['arb', 'rq', 'deployment', 'operator', 'observer'];
const fields = ['commissionedAtUtc', 'host', 'operation', 'proof', 'role', 'schema', 'sid', 'spki', 'spkiSha256'];
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const bytes = value => Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(value).sort())));

function need(ok, reason) {
    if (!ok) throw Error(reason);
}

function decode(text, expected) {
    need(typeof text === 'string' && text.length <= Math.ceil(expected / 3) * 4, 'DECAM_PUBLIC_PROOF_ENCODING');
    const raw = Buffer.from(text, 'base64');
    need(raw.length === expected && raw.toString('base64') === text, 'DECAM_PUBLIC_PROOF_ENCODING');
    return raw;
}

function verify(raw, expectedTrust) {
    need(Buffer.isBuffer(raw) && 0 < raw.length && raw.length <= 8192, 'DECAM_PUBLIC_PROOF_LENGTH');
    const bundle = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(raw));
    need(bundle && Object.keys(bundle).sort().join() === [...roles].sort().join() &&
        raw.equals(bytes(bundle)), 'DECAM_PUBLIC_PROOF_BUNDLE');
    const publicKeys = {};
    for (const role of roles) {
        const record = bundle[role];
        need(record && Object.keys(record).sort().join() === fields.join() &&
            record.role === role && record.schema === 'BKL046_DECAM_V4_ROLE_IDENTITY_V1' &&
            record.host === 'DSG-SHARED' && record.operation === 'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001' &&
            Number.isFinite(Date.parse(record.commissionedAtUtc)), 'DECAM_PUBLIC_PROOF_ROLE');
        const {proof, ...body} = record;
        const der = decode(body.spki, 44);
        const key = crypto.createPublicKey({type: 'spki', format: 'der', key: der});
        need(key.asymmetricKeyType === 'ed25519' && hash(der) === body.spkiSha256 &&
            crypto.verify(null, bytes(body), key, decode(proof, 64)), 'DECAM_PUBLIC_PROOF_SIGNATURE');
        publicKeys[role] = body.spki;
    }
    need(new Set(Object.values(publicKeys)).size === roles.length, 'DECAM_PUBLIC_PROOF_KEYS');
    const trust = bytes({schema: 'DECAM_ORION_ROLE_TRUST_V2', ...publicKeys});
    const trustSha256 = hash(trust);
    need(trustSha256 === expectedTrust, 'DECAM_PUBLIC_PROOF_TRUST');
    return {trust: JSON.parse(trust), trustSha256, selfProofsVerified: roles.length};
}

if (require.main === module) {
    try {
        need(process.argv.length === 3, 'DECAM_PUBLIC_PROOF_ARGUMENTS');
        console.log(JSON.stringify(verify(fs.readFileSync(0), process.argv[2])));
    } catch (error) {
        console.error(/^DECAM_PUBLIC_PROOF_[A-Z_]+$/.test(error.message) ? error.message : 'DECAM_PUBLIC_PROOF_FAILED');
        process.exitCode = 13;
    }
}
module.exports = {verify, bytes};
