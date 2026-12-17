'use strict';

const fs = require('node:fs');
const crypto = require('node:crypto');
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const SCHEMA = 'BKL046_DECAM_INTERACTIVE_WINDOW_V1';

function canonical(row) {
    if (row && typeof row === 'object') {
        return '{' + Object.keys(row).sort().map(key => JSON.stringify(key) + ':' + canonical(row[key])).join(',') + '}';
    }
    return JSON.stringify(row);
}

function base64(value) {
    if (typeof value !== 'string') throw Error('DECAM_ACK_TYPE');
    const raw = Buffer.from(value, 'base64');
    if (raw.toString('base64') !== value) throw Error('DECAM_ACK_BASE64');
    return raw;
}

function verify(row, now) {
    const { challenge, packet, observerDer, observerKeySha256 } = row;
    const keyBytes = base64(observerDer);
    if (keyBytes.length !== 44 || hash(keyBytes) !== observerKeySha256 ||
            challenge.schema !== SCHEMA || !/^[a-f0-9]{32}$/.test(challenge.challenge) ||
            !Number.isSafeInteger(challenge.issuedMs) || !Number.isSafeInteger(challenge.expiresMs) ||
            challenge.expiresMs - challenge.issuedMs !== 5000 ||
            now < challenge.issuedMs || now >= challenge.expiresMs) {
        return false;
    }
    const key = crypto.createPublicKey({ key: keyBytes, type: 'spki', format: 'der' });
    const wire = base64(packet);
    if (key.asymmetricKeyType !== 'ed25519' || wire.length < 1 || wire.length > 4096) return false;
    const signed = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(wire));
    if (Object.keys(signed).sort().join(',') !== 'body,signature' || !wire.equals(Buffer.from(canonical(signed)))) {
        return false;
    }
    const { body, signature } = signed;
    const expected = { schema: SCHEMA, challengeSha256: hash(Buffer.from(canonical(challenge))),
        observation: challenge.scope, observedMs: body.observedMs };
    const sig = base64(signature);
    return Number.isSafeInteger(body.observedMs) && body.observedMs >= challenge.issuedMs && body.observedMs <= now &&
        canonical(expected) === canonical(body) && sig.length === 64 &&
        crypto.verify(null, Buffer.from(canonical(body)), key, sig);
}

if (require.main === module) {
    try {
        const bytes = Buffer.alloc(12289);
        let length = 0;
        while (length < bytes.length) {
            const count = fs.readSync(0, bytes, length, bytes.length - length, null);
            if (!count) break;
            length += count;
        }
        const row = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes.subarray(0, length)));
        if (length >= bytes.length || !verify(row, Date.now())) process.exitCode = 13;
        else process.stdout.write('DECAM_OBSERVER_ACK_VERIFIED\n');
    } catch {
        process.exitCode = 13;
    }
}

module.exports = { verify };
