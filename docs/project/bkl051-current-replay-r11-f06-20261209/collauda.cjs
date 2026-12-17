'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const [common,stage,resultFile,composerFile]=process.argv.slice(2).map(value=>path.resolve(value));
const {verify} = require(path.join(common,'pacchetto','binding-comune.cjs'));
const {assemble} = require(composerFile);
const {verifyInstalled} = require(path.join(stage,'launcher','coordinator-binding.cjs'));
const candidate = path.join(common, 'pacchetto');
const root = String.raw`K:\DigitalStarGate\pixinsight-coordination-20261114-r1`;
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function canonical(v) {
    if (Array.isArray(v)) return '[' + v.map(canonical).join(',') + ']';
    if (v !== null && typeof v === 'object') {
        return '{' + Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + canonical(v[k])).join(',') + '}';
    }
    return JSON.stringify(v);
}
const encode = value => Buffer.from(canonical(value));
const launcher=path.join(stage,'launcher');
const f06SubjectRaw=fs.readFileSync(path.join(stage,'review-subject.json'));
const f06Bound=JSON.parse(f06SubjectRaw);
const py=JSON.parse(fs.readFileSync(resultFile)).python;
const oldF06='8d61bcbae62d282d629440fa15996552f1a1968e7718a9a1e9b302d72572fe53';
const bootNames=['binding-comune.cjs','coordinator_authority.cjs'];
const bootManifest=encode(Object.fromEntries(bootNames.map(name=>[name,sha(fs.readFileSync(path.join(candidate,name)))])));
const launcherMembersSha256=Object.fromEntries(fs.readdirSync(launcher)
    .filter(name=>name!=='launcher-manifest.json').map(name=>[name,sha(fs.readFileSync(path.join(launcher,name)))]));
const launcherManifest=encode(launcherMembersSha256);
const f06Review=encode({protocol:'DSG_BKL051_F06_REVIEW_SUBJECT_V2',
    bootstrapBinding:f06Bound.bootstrapBinding,launcherMembersSha256});
const f06Subject=sha(f06Review);

assert(f06SubjectRaw.equals(f06Review));
assert.notEqual(f06Subject,oldF06);
assert.equal(py.pythonSubject,f06Subject);
assert.equal(py.verifiedSourceModules,125);
const parentObserver=JSON.parse(fs.readFileSync(path.join(common,'riscontro-osservatore.json')));
assert(parentObserver.actualRecordsReadUnderIdentityCustody && parentObserver.foreignStateRejected &&
    parentObserver.foreignLockRejected && parentObserver.missingArchiveIdRejected &&
    !parentObserver.canonicalStateAccessed);
assert(fs.readFileSync(path.join(candidate,'r11-bootstrap-manifest.json')).equals(bootManifest));
assert(fs.readFileSync(path.join(launcher,'launcher-manifest.json')).equals(launcherManifest));
const {verifyPackage}=require(path.join(launcher,'pinned-loader.cjs'));
const verifyF06=directory=>verifyPackage({directory,manifestSha256:sha(launcherManifest),
    bootstrapBinding:f06Bound.bootstrapBinding,expectedSubjectSha256:f06Subject});
assert.equal(verifyF06(launcher).moduleCount,23);
assert(fs.readFileSync(path.join(launcher,'coordinator-binding.cjs'))
    .equals(fs.readFileSync(path.join(candidate,'coordinator-binding.cjs'))));
const {bootstrap}=require(path.join(common,'r11-bootstrap.cjs'));
const anchor=Object.freeze({manifestSha256:sha(bootManifest)});
function list(directory, prefix = '') {
    return fs.readdirSync(directory, {withFileTypes: true}).flatMap(item => {
        const name = prefix + item.name;
        const leaf = path.join(directory, item.name);
        if (item.isDirectory()) return list(leaf, name + '/');
        assert(item.isFile(), name);
        return [[name, fs.readFileSync(leaf)]];
    });
}
const base = new Map(list(candidate));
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
const report=JSON.parse(fs.readFileSync(path.join(common,'riscontro-identita.json')));
assert(report.reviewedCandidateMatches && report.differences.length===0);
const {observed}=report;
const current = {
    archiveObserver:observed,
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
const authorityDirectory=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'dsg-current-two-clients-'));
for (const [name,bytes] of [
    ['COMMON-TRUST.json',encode(trustModel)],['COMMON-ARB.json',arbRaw],['COMMON-RQ.json',rqRaw]
]) fs.writeFileSync(path.join(authorityDirectory,name),bytes,{flag:'wx'});
const composed=assemble({candidate:common,authorityDirectory,attestedTrustSha256:sha(encode(trustModel)),
    f06SubjectFile:path.join(stage,'review-subject.json'),
    attestedF06SubjectSha256:f06Subject,attestedCommonSubjectSha256:subjectSha});
assert(encode(current).equals(composed.current));
assert.equal(JSON.parse(composed.machinePolicy).currentSha256,sha(composed.current));

const fullyPinned = new Map([...base, ['COMMON-SUBJECT.json', encode(signedSubject)], ['MANIFEST-R4.json', encode(manifest)],
    ['CURRENT.json', composed.current], ['COMMON-ARB.json', arbRaw], ['COMMON-RQ.json', rqRaw]]);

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
assert.equal(clean.fileCount, 17);
assert.equal(clean.coordinatorSha256, hashRows['coordinator.py']);
assert.equal(clean.f06SubjectSha256, f06Subject);
assert.notEqual(clean.coordinatorSha256, clean.f06SubjectSha256);
const cases = { valid: '17 pins, exact split between binary and F06 subject' };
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
for (const name of ['registry_binding.py', 'identita.py', 'coordinator_authority.cjs', 'coordinator-binding.cjs']) {
    reject('tampered-' + name, () => checking(changed(name, Buffer.from('altered'))), 'R4_COMMON_FILE:' + name);
}
const sourceBytes = Buffer.from(new SharedArrayBuffer(base.get('coordinator.py').length));
base.get('coordinator.py').copy(sourceBytes);
const privateBytes = checking(changed('coordinator.py', sourceBytes));
sourceBytes.fill(0);
privateBytes.readVerifiedFile('coordinator.py').fill(0);
assert.equal(sha(privateBytes.readVerifiedFile('coordinator.py')), hashRows['coordinator.py']);
cases.custody = 'returned buffers and backing input cannot alter verified bytes';

const fakeRoot = root.replaceAll(String.fromCharCode(92), '/');
const fsFrom = files => ({readFileSync(absolute) {
    assert(absolute.startsWith(fakeRoot + '/'));
    const bytes = files.get(absolute.slice(fakeRoot.length + 1));
    assert(bytes, absolute);
    return bytes;
}});
const context = {fs:fsFrom(fullyPinned), subjectSha256:f06Subject, commonAuthority:{
    trustRaw:encode(trustModel), trustedTrustSha256:sha(encode(trustModel)),
    trustedSubjectSha256:subjectSha, trustedCurrentSha256:sha(fullyPinned.get('CURRENT.json')),
}};
const launcherBinding = verifyInstalled(context);
assert.equal(launcherBinding.currentSha256, clean.currentSha256);
assert.equal(launcherBinding.coordinatorSha256, clean.coordinatorSha256);
cases.launcherVerifiedSignedSubject = true;
reject('launcher-no-common-trust', () => verifyInstalled({...context,commonAuthority:undefined}),
    'COORDINATION_COMMON_AUTHORITY_REQUIRED');
reject('launcher-old-current', () => verifyInstalled({...context,fs:fsFrom(changed('CURRENT.json', oldCurrent))}),
    'R4_COMMON_FILE:CURRENT.json');
reject('launcher-old-subject', () => verifyInstalled({...context,subjectSha256:'b'.repeat(64)}),
    'R4_COMMON_OPERATION_SUBJECT');
const {createCoordinatorAuthority}=bootstrap(candidate,anchor);
reject('bootstrap-wrong-external-pin',()=>bootstrap(candidate,{manifestSha256:'0'.repeat(64)}),
    'R11_BOOTSTRAP_PIN:r11-bootstrap-manifest.json');
const filesByPath = new Map([...fullyPinned].map(([leaf, value]) => [fakeRoot+'/'+leaf,value]));
const trustPath=fakeRoot+'/COMMON-TRUST.json';
const handoffPath='O:/dsg-shared-runtime-v3/fixture/handoff.cjs';
const runtimePath='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const planPath='O:/dsg-shared-runtime-v3/fixture/project/OPERATION-PLAN.txt';
const contractPath='O:/dsg-shared-runtime-v3/fixture/storage.json';
const archive='O:/dsg-shared-r4-permanent-v3';
const archiveNumber=BigInt('0x'+Buffer.from(observed.archiveId[1],'hex').reverse().toString('hex')).toString();
filesByPath.set(trustPath,encode(trustModel));
filesByPath.set(handoffPath,Buffer.from(base.get('handoff.cjs')));
filesByPath.set(runtimePath,Buffer.from('fixture runtime'));
filesByPath.set(planPath,fs.readFileSync(path.join(common,'PIANO-PROPOSTO.txt')));
filesByPath.set(contractPath,encode({protocol:'DSG_CAL_API_STORAGE_V1',status:'QUALIFIED',
    pins:{permanent:{path:archive,device:observed.archiveId[0],ancestry:[[archive,[observed.archiveId[0],archiveNumber,'41']]]}}}));
function pin(path) {
    const raw=filesByPath.get(path);
    assert(raw,path);
    return {path,byteLength:raw.length,sha256:sha(raw)};
}
const policy={
    common:['CURRENT.json','MANIFEST-R4.json','COMMON-ARB.json','COMMON-RQ.json','COMMON-SUBJECT.json','coordinator.py',
        'original-parent-adapter.cjs'].map(leaf=>pin(fakeRoot+'/'+leaf)),
    commonTrust:pin(trustPath), f06SubjectSha256:f06Subject, python:pin(runtimePath), handoff:pin(handoffPath),
    lock:observed.lockId,
};
const operation='b'.repeat(32);
const descriptor={rows:[...policy.common,policy.commonTrust,policy.handoff,pin(contractPath),pin(planPath)],
    storageContract:pin(contractPath),plan:pin(planPath),
    scope:{operationRef:operation,planSha256:pin(planPath).sha256}};
const reservation='12345678-2222-3333-4444-123456789abc';
let observerAttempts=0;
let spawned=0;
const host={fs:{readFileSync(leaf){const raw=filesByPath.get(leaf);assert(raw,leaf);return raw;}},
    crypto,cp:{spawn(executable,args){
        spawned++;
        assert.equal(executable,runtimePath);
        assert.equal(args[5],fakeRoot+'/coordinator.py');
        assert.equal(args[6],clean.coordinatorSha256);
        if(args.includes('--observe-archive-v1')) {
            observerAttempts++;
            assert.deepEqual(args.slice(7),['--observe-archive-v1',clean.currentSha256,operation,reservation]);
            throw Error('SEEN_VERIFIED_OBSERVER');
        }
        assert.equal(args[args.indexOf('--registry-current-sha256')+1],clean.currentSha256);
        throw Error('SEEN_VERIFIED_R11_COMMAND');
    }}};
const r11=createCoordinatorAuthority(host,policy);
reject('r11-prior-f06-subject',()=>createCoordinatorAuthority(host,{...policy,f06SubjectSha256:oldF06}).check(descriptor),
    'R4_COMMON_OPERATION_SUBJECT');
reject('f06-prior-python-subject',()=>verifyInstalled({...context,subjectSha256:oldF06}),
    'R4_COMMON_OPERATION_SUBJECT');
assert.equal(r11.check(descriptor).subjectSha256,launcherBinding.subjectSha256);
reject('r11-trust-descriptor-drift', () => r11.check({...descriptor,rows:descriptor.rows.filter(row=>row.path!==trustPath)}),
    'API_PROBE_R18_COORDINATOR_COMMON_TRUST_DESCRIPTOR_DIVERGENCE');
const alternateHandoff=Buffer.from('unreviewed handoff');
filesByPath.set(handoffPath,alternateHandoff);
const alternateAuthority=createCoordinatorAuthority(host,{...policy,handoff:pin(handoffPath)});
reject('r11-handoff-not-in-signed-cohort', () => alternateAuthority.check({...descriptor,rows:[
    ...descriptor.rows.filter(row=>row.path!==handoffPath),pin(handoffPath)
]}), 'API_PROBE_R18_COORDINATOR_COMMON_HANDOFF_DIVERGENCE');
filesByPath.set(handoffPath,Buffer.from(base.get('handoff.cjs')));
assert.equal(spawned,0);

(async()=>{
    const start=r11.bind(descriptor,operation,()=>{throw Error('UNEXPECTED_CAPTURE');});
    reject('r11-bkl046-outside-this-launcher-scope',()=>start({python:runtimePath,
        identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',milestone:'BKL-046',operation,
        start:()=>{throw Error('UNEXPECTED_PARENT');}}),'API_PROBE_R18_COORDINATOR_ADAPTER_REQUEST');
    assert.equal(spawned,0);
    await assert.rejects(start({python:runtimePath,identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',
        milestone:'BKL-051',operation,start:()=>{throw Error('UNEXPECTED_PARENT');}}),
        {message:'SEEN_VERIFIED_R11_COMMAND'});
    assert.equal(spawned,1);
    cases.r11VerifiedCommand=true;
    const wrongStorage=encode({protocol:'DSG_CAL_API_STORAGE_V1',status:'QUALIFIED',
        pins:{permanent:{path:archive,device:observed.archiveId[0],
            ancestry:[[archive,[observed.archiveId[0],(BigInt(archiveNumber)+1n).toString(),'41']]]}}});
    const oldStorage=filesByPath.get(contractPath);
    filesByPath.set(contractPath,wrongStorage);
    reject('observer-wrong-archive',()=>r11.observeArchivedRelease({...descriptor,storageContract:pin(contractPath),
        rows:[...descriptor.rows.filter(row=>row.path!==contractPath),pin(contractPath)]},reservation),
        'API_PROBE_R18_COORDINATOR_OBSERVER_ARCHIVE_BINDING');
    filesByPath.set(contractPath,oldStorage);
    const wrongLock=createCoordinatorAuthority(host,{...policy,lock:[observed.lockId[0],'a'.repeat(32)]});
    reject('observer-wrong-lock',()=>wrongLock.observeArchivedRelease(descriptor,reservation),
        'API_PROBE_R18_COORDINATOR_OBSERVER_AUTHORITY');
    assert.equal(observerAttempts,0);
    for(let i=0;i<2;i++){
        await assert.rejects(r11.observeArchivedRelease(descriptor,reservation),{message:'SEEN_VERIFIED_OBSERVER'});
    }
    assert.equal(observerAttempts,1);
    cases.observerVerifiedRequestRetained=true;
    cases.observedIdentitiesUsed=true;
    const unsigned=fs.readFileSync(path.join(common,'CURRENT.proposto.json'));
    reject('unsigned-current-draft',()=>checking(changed('CURRENT.json',unsigned),
        {trustedCurrentSha256:sha(unsigned)}),'R4_COMMON_CURRENT_SCOPE');
    cases.r11AndF06ReadSameComposedCurrent=launcherBinding.currentSha256===sha(composed.current);
    cases.currentMatchesRegistryPolicy=JSON.parse(composed.machinePolicy).currentSha256===launcherBinding.currentSha256;
    assert(cases.r11AndF06ReadSameComposedCurrent && cases.currentMatchesRegistryPolicy);
    console.log(JSON.stringify({cases, sourceFiles:hashRows, fixtureSubjectSha256:subjectSha,
        r11ManifestAnchorSha256:anchor.manifestSha256,f06SubjectSha256:f06Subject,fixtureReviewKeys:true,productionBindingInstalled:false,usesCanonicalState:false,
        nativeAdmissionRequested:false,pixInsightStarted:false}));
})().catch(error=>{console.error(error);process.exitCode=1;});


