'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const workspace = path.dirname(__dirname);
const commonRoot = path.join(workspace, 'BKL046-051-R4-Descrittori-Generazioni-20261209', 'finali');
const subjectRoot = path.join(workspace, 'BKL046-051-F06-Durata-Generazioni-20261209', 'finali');
const root = String.raw`K:\DigitalStarGate\pixinsight-coordination-20261114-r1`;
const state = root + '\\state-v2';
const SHA = /^[a-f0-9]{64}$/;
const F06 = 'e40556b696ef2297413902544d9bb075e8a429459fc1e714dee1ab16808061e9';
const COMMON = '62524540b357e39bae11913c365d8185a19237190d0e4c96b7a5721f52b3e259';
const sha = data => crypto.createHash('sha256').update(data).digest('hex');

function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object') {
        return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    }
    return JSON.stringify(value);
}

const encode = value => Buffer.from(canonical(value));

function exact(leaf, pin) {
    const st = fs.lstatSync(leaf);
    assert(st.isFile() && st.nlink === 1 && st.size > 0 && st.size <= 1_048_576,
        'R4_GENERATION_CATALOGUE_FILE_TYPE');
    const data = fs.readFileSync(leaf);
    assert(data.length === st.size && SHA.test(pin) && sha(data) === pin, 'R4_GENERATION_CATALOGUE_FILE_PIN');
    return data;
}

function external(data, pin) {
    assert(Buffer.isBuffer(data) && data.length > 0 && data.length <= 1_048_576,
        'R4_GENERATION_CATALOGUE_EXTERNAL_BYTES');
    assert(typeof pin === 'string' && SHA.test(pin) && sha(data) === pin, 'R4_GENERATION_CATALOGUE_EXTERNAL_PIN');
    return Buffer.from(data);
}

function decode(raw) {
    const data = JSON.parse(raw);
    assert(encode(data).equals(raw), 'R4_GENERATION_CATALOGUE_CANONICAL_JSON');
    return data;
}

function verifier() {
    const leaf = path.join(commonRoot, 'pacchetto', 'binding-comune.cjs');
    const raw = exact(leaf, 'b59b0b616c2885ca3112ecff0fb15cae6ca0e0ecab50f8ae561559007f710e3d');
    const compiled = {exports: {}};
    vm.compileFunction(raw.toString('utf8'), ['require','module'], {filename: leaf})(name => {
        assert.equal(name, 'node:crypto', 'R4_GENERATION_CATALOGUE_VERIFIER_IMPORT');
        return crypto;
    }, compiled);
    return compiled.exports.verify;
}

function reviewScope({f06Raw, subjectRaw, trustedCommonSubjectSha256, trustedF06SubjectSha256}) {
    const frozenCommon = decode(exact(path.join(subjectRoot, 'COMMON-SUBJECT.riallineato.json'), COMMON));
    const frozenF06 = decode(exact(path.join(subjectRoot, 'review-subject.json'), F06));
    const commonBytes = external(subjectRaw, trustedCommonSubjectSha256);
    const subject = decode(commonBytes);
    const f06 = decode(external(f06Raw, trustedF06SubjectSha256));
    const {sourcesManifestSha256, bootstrapManifestSha256} = f06.bootstrapBinding;
    for (const [field, value] of Object.entries({sourcesManifestSha256, bootstrapManifestSha256})) {
        assert(typeof value === 'string' && SHA.test(value) && value !== frozenF06.bootstrapBinding[field],
            'R4_REFROZEN_BOOTSTRAP_MANIFESTS');
    }
    assert.deepEqual(f06, {...frozenF06, bootstrapBinding: {...frozenF06.bootstrapBinding,
        sourcesManifestSha256, bootstrapManifestSha256}}, 'R4_REFROZEN_F06_SCOPE');
    assert.deepEqual(subject, {...frozenCommon, f06SubjectSha256: trustedF06SubjectSha256},
        'R4_REFROZEN_COMMON_SCOPE');
    return {subject, commonBytes};
}

function assemble({trustRaw, trustedTrustSha256, trustedCommonSubjectSha256, trustedF06SubjectSha256,
    f06Raw, subjectRaw, arbRaw, rqRaw, observationRaw, trustedObservationSha256, installerSha256}) {
    const {subject, commonBytes} = reviewScope({f06Raw, subjectRaw,
        trustedCommonSubjectSha256, trustedF06SubjectSha256});
    const trust = external(trustRaw, trustedTrustSha256);
    const observation = decode(external(observationRaw, trustedObservationSha256));
    assert.deepEqual(Object.keys(observation).sort(), ['archive','host','nextActive','nextChain','nextHeld','nextLock',
        'nextReadonly','previousActive','previousChain','previousHeld','previousLock','previousReadonly','protocol',
        'root','selectorId','selectorSha256','state'], 'R4_GENERATION_CATALOGUE_OBSERVATION_SCHEMA');
    assert(observation.protocol === 'DSG_R4_GENERATION_HELD_OBSERVATION_V1' &&
        observation.host === 'DSG-SHARED' && observation.root === root && observation.state === state &&
        observation.previousHeld === true && observation.nextHeld === true &&
        observation.previousReadonly === true && observation.nextReadonly === true &&
        observation.previousActive === false && observation.nextActive === false,
    'R4_GENERATION_CATALOGUE_OBSERVATION_SCOPE');

    const historical = JSON.parse(exact(path.join(workspace, 'BKL046-051-Common-F06-Custody-Rebind-20261209',
        'riscontro-identita.json'), 'a7075cb1c11b24ac60681ed0e6251eaf50f5d74f03d1eb208db5329296010dd7')).observed;
    assert.deepEqual(observation.previousChain, historical.stateIds, 'R4_GENERATION_CATALOGUE_PREVIOUS_CHAIN');
    assert.deepEqual(observation.previousLock, historical.lockId, 'R4_GENERATION_CATALOGUE_PREVIOUS_LOCK');
    assert.deepEqual(observation.archive, historical.archiveId, 'R4_GENERATION_CATALOGUE_ARCHIVE');

    const draft = decode(exact(path.join(commonRoot, 'CURRENT.proposto.json'),
        '0831ea05980dd616236fce258a7869189d7848c1760d7b3bc06048a0f919b228'));
    assert(draft.state === 'DRAFT_UNATTESTED_COMMON_COORDINATION' && draft.archiveObserver === null &&
        Object.keys(draft.reviews).length === 0, 'R4_GENERATION_CATALOGUE_DRAFT');

    const reviews = new Map([['COMMON-ARB.json', arbRaw], ['COMMON-RQ.json', rqRaw]]);
    const reviewFields = {};
    for (const [name, raw] of reviews) {
        assert(Buffer.isBuffer(raw) && raw.length > 0 && raw.length <= 65536, 'R4_GENERATION_CATALOGUE_REVIEW_BYTES');
        const captured = Buffer.from(raw);
        reviews.set(name, captured);
        reviewFields[name] = {path: root + '\\' + name, sha256: sha(captured), result: 'APPROVED'};
    }
    const selectorRaw = encode({old: observation.previousLock, new: observation.nextLock});
    assert.equal(sha(selectorRaw), observation.selectorSha256, 'R4_GENERATION_CATALOGUE_SELECTOR_BYTES');
    const currentRaw = encode({...draft, state: 'COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS',
        reviews: reviewFields, archiveObserver: {protocol: 'DSG_R4_ARCHIVE_OBSERVER_V1',
            stateIds: observation.nextChain, lockId: observation.nextLock, archiveId: observation.archive}});
    const bytes = new Map([...reviews, ['CURRENT.json', currentRaw], ['COMMON-SUBJECT.json', commonBytes],
        ['MANIFEST-R4.json', exact(path.join(commonRoot, 'MANIFEST-R4.proposto.json'), subject.manifestSha256)]]);
    for (const [name, hash] of Object.entries(subject.fileSha256)) {
        assert(/^(?:f06-release-v1\/)?[A-Za-z0-9][A-Za-z0-9_.-]*$/.test(name),
            'R4_GENERATION_CATALOGUE_MEMBER_PATH');
        bytes.set(name, exact(path.join(commonRoot, 'pacchetto', name), hash));
    }
    const verified = verifier()({read: leaf => bytes.get(leaf), trustRaw: trust,
        trustedTrustSha256, trustedSubjectSha256: trustedCommonSubjectSha256, trustedCurrentSha256: sha(currentRaw),
        expectedF06SubjectSha256: trustedF06SubjectSha256, expectedRoot: root});
    const machinePolicy = encode({protocol: 'DSG_R4_GENERATION_IDENTITY_V1',
        next: {protocol: 'DSG_R4_REGISTRY_IDENTITY_V1', statePath: state, stateChain: observation.nextChain,
            lock: observation.nextLock, currentSha256: verified.currentSha256},
        previousChain: observation.previousChain, previousLock: observation.previousLock,
        selectorId: observation.selectorId, selectorSha256: observation.selectorSha256});
    bytes.set('GENERATION.json', selectorRaw);
    bytes.set('HKLM:RegistryIdentity', machinePolicy);
    const baseline = JSON.parse(exact(path.join(workspace, 'BKL046-051-R4-Baseline-Installazione-20261209',
        'riscontro.json'), '4b465cf1b043a1daf8a9032480d5795e11fbe7de1128578c7130a93841fac403'));
    const delayed = ['original-parent-adapter.cjs','coordinator.py','MANIFEST-R4.json',
        'GENERATION.json','HKLM:RegistryIdentity','CURRENT.json'];
    const order = [...bytes.keys()].filter(name => !delayed.includes(name)).sort().concat(delayed);
    const steps = order.map(id => ({id, before: baseline.previousFiles[id]?.sha256 ?? null, after: sha(bytes.get(id))}));
    const catalogue = {bytes, steps, common: {commonSubjectSha256: verified.subjectSha256,
        currentSha256: verified.currentSha256}};
    const modulePath = path.join(workspace, 'BKL046-051-R4-Mandato-Generazioni-20261209', 'mandato.cjs');
    exact(modulePath, 'd3f73dc8c330a879c9aee10670d819cbeb4714de23830353cd9cc45aca334bc9');
    const {buildIntent, intentSha256} = require(modulePath);
    const intent = buildIntent(catalogue, installerSha256);
    return {catalogue, intent, summary: {f06SubjectSha256: trustedF06SubjectSha256,
        commonSubjectSha256: trustedCommonSubjectSha256,
        currentSha256: verified.currentSha256, registryIdentitySha256: sha(machinePolicy), intentSha256: intentSha256(intent),
        filesVerified: verified.fileCount, phases: steps.length, authorizesDeployment: false, admissionRequested: false}};
}

module.exports = {assemble, canonical, reviewScope};
