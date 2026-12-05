'use strict';

const crypto = require('node:crypto');

const domain = 'DSG_MARS_V12_ISSUER_KEY_POSSESSION_V1';
const hex = /^[a-f0-9]{64}$/;
const decimal = /^[1-9]\d{0,19}$/;
const maxAge = 3_000_000_000n;
const uint64 = (1n << 64n) - 1n;
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

function need(ok, reason) {
    if (!ok) throw Error(reason);
}

function canonical(map) {
    const ordered = {};
    for (const key of Object.keys(map).sort()) ordered[key] = map[key];
    return Buffer.from(JSON.stringify(ordered) + '\n');
}

function challengeTime(value) {
    need(typeof value === 'string' && decimal.test(value) && BigInt(value) <= uint64, 'CHALLENGE_FILETIME');
    return BigInt(value);
}

function verify({scope, challengeBytes, challengePin, publicDer, signature, nowFiletime}) {
    need(scope && scope.schema === domain && hex.test(scope.publicSha256) &&
         hex.test(scope.receiptSha256) && hex.test(scope.witnessSha256) &&
         hex.test(scope.candidateSha256) && scope.host === 'DSG-SHARED', 'ATTESTATION_SCOPE');
    need(typeof challengePin === 'string' && hex.test(challengePin) &&
         Buffer.isBuffer(challengeBytes) && challengeBytes.length <= 2048 &&
         sha(challengeBytes) === challengePin, 'CHALLENGE_PIN');
    const challenge = JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(challengeBytes));
    need(challenge && typeof challenge === 'object' && !Array.isArray(challenge) &&
         Object.keys(challenge).sort().join(',') ===
            'candidateSha256,expiresFiletime,issuedFiletime,nonce,receiptSha256,schema,witnessSha256' &&
         canonical(challenge).equals(challengeBytes), 'CHALLENGE_CANONICAL');
    need(challenge.schema === domain && typeof challenge.nonce === 'string' && hex.test(challenge.nonce) &&
         challenge.candidateSha256 === scope.candidateSha256 &&
         challenge.receiptSha256 === scope.receiptSha256 &&
         challenge.witnessSha256 === scope.witnessSha256, 'CHALLENGE_SCOPE');
    const issued = challengeTime(challenge.issuedFiletime);
    const expires = challengeTime(challenge.expiresFiletime);
    const now = challengeTime(nowFiletime);
    need(challengeTime(scope.observedAtFiletime) <= issued && issued <= now && now < expires &&
         expires-issued <= maxAge, 'CHALLENGE_EXPIRED_OR_FUTURE');
    need(Buffer.isBuffer(publicDer) && publicDer.length === 44 && sha(publicDer) === scope.publicSha256,
         'ISSUER_PUBLIC_PIN');
    const publicKey = crypto.createPublicKey({key:publicDer,format:'der',type:'spki'});
    need(publicKey.asymmetricKeyType === 'ed25519' &&
         publicKey.export({format:'der',type:'spki'}).equals(publicDer), 'ISSUER_PUBLIC_TYPE');
    need(Buffer.isBuffer(signature) && signature.length === 64 &&
         crypto.verify(null,challengeBytes,publicKey,signature), 'ISSUER_SIGNATURE');
    return Object.freeze({schema:domain,challengeSha256:challengePin,publicSha256:scope.publicSha256,
                          receiptSha256:scope.receiptSha256,witnessSha256:scope.witnessSha256,
                          challengeSignatureValid:true,currentTokenVerifiedByThisModule:false,
                          authorizesRecovery:false});
}

module.exports={verify};