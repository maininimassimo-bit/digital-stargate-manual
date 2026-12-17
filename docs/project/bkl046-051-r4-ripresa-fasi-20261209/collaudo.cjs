'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {manifest,classify}=require('../BKL046-051-R4-Pubblicazione-Ripresa-20261209/catalogo.cjs');
const {resumeNext}=require('./ripresa.cjs');

const workspace=path.dirname(__dirname);
const stage=path.join(workspace,'BKL051-F06-PREPARE-Durata-Intera-20261209','replica-offline');
const baseline=path.join(workspace,'BKL046-051-R4-Baseline-Installazione-20261209','originali');
const fixture=fs.mkdtempSync(path.join(__dirname,'replica-pubblicazione-'));
assert(/^C:\\/i.test(fixture));
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const canon=value=>Array.isArray(value)?'['+value.map(canon).join(',')+']':value!==null&&typeof value==='object'?
    '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+canon(value[key])).join(',')+'}':JSON.stringify(value);
const encode=value=>Buffer.from(canon(value));
const write=(file,raw)=>fs.writeFileSync(file,raw,{flag:'wx',flush:true});

const authorityDirectory=path.join(fixture,'firma-effimera');
fs.mkdirSync(authorityDirectory);
const keys=Array.from({length:2},()=>crypto.generateKeyPairSync('ed25519'));
const pub=i=>keys[i].publicKey.export({format:'der',type:'spki'}).toString('base64');
const sign=(body,i)=>encode({body,signature:crypto.sign(null,encode(body),keys[i].privateKey).toString('base64')});
const trust=encode({protocol:'DSG_R4_R11_F06_COMMON_TRUST_V1',arbPublic:pub(0),rqPublic:pub(1)});
const f06SubjectFile=path.join(stage,'review-subject.json');
const f06SubjectSha256=sha(fs.readFileSync(f06SubjectFile));
const commonRaw=fs.readFileSync(path.join(stage,'COMMON-SUBJECT.fixture.json'));
const commonSubjectSha256=sha(commonRaw);
const statement={protocol:'DSG_R4_R11_F06_COMMON_SIGNED_REVIEW_V1',subjectSha256:commonSubjectSha256,
    manifestSha256:JSON.parse(commonRaw).manifestSha256,decision:'APPROVED'};
const arb=sign({...statement,role:'ARB'},0);
write(path.join(authorityDirectory,'COMMON-TRUST.json'),trust);
write(path.join(authorityDirectory,'COMMON-ARB.json'),arb);
const rqFile=path.join(authorityDirectory,'COMMON-RQ.json');
const input={authorityDirectory,commonTrustSha256:sha(trust),f06SubjectFile,f06SubjectSha256,commonSubjectSha256};
assert.throws(()=>manifest(input),{code:'ENOENT'});
write(rqFile,sign({...statement,role:'RQ',arbSha256:sha(arb)},1));
const {steps,bytes,common}=manifest(input);
assert.equal(steps.length,23);
assert.deepEqual(steps.slice(-4).map(row=>row.id),['coordinator.py','MANIFEST-R4.json','HKLM:RegistryIdentity','CURRENT.json']);

const volume=path.join(fixture,'radice');
const simulatedPolicy=path.join(fixture,'valore-virtuale-registry.json');
fs.mkdirSync(path.join(volume,'state'),{recursive:true});
const lock=path.join(volume,'state','host.lock');
write(lock,Buffer.alloc(0));
const baseLock=fs.statSync(lock,{bigint:true});
const realId=()=>{const stat=fs.statSync(lock,{bigint:true});return stat.dev===baseLock.dev&&stat.ino===baseLock.ino;};
for (const step of steps.filter(row=>row.before!==null))
    fs.copyFileSync(path.join(baseline,step.id),path.join(volume,step.id),fs.constants.COPYFILE_EXCL);
const dest=id=>id==='HKLM:RegistryIdentity'?simulatedPolicy:path.join(volume,id);
const observe=()=>new Map(steps.map(row=>{
    try {return [row.id,sha(fs.readFileSync(dest(row.id)))];}
    catch(error) {if(error.code!=='ENOENT')throw error;return [row.id,null];}
}));
const observed=observe();
const context={lockReadonly:false,activeRecord:false,lockIdentityMatches:realId()};
assert.equal(classify(steps,observed,context).state,'ORIGINAL_READBACK');

fs.chmodSync(lock,0o444);
assert.throws(()=>fs.openSync(lock,'r+'),{code:'EPERM'});
const held={...context,lockReadonly:true};
assert.equal(classify(steps,observed,{...held,activeRecord:true}).state,'REFUSE_STATE_IDENTITY_OR_RESERVATION');
assert.equal(classify(steps,observed,{...held,lockIdentityMatches:false}).state,'REFUSE_STATE_IDENTITY_OR_RESERVATION');
assert.equal(classify(steps,new Map(observed).set(steps[0].id,'0'.repeat(64)),held).state,'REFUSE_UNKNOWN_BYTES');
assert.equal(classify(steps,new Map(observed).set(steps[1].id,steps[1].after),held).state,'REFUSE_OUT_OF_ORDER');
assert.equal(classify(steps,new Map(observed).set(steps[0].id,steps[0].after),context).state,'REFUSE_UNPROTECTED_TRANSITION');
let prefixes=0;
let policyWrites=0;
let authorityChecks=0;
const backend={
    readHeld:()=>({observed:observe(),custody:{...held,lockIdentityMatches:realId()}}),
    authorizeHeld:(step,position)=>{
        assert.equal(step,steps[position]);
        authorityChecks++;
        return true;
    },
    destination:dest,
    writePolicyHeld:verified=>{
        policyWrites++;
        write(simulatedPolicy,verified);
    },
};
const originalBytes=new Map(bytes).set(steps[0].id,Buffer.from('foreign bytes'));
assert.throws(()=>resumeNext({steps,bytes:originalBytes},backend),/R4_RESUME_CANDIDATE_PIN/);
assert.equal(authorityChecks,0);
assert.throws(()=>resumeNext({steps,bytes},{...backend,authorizeHeld:()=>false}),/R4_RESUME_AUTHORITY/);
assert.deepEqual(observe(),observed);
let rechecks=0;
fs.mkdirSync(path.dirname(dest(steps[0].id)),{recursive:true});
assert.throws(()=>resumeNext({steps,bytes},{...backend,authorizeHeld:()=>++rechecks===1}),/R4_RESUME_AUTHORITY/);
assert.equal(rechecks,2);
assert.deepEqual(observe(),observed);
const abandonedAfterDenial=fs.readdirSync(path.dirname(dest(steps[0].id))).filter(name=>name.startsWith('.r4-pending-'));
assert.equal(abandonedAfterDenial.length,1);
let reads=0;
assert.throws(()=>resumeNext({steps,bytes},{...backend,readHeld:()=>{
    const snapshot=backend.readHeld();
    if(++reads===3) snapshot.custody.activeRecord=true;
    return snapshot;
}}),/R4_RESUME_PREFIX_DRIFT/);
assert.equal(reads,3);
assert.deepEqual(observe(),observed);
let partialStagesPreserved=0;
for (const step of steps) {
    const snapshot=classify(steps,observe(),held);
    assert.deepEqual(snapshot,{state:'PROTECTED_PREFIX_REQUIRES_REVIEWED_RECOVERY',prefix:prefixes,next:step.id});
    const file=dest(step.id);
    fs.mkdirSync(path.dirname(file),{recursive:true});
    const pending=file+'.pending';
    const fragment=bytes.get(step.id).subarray(0,51);
    if(step.id!=='HKLM:RegistryIdentity') write(pending,fragment);
    const next=resumeNext({steps,bytes},backend);
    assert.equal(next.prefix,prefixes+1);
    if(step.id!=='HKLM:RegistryIdentity') {
        assert.deepEqual(fs.readFileSync(pending),fragment);
        partialStagesPreserved++;
    }
    prefixes++;
}
assert.deepEqual(classify(steps,observe(),held),{state:'COMPLETE_BYTES_REOPEN_REQUIRES_AUTHORITY',prefix:steps.length});
const checks=authorityChecks;
assert.equal(resumeNext({steps,bytes},backend).state,'COMPLETE_BYTES_REOPEN_REQUIRES_AUTHORITY');
assert.equal(authorityChecks,checks);
assert.equal(policyWrites,1);
assert.equal(partialStagesPreserved,22);
assert(realId()&&!fs.existsSync(path.join(volume,'state','active.json')));
const verify=require('../BKL046-051-Common-F06-Custody-Rebind-20261209/pacchetto/binding-comune.cjs').verify;
const installed=verify({read:leaf=>fs.readFileSync(path.join(volume,leaf)),trustRaw:trust,
    trustedTrustSha256:sha(trust),trustedSubjectSha256:commonSubjectSha256,trustedCurrentSha256:common.currentSha256,
    expectedF06SubjectSha256:f06SubjectSha256,expectedRoot:'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1'});
assert.equal(installed.fileCount,17);
console.log(JSON.stringify({fixtureOnly:true,publicationSteps:steps.length,protectedPrefixesVerified:prefixes,
    partialStagesPreserved,simulatedPolicyWrites:policyWrites,completedRetryWithoutAction:true,
    authorityRevokedBeforeRenameRejected:true,custodyDriftBeforeRenameRejected:true,tamperedCandidateRejected:true,
    completeProtectedStateVerified:true,missingRqRejected:true,unexpectedBytesRejected:true,outOfOrderRejected:true,
    missingProtectionRejected:true,activeRecordAndLockMismatchRejected:true,validCommonMembers:installed.fileCount,
    observedStateIdentityPreserved:true,canonicalRegistryAccessed:false,realMachinePolicyWritten:false,
    admissionRequested:false,pixInsightStarted:false}));
