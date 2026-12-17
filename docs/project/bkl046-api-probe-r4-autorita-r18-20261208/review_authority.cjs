'use strict';

const crypto = require('node:crypto');
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');

// The four serialization and signature primitives below retain their reviewed F06 bodies.

function canonical(value) {
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value!==null&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function decode(raw) {
    if(!Buffer.isBuffer(raw)||raw.length===0||raw.length>65536)throw Error('F06_AUTHORITY_BYTES');
    const text=raw.toString('utf8');
    const record=JSON.parse(text);
    // Canonical input also rejects duplicate keys, invisible suffixes and
    // invalid UTF-8 before any field or signature is accepted.
    if(!Buffer.from(canonical(record),'utf8').equals(raw))throw Error('F06_AUTHORITY_CANONICAL');
    return record;
}

function fields(record,names) {
    if(!record||typeof record!=='object'||Array.isArray(record)||
       Object.keys(record).sort().join(',')!==[...names].sort().join(','))
        throw Error('F06_AUTHORITY_FIELDS');
}

function key(encoded) {
    const value=crypto.createPublicKey({key:Buffer.from(encoded,'base64'),type:'spki',format:'der'});
    if(value.asymmetricKeyType!=='ed25519'||
       value.export({type:'spki',format:'der'}).toString('base64')!==encoded)
        throw Error('F06_AUTHORITY_PUBLIC_KEY');
    return value;
}

function signed(raw,identity) {
    const packet=decode(raw);
    fields(packet,['body','signature']);
    const sig=Buffer.from(packet.signature,'base64');
    if(sig.length!==64||sig.toString('base64')!==packet.signature||
       !crypto.verify(null,Buffer.from(canonical(packet.body)),identity,sig))
        throw Error('F06_AUTHORITY_SIGNATURE');
    return packet.body;
}


const TRUST_PROTOCOL = 'DSG_CAL_API_PROBE_REVIEW_POLICY_V1';
const REVIEW_PROTOCOL = 'DSG_CAL_API_PROBE_SIGNED_REVIEW_V1';
const REVIEW_SCOPE = 'FULL_API_PROBE_OPERATION';
const SHA256 = /^[a-f0-9]{64}$/;
const OPERATION = /^[a-f0-9]{32}$/;

function requireReview(condition, reason) {
    if (!condition) throw new Error('API_PROBE_AUTHORITY_' + reason);
}

function createReviewVerifier(policyRaw, expectedPolicySha256) {
    // The persistent entry must source this pin independently of the descriptor and reviews.
    requireReview(typeof expectedPolicySha256 === 'string' && SHA256.test(expectedPolicySha256),
                  'TRUST_ANCHOR_REQUIRED');
    const policy = decode(policyRaw);
    requireReview(sha(policyRaw) === expectedPolicySha256, 'TRUST_PIN');
    fields(policy, ['protocol', 'scope', 'arbPublic', 'rqPublic']);
    requireReview(policy.protocol === TRUST_PROTOCOL && policy.scope === REVIEW_SCOPE &&
                  typeof policy.arbPublic === 'string' && typeof policy.rqPublic === 'string' &&
                  policy.arbPublic !== policy.rqPublic, 'INDEPENDENT_KEYS_AND_SCOPE');
    const arbKey = key(policy.arbPublic);
    const rqKey = key(policy.rqPublic);

    return function verifyReviews(arbRaw, rqRaw, subjectSha256, operationRef) {
        requireReview(typeof subjectSha256 === 'string' && SHA256.test(subjectSha256) &&
                      typeof operationRef === 'string' && OPERATION.test(operationRef), 'EXPECTED_SUBJECT');
        const arb = signed(arbRaw, arbKey);
        const rq = signed(rqRaw, rqKey);
        const reviewFields = ['protocol', 'scope', 'decision', 'role', 'subjectSha256',
                              'operationRef', 'nativeStarted', 'evidenceSha256'];
        fields(arb, reviewFields);
        fields(rq, [...reviewFields, 'arbSha256']);
        for (const [role, review] of [['ARB', arb], ['RQ', rq]]) {
            requireReview(review.protocol === REVIEW_PROTOCOL && review.scope === REVIEW_SCOPE &&
                          review.role === role && review.decision === 'APPROVED' &&
                          review.subjectSha256 === subjectSha256 && review.operationRef === operationRef &&
                          review.nativeStarted === false && typeof review.evidenceSha256 === 'string' &&
                          SHA256.test(review.evidenceSha256), 'REVIEW_SCOPE_' + role);
        }
        const arbSha256 = sha(arbRaw);
        requireReview(rq.arbSha256 === arbSha256, 'RQ_ARB_LINK');
        return Object.freeze({subjectSha256, operationRef, policySha256: expectedPolicySha256,
                              arbSha256, rqSha256: sha(rqRaw)});
    };
}

module.exports = {createReviewVerifier};

