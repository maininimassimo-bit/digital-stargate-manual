/** Offline verification only. No signing, transport, lease, or launch authority. */
import { createHash, createPublicKey, verify } from 'node:crypto';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const roles = ['arb', 'rq', 'owner', 'supervisor'];
const scope = 'DSG_BKL051_S1_TRIPLET_REVIEW';
const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const ref = value => typeof value === 'string' && /^[a-f0-9]{32}$/.test(value);

function need(ok, reason) {
    if (!ok) throw new Error('S1_REVIEW_' + reason);
}

// The records below are restricted to ASCII identifiers and safe integers.
function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object')
        return '{' + Object.keys(value).sort().map(k => JSON.stringify(k) + ':' + canonical(value[k])).join(',') + '}';
    return JSON.stringify(value);
}

function decode(bytes) {
    need(Buffer.isBuffer(bytes) && bytes.length > 0 && bytes.length <= 65536, 'BYTES');
    const record = JSON.parse(bytes.toString('utf8'));
    need(record && typeof record === 'object' && !Array.isArray(record)
        && Buffer.from(canonical(record)).equals(bytes), 'CANONICAL');
    return record;
}

function exact(obj, names) {
    need(obj && typeof obj === 'object' && !Array.isArray(obj)
        && canonical(Object.keys(obj).sort()) === canonical([...names].sort()), 'FIELDS');
}

function binary(text) {
    need(typeof text === 'string', 'BASE64');
    const bytes = Buffer.from(text, 'base64');
    need(bytes.toString('base64') === text, 'BASE64');
    return bytes;
}

function publicKey(text) {
    const bytes = binary(text);
    const key = createPublicKey({key: bytes, format: 'der', type: 'spki'});
    need(key.asymmetricKeyType === 'ed25519'
        && key.export({format: 'der', type: 'spki'}).equals(bytes), 'KEY');
    return key;
}

function validateSubject(bytes, expected) {
    const {subjectSha256, ...value} = decode(bytes);
    const hashes = ['currentSha256', 'reservedOperationsSha256', 'selectionSha256',
        'proposalSha256', 'handoffSha256', 'intentSha256'];
    exact(value, ['protocol', 'milestone', 'frames', 'launchAuthorized', 'scientificValidation', ...hashes]);
    need(value.protocol === 'DSG_BKL051_TRIPLET_REVIEW_V1' && value.milestone === 'BKL-051'
        && value.launchAuthorized === false && value.scientificValidation === 'NOT_VALIDATED'
        && hashes.every(k => digest(value[k])) && digest(expected) && expected === subjectSha256
        && sha(canonical(value)) === expected, 'SUBJECT');
    need(Array.isArray(value.frames) && value.frames.length === 3, 'TRIPLET');
    const ids = new Set();
    value.frames.forEach((frame, i) => {
        exact(frame, ['ordinal','operationRef','reservationRef','operatorPlanSha256',
            'manifestSha256','requestSelectionSha256']);
        need(frame.ordinal === i && ref(frame.operationRef) && ref(frame.reservationRef)
            && [frame.operatorPlanSha256, frame.manifestSha256, frame.requestSelectionSha256].every(digest), 'FRAME');
        ids.add(frame.operationRef);
        ids.add(frame.reservationRef);
    });
    need(ids.size === 6, 'IDENTITY');
}

function checkPacket(raw, key, expected) {
    const packet = decode(raw);
    exact(packet, ['body','signature']);
    const sig = binary(packet.signature);
    need(canonical(packet.body) === canonical(expected), 'SCOPE');
    need(sig.length === 64 && verify(null, Buffer.from(canonical(expected)), key, sig), 'SIGNATURE');
    return sha(raw);
}

// Only a trusted caller can provide fresh pins and the expected, single-use
// review reference. A successful read does not consume that reference.
export function inspectReviews({trustRaw, trustSha256, subjectRaw, subjectSha256,
                                reviewRef, arbRaw, rqRaw, ownerRaw, nowMs}) {
    validateSubject(subjectRaw, subjectSha256);
    const trust = decode(trustRaw);
    exact(trust, ['protocol', ...roles]);
    need(digest(trustSha256) && sha(trustRaw) === trustSha256 && ref(reviewRef)
        && trust.protocol === 'DSG_BKL051_S1_TRUST_V1', 'TRUST');
    const keys = roles.map(role => publicKey(trust[role]));
    need(new Set(roles.map(role => trust[role])).size === roles.length, 'ROLES');
    const common = {protocol: 'DSG_BKL051_S1_REVIEW_V1', scope, reviewRef, trustSha256, subjectSha256};
    const arbSha256 = checkPacket(arbRaw, keys[0], {...common, role:'ARB', decision:'APPROVED'});
    const rqSha256 = checkPacket(rqRaw, keys[1], {...common, role:'RQ', decision:'APPROVED', arbSha256});
    const {issuedMs, expiresMs} = decode(ownerRaw).body;
    const ownerSha256 = checkPacket(ownerRaw, keys[2], {...common, role:'OWNER',
        decision:'SUBMIT_FOR_R4', arbSha256, rqSha256, issuedMs, expiresMs});
    need([issuedMs, expiresMs, nowMs].every(Number.isSafeInteger) && issuedMs > 0
        && issuedMs <= nowMs && nowMs < expiresMs, 'TIME');
    return Object.freeze({subjectSha256, reviewRef, arbSha256, rqSha256, ownerSha256,
        expiresMs, admissionRequested:false, launchAuthorized:false, scientificValidation:'NOT_VALIDATED'});
}
