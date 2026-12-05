'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {verify, canonical, scope, roles} = require('./verifica.cjs');

const [candidateDir, materialPath] = process.argv.slice(2);
const sha = value => crypto.createHash('sha256').update(value).digest('hex');
const encode = value => Buffer.from(canonical(value));
const happy = Object.fromEntries(Object.values(roles).map(key => [
    key, crypto.generateKeyPairSync('ed25519').publicKey.export({format: 'der', type: 'spki'}).toString('base64'),
]));
happy.protocol = 'DSG_BKL051_F06_TRUST_V2';
const nowMs = 1796400000000;
const base = {
    protocol: 'DSG_BKL051_F06_TRUST_ATTESTATION_V1', ...scope, trustSha256: sha(encode(happy)),
    notBeforeMs: nowMs - 100, expiresAtMs: nowMs + 100,
    roleBindings: Object.fromEntries(Object.entries(roles).map(([role, key]) => [
        role, {principal: 'fixture:' + role.toLowerCase(), spkiSha256: sha(Buffer.from(happy[key], 'base64'))},
    ])),
};
const args = (statement = base, trust = happy) => {
    const raw = Buffer.isBuffer(statement) ? statement : encode(statement);
    return {candidateDir, materialPath, attestationRaw: raw, trustRaw: Buffer.isBuffer(trust) ? trust : encode(trust),
            authenticatedAttestationSha256: sha(raw), nowMs};
};
const baseline = args();
const outcomes = [];
function passes(name, input) {
    const receipt = verify(input);
    assert.deepEqual(receipt.boundRoles, Object.keys(roles));
    assert.equal(receipt.status, 'VERIFIED_INPUT_FOR_NEW_FREEZE');
    assert.equal(receipt.reviewOrGrantIssued, false);
    assert.equal(receipt.admissionRequested, false);
    outcomes.push({name, passed: true});
}
function rejects(name, input, pattern) {
    assert.throws(() => verify(input), pattern);
    outcomes.push({name, passed: true});
}
passes('attested_four_distinct_roles', baseline);
passes('low_interval_boundary_inclusive', {...baseline, nowMs: base.notBeforeMs});
rejects('missing_authenticated_pin', {...baseline, authenticatedAttestationSha256: undefined}, /EXTERNAL_PIN/);
rejects('substitute_attestation_with_old_pin', {...baseline, attestationRaw: encode({...base, expiresAtMs: nowMs + 200})}, /EXTERNAL_PIN/);
rejects('noncanonical_attestation', args(Buffer.from(JSON.stringify(base, null, 2))), /CANONICAL/);
const rawWithDuplicateKey = Buffer.from('{"protocol":"DSG_BKL051_F06_TRUST_ATTESTATION_V1",' + encode(base).toString().slice(1));
rejects('duplicate_attributed_fields', args(rawWithDuplicateKey), /CANONICAL/);
rejects('not_yet_valid', {...baseline, nowMs: base.notBeforeMs - 1}, /TIME/);
rejects('expiration_excluded', {...baseline, nowMs: base.expiresAtMs}, /TIME/);
rejects('wrong_operation', args({...base, operationRef: 'a'.repeat(32)}), /SCOPE/);
rejects('wrong_material', args({...base, materialSha256: 'b'.repeat(64)}), /SCOPE/);
rejects('wrong_baseline', args({...base, reviewBaselineSha256: 'c'.repeat(64)}), /SCOPE/);
rejects('wrong_archive', args({...base, candidateArchiveSha256: 'd'.repeat(64)}), /SCOPE/);
rejects('older_m51_subject', args({...base, reviewBaselineSha256: '713f174ba03cd23ba82a781fb5043845bf4509137a5740e3f24865fe862f8b9b'}), /SCOPE/);
rejects('pre_loader_fix_subject', args({...base, reviewBaselineSha256: 'a37d298581f9b01742dbcd97e047b44cda43371f1f42ad5af86cd4ab966bf899'}), /SCOPE/);
rejects('pre_loader_fix_archive', args({...base, candidateArchiveSha256: '284f0c871892e4be320ccd5b0ef90e1407d7ba30bbeeda6b22f6635849ea39d9'}), /SCOPE/);
rejects('actual_wrong_material_file', {...baseline, materialPath: path.join(candidateDir, 'review-subject.json')}, /CANDIDATE_PIN/);
const alteredTrust = {...happy, ownerPublic: happy.arbPublic};
rejects('changed_trust_bytes', args(base, alteredTrust), /TRUST_PIN/);
rejects('duplicate_role_keys_even_if_attested', args({...base, trustSha256: sha(encode(alteredTrust))}, alteredTrust),
        /F06_AUTHORITY_TRUST_ROLES/);
const wrongType = {...happy, ownerPublic: crypto.generateKeyPairSync('x25519').publicKey
    .export({format: 'der', type: 'spki'}).toString('base64')};
rejects('wrong_key_algorithm_even_if_attested', args({...base, trustSha256: sha(encode(wrongType))}, wrongType),
        /F06_AUTHORITY_PUBLIC_KEY/);
const sentinel = fs.readFileSync(path.join(candidateDir, 'review-only.invalid.json'));
rejects('exact_offline_sentinel_even_if_attested', args({...base, trustSha256: sha(sentinel)}, sentinel),
        /F06_AUTHORITY_FIELDS/);
const swapped = {...base.roleBindings, ARB: base.roleBindings.RQ, RQ: base.roleBindings.ARB};
rejects('role_fingerprint_swap', args({...base, roleBindings: swapped}), /ROLE_BINDING:ARB/);
const sameReviewer = {...base.roleBindings, RQ: {...base.roleBindings.RQ, principal: base.roleBindings.ARB.principal}};
rejects('same_reviewer_with_two_keys', args({...base, roleBindings: sameReviewer}), /REVIEW_INDEPENDENCE/);
console.log(JSON.stringify({
    schema: 'BKL051_F06_TRUST_ATTESTATION_FIXTURE_V1',
    ...scope, cases: outcomes, trustKeysPersisted: false, productionInputs: false,
    reviewOrGrantIssued: false, admissionRequested: false, pixInsightStarted: false,
}, null, 2));

