'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {compileFunction} = require('node:vm');

const SUBJECT = '6907e92810b69e55e7306e6ea8a854054600da480ef4d733a33e4a7efe718921';
const ENTRY = 'f1b81a2bb1f3c56f92e378b662db79dcbc2fbea5d77e406428c4f8f93224cd1f';
const ARCHIVE = 'fed451da98f768b5492b215605bc1c33e1ef1d9c4013a5b3a0290d86b455f93f';
const scope = 'BKL046_IGAPS_COMPLETE_VM_LAUNCHER';
const operation = 'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001';
const r4 = '61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150';
const kit = 'cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9';
const host = 'DSG-SHARED';
const reservation = 'ea2a08ea-c95c-44d3-b961-52aa8bf1b9d1';
const now = 1760000000000;
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const encode = value => Buffer.from(JSON.stringify(value));

function openCandidate(base) {
    const entry = path.join(base, 'candidate_entry.cjs');
    const raw = fs.readFileSync(entry);
    assert.equal(hash(raw), ENTRY);
    const slot = {exports: {}};
    compileFunction(raw.toString('utf8'), ['require', 'module', 'exports'], {filename: entry})(
        require, slot, slot.exports);
    return slot.exports.openCandidate(base, SUBJECT);
}

function authentication(base, requestId) {
    const roles = ['arb', 'rq', 'deployment', 'enrollment', 'supervisor'];
    const keys = Object.fromEntries(roles.map(role => [role, crypto.generateKeyPairSync('ed25519')]));
    const publicKeys = Object.fromEntries(roles.map(role =>
        [role, keys[role].publicKey.export({type: 'spki', format: 'der'}).toString('base64')]));
    const record = (role, schema, fields = {}) => {
        const body = encode({schema, scope, operation, subjectSha256: SUBJECT, decision: 'APPROVED', ...fields});
        return encode({bodyBase64: body.toString('base64'),
            signature: crypto.sign(null, body, keys[role].privateKey).toString('base64')});
    };
    const expected = {host, subjectSha256: SUBJECT, root: path.join(base, 'output'), kit: path.join(base, 'kit')};
    const trust = encode({schema: 'BKL046_IGAPS_COMPLETE_ROLE_TRUST_V1', scope,
        subjectSha256: SUBJECT, keys: publicKeys});
    const arb = record('arb', 'BKL046_IGAPS_ARB_APPROVAL_V1');
    const rq = record('rq', 'BKL046_IGAPS_RQ_APPROVAL_V1', {arbSha256: hash(arb)});
    const deployment = record('deployment', 'BKL046_IGAPS_DEPLOYMENT_APPROVAL_V1', {
        ...expected, arbSha256: hash(arb), rqSha256: hash(rq), r4ManifestSha256: r4, inputManifestSha256: kit,
    });
    const enrollment = record('enrollment', 'BKL046_IGAPS_ENROLLMENT_V1', {host, requestId,
        supervisorPublic: publicKeys.supervisor, issuedMs: now - 1000, expiresMs: now + 1000,
        deploymentSha256: hash(deployment)});
    const records = {trust, arb, rq, deployment, enrollment};
    const pins = Object.fromEntries(Object.entries(records).map(([role, raw]) => [role, hash(raw)]));
    return {records, pins, expected, signer: keys.supervisor.privateKey};
}

async function exercise(candidate, data, roots, label) {
    const requestId = crypto.randomUUID();
    const base = fs.mkdtempSync(path.join(fs.realpathSync.native(os.tmpdir()), 'igaps-v7-fixture-'));
    const claimsRoot = path.join(base, 'claims');
    const ticketRoot = path.join(base, 'ticket');
    fs.mkdirSync(claimsRoot);
    fs.mkdirSync(ticketRoot);
    const authorization = authentication(base, requestId);
    const archivePath = path.join(base, 'fixture.zip');
    fs.writeFileSync(archivePath, data, {flag: 'wx'});
    const context = encode({fixture: requestId});
    const envelopeBody = Buffer.from('mock native terminal');
    const numericAccepted = label !== 'numerical-rejection';
    const numeric = {requestId, reservation, schema: 'BKL046_IGAPS_POSTEXIT_EVIDENCE_V1',
        numericAccepted, failedPhases: Number(!numericAccepted), images: 2660, comparisons: 3990,
        releaseAuthorized: false, archiveSha256: ARCHIVE, contextSha256: hash(context),
        envelopeSha256: hash(envelopeBody)};
    const artifacts = {'postexit-context.json': context, 'postexit-proof.json': encode(numeric),
        'postexit-envelope.json': encode({bodyBase64: envelopeBody.toString('base64')})};
    for (const [file, raw] of Object.entries(artifacts)) fs.writeFileSync(path.join(base, file), raw, {flag: 'wx'});
    const evidence = Object.fromEntries(Object.entries(artifacts).map(([name, raw]) => [name, hash(raw)]));

    const {createPublisher, createRejectionPublisher} = candidate.load('publish_archive.cjs');
    const publisher = createPublisher(roots);
    const rejectionPublisher = createRejectionPublisher(roots);
    const calls = [];
    const originalParent = {pid: 31, creationFiletime: '134420010000000000'};
    const owned = {child: {pid: originalParent.pid, exitCode: null, signalCode: null},
        identity: {...originalParent, status: 'ORIGINAL_BOUND', callerPid: process.pid},
        async release() {
            calls.push('release');
            assert.equal(owned.child.exitCode, 0);
            if (label === 'normal') return {status: 'LEASE_RELEASED'};
            throw new Error('test-only dropped acknowledgement');
        }};
    const handles = {
        authorization, claimsRoot, ticketRoot, clock: () => now,
        python: 'fixture-only', startScientificParent() { throw new Error('Real parent is prohibited'); },
        async startOriginal() {
            calls.push('admit');
            return owned;
        },
        async readRegistry(ack) {
            assert.equal(ack, owned.identity);
            return {operation, reservation, commonR4ManifestSha256: r4, originalParent,
                operatorPid: process.pid, guardianPid: 12, activeSha256: 'a'.repeat(64), originalSha256: 'b'.repeat(64)};
        },
        async observeNative(grant, current) {
            assert.equal(current, owned);
            return {root: authorization.expected.root, kit: authorization.expected.kit,
                config: {binding: {operation, requestId, reservation, subjectSha256: SUBJECT,
                    admissionBindingSha256: grant.bindingSha256, commonR4ManifestSha256: r4,
                    inputManifestSha256: kit, nativePeer: {pid: 32, creationFiletime: '134420010000000001'}}}};
        },
        async verifyPostExit({ticket}) {
            const raw = fs.readFileSync(path.join(ticketRoot, 'ticket.json'));
            assert.equal(hash(raw), ticket.ticketSha256);
            const packet = JSON.parse(raw);
            assert(crypto.verify(null, encode(packet.body), crypto.createPublicKey(authorization.signer),
                Buffer.from(packet.signature, 'base64')));
            assert.equal(fs.statSync(path.join(ticketRoot, 'ticket.ready')).size, 0);
            return {requestId, reservation, numeric, archivePath, evidence, originalParent,
                authenticatedNativeExit: true, failurePresent: false};
        },
        async publishArchive(value) {
            calls.push('archive');
            return publisher(value);
        },
        async publishRejection(value) {
            calls.push('rejection');
            return rejectionPublisher(value);
        },
        async finishOriginal(child, stored) {
            assert(child === owned && stored.copiesVerified === 2);
            calls.push('finish');
            child.child.exitCode = 0;
        },
        async readReleased(expected) {
            calls.push('readback');
            assert.equal(expected.parentPid, originalParent.pid);
            assert.equal(expected.reservation, reservation);
            if (label === 'missing-durable') throw new Error('test-only missing record');
            return {operation, reservation, parentExitCode: 0, releaseSha256: 'c'.repeat(64), generation: 'd'.repeat(64)};
        },
        async onRetained({error}) {
            calls.push('retained');
            assert.equal(error.code, 'IGAPS_EVIDENCE_NUMERIC_REJECTED');
        },
    };
    const {run} = candidate.load('launcher.cjs');
    if (label === 'numerical-rejection') {
        await assert.rejects(run(handles), {code: 'IGAPS_EVIDENCE_NUMERIC_REJECTED'});
        assert.deepEqual(calls, ['admit', 'rejection', 'retained']);
    } else {
        if (label === 'missing-durable') {
            await assert.rejects(run(handles), {code: 'IGAPS_RELEASE_UNVERIFIED'});
        } else {
            const result = await run(handles);
            assert.equal(result.released, true);
            assert.equal(result.releaseAcknowledgementVerified, label === 'normal');
        }
        assert.deepEqual(calls, ['admit', 'archive', 'finish', 'release', 'readback']);
    }
    const before = [...calls];
    await assert.rejects(run(handles), /IGAPS_AUTHORITY_ENROLLMENT_ALREADY_USED/);
    assert.deepEqual(calls, before);
    return {scenario: label, calls, replayRejected: true};
}

async function main() {
    assert.equal(process.env.COMPUTERNAME?.toUpperCase(), host);
    const root = path.resolve(__dirname, '../BKL046-IGAPS-v7-Rilettura-Rilascio-20261210');
    const candidate = openCandidate(path.join(root, 'build-a'));
    const data = fs.readFileSync(path.join(root, 'candidata-igaps-v7.zip'));
    assert.equal(hash(data), ARCHIVE);
    const roots = [
        ['H_PHYSICAL', 'U:\\coordinatore-r4-bkl046'],
        ['K_HOSTED_VM', 'O:\\'],
    ].map(([role, base]) => {
        const folder = fs.mkdtempSync(path.join(base, 'igaps-v7-collaudo-'));
        return {role, path: folder, resolved: fs.realpathSync.native(folder)};
    });
    const results = [];
    for (const scenario of ['normal', 'lost-ack', 'missing-durable', 'numerical-rejection']) {
        results.push(await exercise(candidate, data, roots, scenario));
    }
    console.log(JSON.stringify({schema: 'BKL046_IGAPS_V7_LAUNCHER_FIXTURE_V1', subjectSha256: SUBJECT,
        results, distinctArchiveVolumes: true, liveAdmission: false, nativeExecutions: 0,
        scientificClosures: 0}, null, 2));
}

main().catch(error => { console.error(error); process.exitCode = 1; });
