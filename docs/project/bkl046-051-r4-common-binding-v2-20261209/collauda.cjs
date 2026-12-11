'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {verify} = require('./binding-comune.cjs');
const candidate = process.argv[2];
const patch = process.argv[3];
const root = String.raw`C:\ISOLATED_R4_COMMON_FIXTURE`;
const f06Subject = 'a'.repeat(64);
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function canonical(v) {
    if (Array.isArray(v)) return '[' + v.map(canonical).join(',') + ']';
    if (v !== null && typeof v === 'object') {
        return '{' + Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + canonical(v[k])).join(',') + '}';
    }
    return JSON.stringify(v);
}
const encode = value => Buffer.from(canonical(value));
const packageManifest = JSON.parse(fs.readFileSync(path.join(candidate, 'manifest.json')));
const base = new Map(packageManifest.files.map(row => {
    const bytes = fs.readFileSync(path.join(candidate, 'pacchetto', row.path));
    assert.equal(sha(bytes), row.sha256, row.path);
    return [row.path, bytes];
}));
const correction = JSON.parse(fs.readFileSync(path.join(patch, 'riscontro.json')));
for (const [file, pin] of [['coordinator-wire.py', correction.wireSha256], ['guarded-entry.py', correction.guardedEntrySha256]]) {
    const raw = fs.readFileSync(path.join(patch, 'f06-release-v1', file));
    assert.equal(sha(raw), pin, file);
    base.set('f06-release-v1/' + file, raw);
}
const arb = crypto.generateKeyPairSync('ed25519'), rq = crypto.generateKeyPairSync('ed25519');
const publicOf = key => key.publicKey.export({format: 'der', type: 'spki'}).toString('base64');
const trustModel = {protocol: 'DSG_R4_R11_F06_COMMON_TRUST_V1', arbPublic: publicOf(arb), rqPublic: publicOf(rq)};
const packet = (body,key) => encode({body, signature: crypto.sign(null, encode(body), key.privateKey).toString('base64')});
const hashRows = Object.fromEntries([...base].map(([name, bytes]) => [name, sha(bytes)]));
const manifest = ['coordinator.py', 'original-parent-adapter.cjs']
    .map(name => ({Path: root + '\\' + name, Hash: hashRows[name]}));
const manifestSha = sha(encode(manifest));
const signedSubject = {protocol: 'DSG_R4_R11_F06_COMMON_BINDING_SUBJECT_V1',
    root, manifestSha256: manifestSha, fileSha256: hashRows, f06SubjectSha256: f06Subject};
const subjectSha = sha(encode(signedSubject));
const reviewBase = {protocol: 'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1',
    subjectSha256: subjectSha, manifestSha256: manifestSha, decision: 'APPROVED'};
const arbRaw = packet({...reviewBase, role: 'ARB'}, arb);
const rqRaw = packet({...reviewBase, role: 'RQ', arbSha256: sha(arbRaw)}, rq);
const current = {
    protocol: 'DSG_PI_COMMON_COORDINATION_R4', state: 'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS',
    scope: 'VERSIONED_COMMON_GUARDIAN', identityProtocol: 'DSG_PARENT_IDENTITY_FD3_V2',
    root, sharedState: root + '\\state', manifest: root + '\\MANIFEST-R4.json',
    manifestSha256: manifestSha, reviewedGuardianSha256: hashRows['coordinator.py'],
    participants: ['BKL-046', 'BKL-049', 'BKL-051'],
    newScientificPlanBindingRequired: true, processAdoptionAllowed: false,
    recoveryOrAutomaticRetryProvided: false,
    reviews: Object.fromEntries([['COMMON-ARB.json', arbRaw], ['COMMON-RQ.json', rqRaw]]
        .map(([name, raw]) => [name, {path: root + '\\' + name, sha256: sha(raw), result: 'APPROVED'}])),
};
const fullyPinned = new Map([...base, ['COMMON-SUBJECT.json', encode(signedSubject)], ['MANIFEST-R4.json', encode(manifest)],
    ['CURRENT.json', encode(current)], ['COMMON-ARB.json', arbRaw], ['COMMON-RQ.json', rqRaw]]);

function checking(files, updates = {}) {
    return verify({read: leaf => files.get(leaf), trustedSubjectSha256: subjectSha,
        trustRaw: encode(trustModel), trustedTrustSha256: sha(encode(trustModel)),
        trustedCurrentSha256: sha(fullyPinned.get('CURRENT.json')),
        expectedF06SubjectSha256: f06Subject, expectedRoot: root, ...updates});
}
function changed(leaf, bytes) {
    return new Map([...fullyPinned, [leaf, bytes]]);
}
const clean = checking(fullyPinned);
assert.equal(clean.fileCount, 11);
assert.equal(clean.coordinatorSha256, hashRows['coordinator.py']);
assert.equal(clean.f06SubjectSha256, f06Subject);
assert.notEqual(clean.coordinatorSha256, clean.f06SubjectSha256);
const cases = { valid: '11 pins, exact split between binary and F06 subject' };
function reject(name, run, error) {
    assert.throws(run, {message: error});
    cases[name] = error;
}
const oldCurrent = encode({...current, reviewedGuardianSha256: f06Subject});
reject('current-unpinned', () => checking(changed('CURRENT.json', oldCurrent)), 'R4_COMMON_FILE:CURRENT.json');
reject('conflated-subject-in-current', () => checking(changed('CURRENT.json', oldCurrent),
    {trustedCurrentSha256: sha(oldCurrent)}), 'R4_COMMON_CURRENT_SCOPE');
reject('old-f06-subject', () => checking(fullyPinned, {expectedF06SubjectSha256: 'b'.repeat(64)}),
    'R4_COMMON_OPERATION_SUBJECT');
reject('root-state-mismatch', () => {
    const alien = encode({...current, sharedState: root + '\\other-state'});
    checking(changed('CURRENT.json', alien), {trustedCurrentSha256: sha(alien)});
}, 'R4_COMMON_CURRENT_SCOPE');
reject('tampered-wire', () => checking(changed('f06-release-v1/coordinator-wire.py', Buffer.from('altered'))),
    'R4_COMMON_FILE:f06-release-v1/coordinator-wire.py');
reject('tampered-manifest', () => checking(changed('MANIFEST-R4.json', Buffer.from('[]'))), 'R4_COMMON_FILE:MANIFEST-R4.json');
reject('untrusted-review-key', () => checking(changed('COMMON-RQ.json', packet({...reviewBase, role: 'RQ',
    arbSha256: sha(arbRaw)}, arb))), 'R4_COMMON_SIGNATURE:RQ');
reject('missing-arb-link', () => checking(changed('COMMON-RQ.json', packet({...reviewBase, role: 'RQ',
    arbSha256: '0'.repeat(64)}, rq))), 'R4_COMMON_REVIEW_SCOPE:RQ');
reject('duplicate-keys', () => checking(changed('COMMON-ARB.json',
    Buffer.from(arbRaw.toString().replace('"body":', '"body":null,"body":')))), 'R4_COMMON_REVIEW_FORMAT');
reject('unpinned-trust', () => checking(fullyPinned, {trustedTrustSha256: '0'.repeat(64)}), 'R4_COMMON_TRUST_PIN');
const sameIdentity = encode({...trustModel, rqPublic: trustModel.arbPublic});
reject('same-reviewer-keys', () => checking(fullyPinned, {trustRaw: sameIdentity, trustedTrustSha256: sha(sameIdentity)}),
    'R4_COMMON_DISTINCT_REVIEWERS');

const collision = hashRows['coordinator.py'];
const collisionRaw = encode({...signedSubject, f06SubjectSha256: collision});
const collisionSha = sha(collisionRaw);
const collisionArb = packet({...reviewBase, subjectSha256: collisionSha, role: 'ARB'}, arb);
const collisionRq = packet({...reviewBase, subjectSha256: collisionSha, role: 'RQ', arbSha256: sha(collisionArb)}, rq);
const collisionCurrent = encode({...current, reviews: {
    'COMMON-ARB.json': {...current.reviews['COMMON-ARB.json'], sha256: sha(collisionArb)},
    'COMMON-RQ.json': {...current.reviews['COMMON-RQ.json'], sha256: sha(collisionRq)},
}});
const coherentCollision = new Map([...fullyPinned, ['COMMON-SUBJECT.json', collisionRaw],
    ['COMMON-ARB.json', collisionArb], ['COMMON-RQ.json', collisionRq], ['CURRENT.json', collisionCurrent]]);
reject('identical-subjects-with-valid-signatures', () => checking(coherentCollision, {
    trustedSubjectSha256: collisionSha, expectedF06SubjectSha256: collision,
    trustedCurrentSha256: sha(collisionCurrent),
}), 'R4_COMMON_SUBJECT_COLLISION');
const malformedSet = {...signedSubject, fileSha256: {...hashRows}};
delete malformedSet.fileSha256['coordinator.py'];
delete malformedSet.fileSha256['f06-release-v1/authority.cjs'];
malformedSet.fileSha256['coordinator.py,f06-release-v1/authority.cjs'] = hashRows['coordinator.py'];
const malformedRaw = encode(malformedSet);
reject('joined-file-keys', () => checking(changed('COMMON-SUBJECT.json', malformedRaw),
    {trustedSubjectSha256: sha(malformedRaw)}), 'R4_COMMON_FILE_SET');
reject('unverified-file-read', () => clean.readVerifiedFile('state/active.json'), 'R4_COMMON_UNVERIFIED_FILE');
const sourceBytes = Buffer.from(base.get('coordinator.py'));
const privateBytes = checking(changed('coordinator.py', sourceBytes));
sourceBytes.fill(0);
privateBytes.readVerifiedFile('coordinator.py').fill(0);
assert.equal(sha(privateBytes.readVerifiedFile('coordinator.py')), hashRows['coordinator.py']);
cases.custody = 'returned buffers and backing input cannot alter verified bytes';

console.log(JSON.stringify({cases, sourceFiles: hashRows, fixtureReviewKeys: true,
    productionBindingInstalled: false, usesCanonicalState: false, nativeAdmissionRequested: false, pixInsightStarted: false}));

