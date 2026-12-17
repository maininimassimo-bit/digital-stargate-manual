'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');
const vm = require('node:vm');
const { verifyJob } = require('../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/verifica-richiesta.cjs');
const {issuer,bindJobConsumption}=require('./mandato.cjs');
const {verifyChain}=require('../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs');

const reference = path.resolve(__dirname, '../BKL046-MARS-DECam-Sessione-V4-Integrata-20261210/collauda.cjs');
const hash = raw => createHash('sha256').update(raw).digest('hex');
const raw = fs.readFileSync(reference);
assert.equal(hash(raw), '4dbeeddf13ba1fce12b42e6007fc30ac7d7bfbe34a9287c3ed437eba247519f5');
const end = raw.indexOf("const {bindCustodiedSigner}");
assert(end > 0);
const work = path.normalize(fs.mkdtempSync('O:/decam-scm-job-contract-'));
const make = vm.runInThisContext('(function(require,__dirname){' + raw.subarray(0, end).toString('utf8') +
    '\nreturn {fixture,signer,program,workspace};})', { filename: reference });
const node = 'C:/Program Files/DSG-MARS-v12-Signer/node.exe';
const installedRoot = path.resolve(process.argv[3]);
const {inspectObserverFiles} = require(path.join(installedRoot,
    'BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/collega.cjs'));
const revised = raw.subarray(0,end).toString('utf8');
const locator = 'h(inspectObserverFiles(workspace))';
assert.equal(revised.split(locator).length,2);
const makeCurrent = vm.runInThisContext('(function(require,__dirname,observerBytes){' +
    revised.replace(locator,'h(observerBytes())') + '\nreturn {fixture,signer,program,workspace};})',
    {filename:reference});

try {
    const api = makeCurrent(createRequire(reference), path.dirname(reference),()=>inspectObserverFiles(installedRoot));
    const { inputs, sessionNonce } = api.fixture(work, () => null);
    const chain = Object.fromEntries(Object.entries(inputs).filter(([key]) =>
        key.endsWith('Sha256') || key.endsWith('Raw')).map(([key, value]) =>
            [key, Buffer.isBuffer(value) ? value.toString('base64') : value]));
    const trustObservation = { schema: 'BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1', status: 'ATTESTED',
        trustSha256: inputs.trustSha256, localAndPublishedTrustMatch: true, selfProofsVerified: 5,
        repositoryId: 1299488083, pullId: 5592595238, ownerComment: { authorId: 304545711, id: 1 } };
    const dispatcherPin = hash(fs.readFileSync(path.join(__dirname, '../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/dispatcher.py')));
    const sessionPin = hash(fs.readFileSync(path.join(__dirname, '../BKL046-MARS-DECam-Pacchetto-SCM-V4-R4-20261210/manifest-sessione.json')));
    const original = { dispatcherSha256: dispatcherPin, sessionManifestSha256: sessionPin,
        schema: 'BKL046_DECAM_SCM_JOB_V2', host: 'DSG-SHARED', operation: 'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
        runtimeSha256: 'df2aa14bf30e68b1524da194e25d57120dfcf64c78c818599b7f5a8c091d67e6',
        manifestSha256: 'e5b0d4a0a930acdf5722480a378fb788cd1aeed42e0e97250c12b06c0a15b477',
        launcherManifestSha256: '3b84a09a9a67dff97636934824b3b867f30a547b6fdd03e02e6688b075c63d8e',
        launcherArchiveSha256: '85a11495ccd3786afb3c33d01ad3270541d245e1bac122d392f846b2cb60fc7a',
        observerManifestSha256: api.program.observerManifestSha256, subjectSha256: inputs.subjectSha256,
        enrollmentSha256: hash(inputs.enrollmentRaw), ownerCommentId: trustObservation.ownerComment.id,
        sessionNonce, reservation: '00000000-0000-4000-8000-000000000011', activeSha256: 'a'.repeat(64),
        acquisitionSha256: 'b'.repeat(64), handoffSha256: 'c'.repeat(64),
        notBeforeMs: Date.now() - 1000, expiresAtMs: Date.now() + 20000,
    };
    const options = { chain, trustObservation, installedRoot, installedDispatcherSha256: dispatcherPin };
    const packet = (body, role = 'deployment') => api.signer(body, role).toString('base64');
    const attempt = (job = packet(original), input = {}) => verifyJob({ ...options, ...input, job }, inputs.trustSha256);
    assert.equal(attempt().jobSha256, hash(Buffer.from(packet(original), 'base64')));
    assert.throws(() => attempt(packet(original, 'operator')), /DECAM_SCM_JOB_SIGNATURE/);
    assert.throws(() => attempt(packet({ ...original, observerManifestSha256: '0'.repeat(64) })), /DECAM_SCM_JOB_SCOPE/);
    assert.throws(() => attempt(packet({ ...original, runtimeSha256:
        '1283a955d9be960c80463c2a4406e591409b67655dd428dce7fdc8f3231d38dc' })), /DECAM_SCM_JOB_SCOPE/);
    assert.throws(() => attempt(packet({ ...original, launcherArchiveSha256:
        '401dc29b035b549fd7375cf75ee5c617f3b031255b3c3e27ff3bdd8c1049d721' })), /DECAM_SCM_JOB_SCOPE/);
    assert.throws(() => attempt(packet({...original, dispatcherSha256: '0'.repeat(64)})), /DECAM_SCM_JOB_SCOPE/);
    assert.throws(() => attempt(packet({...original, sessionManifestSha256: '0'.repeat(64)})), /DECAM_SCM_JOB_SCOPE/);
    const { dispatcherSha256, sessionManifestSha256, ...legacyJob } = original;
    assert.throws(() => attempt(packet({...legacyJob, schema: 'BKL046_DECAM_SCM_JOB_V1'})), /DECAM_SCM_JOB_FORMAT/);
    {
    const lease={operation:original.operation,reservation:original.reservation,session:2,originalParentPid:42,
        originalParentFiletime:'134400010000000001',currentSha256:api.program.currentSha256,
        r4ManifestSha256:api.program.r4ManifestSha256,activeSha256:original.activeSha256,originalSha256:'2'.repeat(64)};
    const acquired={action:'ACQUIRE',sessionNonce,claimSha256:original.acquisitionSha256};
    const handoff=Buffer.from(JSON.stringify({scope:lease,fd3:{scope:lease,grant:lease},
        acquisitionSha256:acquired.claimSha256,usage:{example64Bit:'__INTEGER__'}}).replace('"__INTEGER__"','1795441506472771900'));
    let signs=0;
    const dir=path.join(work,'issuance');
    fs.mkdirSync(dir);
    const {directoryIdentity}=require('../BKL046-MARS-DECam-Mandato-Differenziale-20261209/consumo.cjs');
    const consume=bindJobConsumption(dir,directoryIdentity(dir));
    const settings={chain:inputs,verifyChain,observeTrust:()=>trustObservation,
        readLease:()=>({...lease}),readAcquisition:()=>acquired,trustedPin:inputs.trustSha256,
        consume,
        sign(raw){
            signs++;
            return Buffer.from(JSON.parse(api.signer(JSON.parse(raw),'deployment')).signature,'base64');
        }
    };
    const issue=issuer(settings);
    const received=issue(handoff);
    assert.equal(received.jobFileSha256,hash(received.request));
    assert.equal(received.handoffSha256,hash(handoff));
    const verified=verifyJob({...options,...JSON.parse(received.request)},inputs.trustSha256);
    assert.equal(verified.handoffSha256,hash(handoff));
    assert.equal(verified.jobSha256,received.signedJobSha256);
    assert.throws(()=>issue(handoff),/DECAM_JOB_ISSUER_HANDOFF/);
    const restarted=issuer({...settings,consume:bindJobConsumption(dir,directoryIdentity(dir))});
    assert.throws(()=>restarted(handoff),/DECAM_JOB_ISSUER_ALREADY_USED/);
    assert.throws(()=>issuer({...settings,observeTrust:()=>({...trustObservation,status:'PENDING_OWNER_ATTESTATION'})}),
        /DECAM_JOB_ISSUER_ATTESTATION/);
    const wrongLease=issuer({...settings,readLease:()=>({...lease,originalParentFiletime:'1'})});
    assert.throws(()=>wrongLease(handoff),/DECAM_JOB_ISSUER_LEASE/);
    assert.equal(signs,1);
    let drift=false;
    const during=issuer({...settings,consume:()=>true,readLease:()=>drift?{...lease,activeSha256:'8'.repeat(64)}:lease,
        sign(raw){const result=settings.sign(raw);drift=true;return result;}});
    assert.throws(()=>during(handoff),/DECAM_JOB_ISSUER_DRIFT/);
    assert.equal(signs,2);
    fs.unlinkSync(path.join(dir,sessionNonce+'.json'));
    fs.rmdirSync(dir);
    }
    const formerObserver=make(createRequire(reference),path.dirname(reference));
    const historical=formerObserver.fixture(work,()=>null);
    const previousInputs=historical.inputs;
    const formerChain=Object.fromEntries(Object.entries(previousInputs).filter(([key]) =>
        key.endsWith('Sha256') || key.endsWith('Raw')).map(([key,value]) =>
            [key,Buffer.isBuffer(value)?value.toString('base64'):value]));
    const priorSubject={...original,subjectSha256:previousInputs.subjectSha256,
        enrollmentSha256:hash(previousInputs.enrollmentRaw),sessionNonce:historical.sessionNonce,
        observerManifestSha256:formerObserver.program.observerManifestSha256};
    assert.throws(()=>verifyJob({...options,chain:formerChain,
        trustObservation:{...trustObservation,trustSha256:previousInputs.trustSha256},
        job:formerObserver.signer(priorSubject,'deployment').toString('base64')},previousInputs.trustSha256),
        /MARS_AUTH_SUBJECT_SCOPE/);
    const savedArgument = process.argv[2];
    process.argv[2] = path.resolve(__dirname, '../BKL046-MARS-DECam-Bootstrap-Padre-V4-20261210/manifest-candidato.json');
    let legacy;
    try { legacy = makeCurrent(createRequire(reference), path.dirname(reference),()=>inspectObserverFiles(installedRoot)); }
    finally { process.argv[2] = savedArgument; }
    const former = legacy.fixture(work, () => null);
    const oldInput = former.inputs;
    const legacyChain = Object.fromEntries(Object.entries(oldInput).filter(([key]) =>
        key.endsWith('Sha256') || key.endsWith('Raw')).map(([key, value]) =>
            [key, Buffer.isBuffer(value) ? value.toString('base64') : value]));
    const legacyBody = { ...original, subjectSha256: oldInput.subjectSha256, enrollmentSha256: hash(oldInput.enrollmentRaw),
        sessionNonce: former.sessionNonce };
    const legacyPacket = legacy.signer(legacyBody, 'deployment').toString('base64');
    assert.throws(() => verifyJob({ ...options, chain: legacyChain, job: legacyPacket,
        trustObservation: { ...trustObservation, trustSha256: oldInput.trustSha256 } }, oldInput.trustSha256),
    /DECAM_SCM_JOB_SCOPE/);
    const changed = Buffer.from(packet(original), 'base64');
    const handoff = Buffer.from(original.handoffSha256);
    changed[changed.indexOf(handoff)] = 'd'.charCodeAt(0);
    assert.throws(() => attempt(changed.toString('base64')), /DECAM_SCM_JOB_SIGNATURE/);
    assert.throws(() => attempt(packet({ ...original, ownerCommentId: 2 })), /DECAM_SCM_JOB_SCOPE/);
    assert.throws(() => attempt(packet({ ...original, expiresAtMs: Date.now() - 1 })), /DECAM_SCM_JOB_EXPIRED/);
    assert.throws(() => attempt(undefined, { trustObservation: { ...trustObservation, status: 'PENDING_OWNER_ATTESTATION' } }),
        /DECAM_SCM_JOB_ATTESTATION/);
    assert.equal(hash(fs.readFileSync(node)), 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484');
    const command = spawnSync(node, [path.join(__dirname, '../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210/verifica-richiesta.cjs')], {
        input: JSON.stringify({ ...options, job: packet(original) }), timeout: 5000,
    });
    assert.equal(command.status, 13);
    assert.match(command.stderr.toString(), /DECAM_SCM_JOB_ATTESTATION/);
    console.log(JSON.stringify({ actualArbRqEnrollmentAndOwnerSignatures: true, ephemeralKeys: true,
        dispatcherAndSessionPinsRequired: true, legacySchemaRejected: true,
        historicalObserverReviewRefused: true, sameObserverManifestAsLauncher:true,
        generatedJobVerifiedByR5:true, exactHandoffBytesKept:true, replayRefusedAcrossIssuerInstances:true,
        changedLeaseBeforeOrDuringSigningRefused:true, simulatedR4Lease:true, actualExclusiveNtfsConsumption:true,
        separateDeploymentJobSignature: true, wrongSignerRejected: true, wrongRuntimeAndObserverRejected: true,
        wrongOwnerCommentRejected: true, expiredJobRejected: true, pendingAttestationRejected: true,
        tamperedHandoffSignatureRejected: true, fullySignedHistoricalParentChainRejected: true,
        productionEntrypointRejectedFixtureTrust: true, serviceDispatched: false,
        canonicalAdmissionRequested: false, pixInsightStarted: false }, null, 2));
} finally {
    fs.rmdirSync(work);
}
