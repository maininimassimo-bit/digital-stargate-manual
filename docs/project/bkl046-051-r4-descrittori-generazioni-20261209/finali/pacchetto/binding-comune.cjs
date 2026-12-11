'use strict';

const crypto = require('node:crypto');
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const isSha = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);
const COMMON = 'DSG_PI_COMMON_COORDINATION_R4';
const PROTOCOL = 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1';
const SUBJECT = 'DSG_R4_R11_F06_COMMON_BINDING_SUBJECT_V1';
const PARTICIPANTS = ['BKL-046', 'BKL-049', 'BKL-051'];
const FILES = [
    'binding-comune.cjs',
    'r11-bootstrap-manifest.json',
    'coordinator.py',
    'original-parent-adapter.cjs',
    'handoff.cjs',
    'registry_binding.py',
    'identita.py',
    'coordinator_authority.cjs',
    'coordinator-binding.cjs',
    'f06-release-v1/guarded-entry.py',
    'f06-release-v1/coordinator-wire.py',
    'f06-release-v1/guarded_release.py',
    'f06-release-v1/authority_bridge.py',
    'f06-release-v1/custodia.py',
    'f06-release-v1/authority.cjs',
    'f06-release-v1/installed-release-policy.cjs',
    'f06-release-v1/original-parent-adapter.cjs',
];

function requireThat(ok, code) {
    if (!ok) throw Error(code);
}

function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object') {
        return '{' + Object.keys(value).sort()
            .map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    }
    return JSON.stringify(value);
}

function keys(value, names, error) {
    requireThat(value && typeof value === 'object' && !Array.isArray(value) &&
        Object.keys(value).length === names.length && names.every(name => Object.hasOwn(value, name)), error);
}

function decode(bytes, code) {
    requireThat(Buffer.isBuffer(bytes) && bytes.length > 0 && bytes.length <= 1_048_576, code);
    const value = JSON.parse(bytes.toString('utf8'));
    requireThat(Buffer.from(canonical(value)).equals(bytes), code);
    return value;
}

function privateBytes(bytes, error) {
    requireThat(Buffer.isBuffer(bytes) && bytes.length > 0 && bytes.length <= 1_048_576, error);
    return Buffer.from(bytes);
}

function readExact(read, leaf, pin) {
    const code = 'R4_COMMON_FILE:' + leaf;
    const raw = privateBytes(read(leaf), code);
    requireThat(isSha(pin) && sha(raw) === pin, code);
    return raw;
}

function getPublicKey(text) {
    const key = crypto.createPublicKey({key: Buffer.from(text, 'base64'), format: 'der', type: 'spki'});
    requireThat(key.asymmetricKeyType === 'ed25519' &&
        key.export({format: 'der', type: 'spki'}).toString('base64') === text, 'R4_COMMON_PUBLIC_KEY');
    return key;
}

function review(bytes, key, role, subjectSha, manifestSha, linkedArb) {
    const packet = decode(bytes, 'R4_COMMON_REVIEW_FORMAT');
    keys(packet, ['body', 'signature'], 'R4_COMMON_REVIEW_PACKET');
    const {body, signature} = packet;
    const fields = ['protocol', 'role', 'decision', 'subjectSha256', 'manifestSha256'];
    keys(body, role === 'RQ' ? [...fields, 'arbSha256'] : fields, 'R4_COMMON_REVIEW_FIELDS');
    requireThat(body.protocol === PROTOCOL && body.role === role && body.decision === 'APPROVED' &&
        body.subjectSha256 === subjectSha && body.manifestSha256 === manifestSha &&
        (role !== 'RQ' || body.arbSha256 === linkedArb), 'R4_COMMON_REVIEW_SCOPE:' + role);
    requireThat(typeof signature === 'string', 'R4_COMMON_SIGNATURE');
    const sig = Buffer.from(signature, 'base64');
    requireThat(sig.length === 64 && sig.toString('base64') === signature &&
        crypto.verify(null, Buffer.from(canonical(body)), key, sig), 'R4_COMMON_SIGNATURE:' + role);
}

function verify({read, trustRaw, trustedTrustSha256, trustedSubjectSha256, trustedCurrentSha256, expectedF06SubjectSha256, expectedRoot}) {
    trustRaw = privateBytes(trustRaw, 'R4_COMMON_TRUST_PIN');
    requireThat(isSha(trustedTrustSha256) && sha(trustRaw) === trustedTrustSha256,
        'R4_COMMON_TRUST_PIN');
    const trust = decode(trustRaw, 'R4_COMMON_TRUST_FORMAT');
    keys(trust, ['protocol', 'arbPublic', 'rqPublic'], 'R4_COMMON_TRUST_FIELDS');
    requireThat(trust.protocol === 'DSG_R4_R11_F06_COMMON_TRUST_V1' &&
        trust.arbPublic !== trust.rqPublic, 'R4_COMMON_DISTINCT_REVIEWERS');
    const arbKey = getPublicKey(trust.arbPublic);
    const rqKey = getPublicKey(trust.rqPublic);
    const subject = decode(readExact(read, 'COMMON-SUBJECT.json', trustedSubjectSha256),
        'R4_COMMON_SUBJECT_FORMAT');
    keys(subject, ['protocol', 'root', 'manifestSha256', 'fileSha256', 'f06SubjectSha256'],
        'R4_COMMON_SUBJECT_FIELDS');
    keys(subject.fileSha256, FILES, 'R4_COMMON_FILE_SET');
    requireThat(subject.protocol === SUBJECT && subject.root === expectedRoot && isSha(expectedF06SubjectSha256) &&
        subject.f06SubjectSha256 === expectedF06SubjectSha256, 'R4_COMMON_OPERATION_SUBJECT');
    requireThat(subject.f06SubjectSha256 !== subject.fileSha256['coordinator.py'], 'R4_COMMON_SUBJECT_COLLISION');

    const currentRaw = readExact(read, 'CURRENT.json', trustedCurrentSha256);
    const current = JSON.parse(currentRaw.toString('utf8'));
    requireThat(current.protocol === COMMON && current.state === 'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS' &&
        current.identityProtocol === 'DSG_PARENT_IDENTITY_FD3_V2' &&
        current.scope === 'VERSIONED_COMMON_GUARDIAN' && current.root === expectedRoot &&
        current.sharedState === expectedRoot + '\\state-v2' &&
        current.manifest === expectedRoot + '\\MANIFEST-R4.json' &&
        canonical(current.participants) === canonical(PARTICIPANTS) &&
        current.newScientificPlanBindingRequired === true && current.processAdoptionAllowed === false &&
        current.recoveryOrAutomaticRetryProvided === false &&
        current.manifestSha256 === subject.manifestSha256 &&
        current.reviewedGuardianSha256 === subject.fileSha256['coordinator.py'], 'R4_COMMON_CURRENT_SCOPE');
    const manifest = JSON.parse(readExact(read, 'MANIFEST-R4.json', subject.manifestSha256).toString('utf8'));
    const expected = ['coordinator.py', 'original-parent-adapter.cjs'];
    requireThat(Array.isArray(manifest) && manifest.length === expected.length &&
        expected.every(name => manifest.some(row => row?.Path === expectedRoot + '\\' + name &&
            typeof row.Hash === 'string' && row.Hash.toLowerCase() === subject.fileSha256[name])),
        'R4_COMMON_MANIFEST_SCOPE');

    const arbFile = 'COMMON-ARB.json', rqFile = 'COMMON-RQ.json';
    const signedArb = privateBytes(read(arbFile), 'R4_COMMON_REVIEW_FORMAT');
    const signedRq = privateBytes(read(rqFile), 'R4_COMMON_REVIEW_FORMAT');
    review(signedArb, arbKey, 'ARB', trustedSubjectSha256, subject.manifestSha256);
    review(signedRq, rqKey, 'RQ', trustedSubjectSha256, subject.manifestSha256, sha(signedArb));
    for (const [file, raw] of [[arbFile, signedArb], [rqFile, signedRq]]) {
        const receipt = current.reviews?.[file];
        requireThat(receipt?.path === expectedRoot + '\\' + file && receipt.sha256 === sha(raw) &&
            receipt.result === 'APPROVED', 'R4_COMMON_CURRENT_RECEIPT:' + file);
    }
    const files = new Map(FILES.map(name => [name, readExact(read, name, subject.fileSha256[name])]));
    return Object.freeze({
        fileCount: files.size,
        readVerifiedFile(name) {
            requireThat(files.has(name), 'R4_COMMON_UNVERIFIED_FILE');
            return Buffer.from(files.get(name));
        },
        currentSha256: sha(currentRaw),
        subjectSha256: trustedSubjectSha256,
        coordinatorSha256: subject.fileSha256['coordinator.py'],
        f06SubjectSha256: subject.f06SubjectSha256,
    });
}

module.exports = {verify};

