'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const os=require('node:os');
const {createHash,generateKeyPairSync,sign}=require('node:crypto');
const {REQUIRED,encode,measurement,scopeSubject,verify,verifyCandidate}=require('./verifica.cjs');
const root=path.dirname(__dirname);
const manifestRaw=fs.readFileSync(path.join(__dirname,'manifest-candidato.json'));
const measured=measurement({root,manifestRaw,requiredIds:REQUIRED});
const sha=raw=>createHash('sha256').update(raw).digest('hex');
const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const host='DSG-SHARED';
const pairs=Object.fromEntries(['arb','rq','deployment'].map(role=>[role,generateKeyPairSync('ed25519')]));
const keys=Object.fromEntries(Object.entries(pairs).map(([role,pair])=>[role,pair.publicKey]));
const trustPin='c'.repeat(64);
const now=1780000000000;
let time=now;
const claim={sessionNonce:'a'.repeat(32),notBeforeMs:now-5000,expiresAtMs:now+120000};
const reviewed={keys,program:{launcherSha256:measured.files.nativeParentManifest.sha256},subjectSha256:'d'.repeat(64),
    enrollment:claim,owner:{notBeforeMs:now-3000,expiresAtMs:now+100000},
    enrollmentSha256:'e'.repeat(64),operatorGrantSha256:'f'.repeat(64)};
const signed=(body,role)=>encode({body,signature:sign(null,encode(body),pairs[role].privateKey).toString('base64')});

function approvals(observation){
    const subjectRaw=scopeSubject(reviewed,observation,trustPin);
    const subjectSha256=sha(subjectRaw);
    const common={schema:'BKL046_DECAM_SCM_COMPLETE_REVIEW_V1',operation,host,decision:'APPROVED',subjectSha256};
    const arbRaw=signed({...common,role:'ARB'},'arb');
    const rqRaw=signed({...common,role:'RQ',arbSha256:sha(arbRaw)},'rq');
    const binding={schema:'BKL046_DECAM_SCM_COMPLETE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),enrollmentSha256:reviewed.enrollmentSha256,
        operatorGrantSha256:reviewed.operatorGrantSha256,sessionNonce:claim.sessionNonce,
        notBeforeMs:now-1000,expiresAtMs:now+45000};
    const enrollmentBindingRaw=signed(binding,'deployment');
    return {options:{reviewed,measured:observation,trustPin,subjectRaw,arbRaw,rqRaw,enrollmentBindingRaw,clock:()=>time},
        common,binding};
}

const valid=approvals(measured);
const admission=verify(valid.options);
assert.equal(admission.compositionSubjectSha256,sha(valid.options.subjectRaw));
assert(admission.recheck());
assert.throws(()=>verify({...valid.options,rqRaw:signed({...valid.common,role:'RQ',arbSha256:'1'.repeat(64)},'rq')}),
    /DECAM_COMPOSITION_RQ/);
assert.throws(()=>verify({...valid.options,rqRaw:signed({...valid.common,role:'RQ',arbSha256:sha(valid.options.arbRaw)},'arb')}),
    /DECAM_COMPOSITION_SIGNATURE/);
assert.throws(()=>verify({...valid.options,enrollmentBindingRaw:signed({...valid.binding,sessionNonce:'9'.repeat(32)},'deployment')}),
    /DECAM_COMPOSITION_ENROLLMENT/);
assert.throws(()=>verify({...valid.options,enrollmentBindingRaw:signed({...valid.binding,expiresAtMs:now+200000},'deployment')}),
    /DECAM_COMPOSITION_ENROLLMENT_TIME/);
time=now+45000;
assert.throws(admission.recheck,/DECAM_COMPOSITION_ENROLLMENT_TIME/);
time=now;
assert.throws(()=>verifyCandidate({chain:{trustSha256:trustPin}}),/DECAM_COMPOSITION_TRUST/);
const missing=JSON.parse(manifestRaw);
missing.files.pop();
assert.throws(()=>measurement({root,manifestRaw:encode(missing),requiredIds:REQUIRED}),/DECAM_COMPOSITION_MANIFEST/);

const fixture=fs.mkdtempSync(path.join(os.tmpdir(),'decam-scm-composition-'));
const primary=path.join(fixture,'component');
try{
    fs.mkdirSync(primary);
    const file=path.join(primary,'controller.py');
    fs.writeFileSync(file,'original',{flag:'wx'});
    const manifest=content=>encode({schema:'BKL046_DECAM_SCM_COMPOSITION_V1',operation,host,
        files:[{id:'controller',path:'component/controller.py',sha256:sha(content),size:content.length}]});
    const measure=raw=>measurement({root:fixture,manifestRaw:raw,requiredIds:['controller']});
    const first=measure(manifest('original'));
    const recorded=approvals(first);
    const live=verify(recorded.options);
    fs.writeFileSync(file,'changed!');
    assert.throws(live.recheck,/DECAM_COMPOSITION_MEMBER_PIN/);
    const altered=measure(manifest('changed!'));
    assert.throws(()=>verify({...recorded.options,measured:altered}),/DECAM_COMPOSITION_SUBJECT/);
    assert.throws(()=>verify({...recorded.options,measured:altered,
        subjectRaw:scopeSubject(reviewed,altered,trustPin)}),/DECAM_COMPOSITION_ARB/);
    fs.unlinkSync(file);
}finally{
    fs.rmdirSync(primary);
    fs.rmdirSync(fixture);
}

async function qualifyLauncher(){
    const {bindRun,productionRunner,localIdentity}=require('./sessione-completa.cjs');
    const {launcher,userSid}=localIdentity('C:/Program Files/DSG-MARS-v12-Signer/python/python.exe');
    let rechecks=0,dispatches=0;
    const run=bindRun({controller:'fixture',readAuthority:()=>({...reviewed,recheckComposition(){
        rechecks++;
        if(rechecks===3)throw Error('COMPONENT_CHANGED_AFTER_BIND');
    }}),observeIdentity:()=>({launcher,userSid}),policy:()=> 'a'.repeat(64),
    startBridge:async()=>({facts:launcher,bind:async()=>{},close:async()=>{},
        startDeployment:()=>{dispatches++;}}),
    startController:async()=>({...launcher,pid:launcher.pid+1}),
    runNative:async(_options,callbacks)=>callbacks.startDeployment({fixture:true})});
    await assert.rejects(run({chain:{}},{operatorSid:userSid}),/COMPONENT_CHANGED_AFTER_BIND/);
    assert.equal(dispatches,0);
    const {startController}=require('./avvio-controllore.cjs');
    const config={launcher,bridge:{pid:launcher.pid+1}};
    const alarm=new AbortController();
    alarm.abort();
    const controller=path.join(__dirname,'controllore.py');
    assert.throws(()=>startController({controller,config,signal:alarm.signal}),/DECAM_ADMIN_START_CONTEXT/);
    if(!fs.existsSync('C:/ProgramData/DSG-DECam-V4/controller-composition-r5')){
        assert.throws(()=>startController({controller,config}),/DECAM_ADMIN_START_PROTECTED_FILES_ABSENT/);
    }
    const production=productionRunner({manifestRaw});
    await assert.rejects(production({chain:{}},{operatorSid:userSid}),
        /DECAM_SERVICE_TRUST_OWNER_PENDING|DECAM_ADMIN_SESSION_ATTESTATION/);
}

qualifyLauncher().then(()=>{console.log(JSON.stringify({compositionDriftFencesLauncherBeforeDispatch:true,liveTrustCheckedBeforeController:true,measuredCandidateFiles:REQUIRED.length,compositionManifestSha256:measured.manifestSha256,
    actualEphemeralArbRqDeploymentSignatures:true,architecturalTamperRefused:true,reSignedSubjectNeedsNewReviews:true,
    missingComponentRefused:true,swappedRqaOrArbRefused:true,wrongEnrollmentRefused:true,expiredEnrollmentRefused:true,
    liveComponentDriftRefused:true,fixtureTrustRefusedAtProductionGate:true,actualProductionReviewsIssued:false,
    canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
}).catch(error=>{console.error(error);process.exitCode=1;});
