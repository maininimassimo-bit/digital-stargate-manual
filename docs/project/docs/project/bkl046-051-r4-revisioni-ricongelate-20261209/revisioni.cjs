'use strict';

const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const catalogue = path.join(__dirname, '..', 'BKL046-051-R4-Catalogo-Ricongelato-20261209');
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const isPin = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

function decode(raw, canonical) {
    assert(Buffer.isBuffer(raw) && raw.length > 0 && raw.length <= 65_536, 'R4_REVIEW_BYTES');
    const data = JSON.parse(raw);
    assert(Buffer.from(canonical(data)).equals(raw), 'R4_REVIEW_NONCANONICAL');
    return data;
}

function key(encoded) {
    const pub = crypto.createPublicKey({key: Buffer.from(encoded, 'base64'), format: 'der', type: 'spki'});
    assert(pub.asymmetricKeyType === 'ed25519' &&
        pub.export({format: 'der', type: 'spki'}).toString('base64') === encoded, 'R4_REVIEW_PUBLIC_KEY');
    return pub;
}

function verify(raw, expected, publicKey, canonical) {
    const packet = decode(raw, canonical);
    assert.deepEqual(Object.keys(packet).sort(), ['body', 'signature'], 'R4_REVIEW_PACKET');
    assert.deepEqual(packet.body, expected, 'R4_REVIEW_SCOPE:' + expected.role);
    assert(typeof packet.signature === 'string', 'R4_REVIEW_SIGNATURE:' + expected.role);
    const signature = Buffer.from(packet.signature, 'base64');
    assert(signature.length === 64 && signature.toString('base64') === packet.signature &&
        crypto.verify(null, Buffer.from(canonical(expected)), publicKey, signature),
    'R4_REVIEW_SIGNATURE:' + expected.role);
}

function next(handoff, {trustRaw, trustedTrustSha256, arbRaw, rqRaw}, canonical) {
    assert(handoff.stage === 'READY_FOR_ARB_REVIEW' && handoff.authorizesAction === false &&
        isPin(handoff.f06SubjectSha256), 'R4_REVIEW_HANDOFF');
    const arb = decode(Buffer.from(handoff.signingBody), canonical);
    assert.deepEqual(Object.keys(arb).sort(), ['decision', 'manifestSha256', 'protocol', 'role', 'subjectSha256']);
    assert(arb.protocol === 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1' &&
        arb.role === 'ARB' && arb.decision === 'APPROVED' &&
        isPin(arb.subjectSha256) && isPin(arb.manifestSha256), 'R4_REVIEW_HANDOFF_SCOPE');
    assert(isPin(trustedTrustSha256) && Buffer.isBuffer(trustRaw) && sha(trustRaw) === trustedTrustSha256,
        'R4_REVIEW_TRUST_PIN');
    const trust = decode(trustRaw, canonical);
    assert.deepEqual(Object.keys(trust).sort(), ['arbPublic', 'protocol', 'rqPublic']);
    assert(trust.protocol === 'DSG_R4_R11_F06_COMMON_TRUST_V1' &&
        trust.arbPublic !== trust.rqPublic, 'R4_REVIEW_DISTINCT_KEYS');
    const arbKey = key(trust.arbPublic);
    const rqKey = key(trust.rqPublic);
    const scope = {commonSubjectSha256: arb.subjectSha256, f06SubjectSha256: handoff.f06SubjectSha256,
        manifestSha256: arb.manifestSha256, trustSha256: trustedTrustSha256, authorizesAction: false};
    if (arbRaw === null) {
        assert(rqRaw === null, 'R4_REVIEW_RQ_WITHOUT_ARB');
        return {...scope, stage: 'REQUEST_ARB', signingBody: handoff.signingBody};
    }
    verify(arbRaw, arb, arbKey, canonical);
    const rq = {...arb, role: 'RQ', arbSha256: sha(arbRaw)};
    if (rqRaw === null) return {...scope, stage: 'REQUEST_RQ', signingBody: canonical(rq), arbSha256: rq.arbSha256};
    verify(rqRaw, rq, rqKey, canonical);
    return {...scope, stage: 'SIGNED_REVIEWS_VERIFIED', arbSha256: rq.arbSha256, rqSha256: sha(rqRaw)};
}

function read(file, limit, optional = false) {
    let stat;
    try { stat = fs.lstatSync(file); }
    catch (error) {
        if (optional && error.code === 'ENOENT') return null;
        throw error;
    }
    assert(stat.isFile() && stat.nlink === 1 && stat.size > 0 && stat.size <= limit, 'R4_REVIEW_FILE');
    const raw = fs.readFileSync(file);
    assert.equal(stat.size, raw.length, 'R4_REVIEW_FILE_SIZE');
    return raw;
}

function main() {
    const [directory, trustedTrustSha256] = process.argv.slice(2);
    assert(process.argv.length === 4 && isPin(trustedTrustSha256), 'R4_REVIEW_ARGUMENTS');
    assert.equal(sha(fs.readFileSync(process.execPath)),
        'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484', 'R4_REVIEW_RUNTIME');
    const handoffScript = path.join(catalogue, 'consegna.cjs');
    assert.equal(sha(read(handoffScript, 65_536)),
        'e092d894bd7e0395d87ffd7e41057dc5dd34f769c260b062a3c5ed1d1e8c200f', 'R4_REVIEW_HANDOFF_PIN');
    const catalogueScript = path.join(catalogue, 'componi.cjs');
    assert.equal(sha(read(catalogueScript, 65_536)),
        'd6ce496a784946b0f28486c7d829fdcb125abe9a1a5cf8d8b97b577ddeb92ead', 'R4_REVIEW_CATALOGUE_PIN');
    const handoff = JSON.parse(execFileSync(process.execPath, [handoffScript], {encoding: 'utf8', timeout: 250_000}));
    if (handoff.stage === 'WAITING_FOR_ATTESTATION') {
        console.log(JSON.stringify(handoff));
        return;
    }
    const root = path.resolve(directory);
    assert.equal(fs.realpathSync.native(root).toLowerCase(), root.toLowerCase(), 'R4_REVIEW_AUTHORITY_ALIAS');
    const {canonical} = require(catalogueScript);
    console.log(JSON.stringify(next(handoff, {
        trustRaw: read(path.join(root, 'COMMON-TRUST.json'), 65_536), trustedTrustSha256,
        arbRaw: read(path.join(root, 'COMMON-ARB.json'), 65_536, true),
        rqRaw: read(path.join(root, 'COMMON-RQ.json'), 65_536, true),
    }, canonical)));
}

module.exports = {next};
if (require.main === module) {
    try { main(); } catch (error) { console.error(error.message); process.exitCode = 1; }
}
