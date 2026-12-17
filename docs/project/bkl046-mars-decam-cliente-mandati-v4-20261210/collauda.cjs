'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority}=require('./autorita.cjs');
const {inspectObserverFiles}=require('../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/collega.cjs');
const workspace=path.resolve(__dirname,'..');
const {makeSignerClient}=require('./cliente.cjs');

const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const host='DSG-SHARED';
const slot=221;
const h=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const canonical=value=>Array.isArray(value)?'['+value.map(canonical).join(',')+']':value&&typeof value==='object'?
    '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}':JSON.stringify(value);
const raw=value=>Buffer.from(canonical(value));
const roles=['arb','rq','deployment','operator','observer'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const pub=key=>key.publicKey.export({format:'der',type:'spki'}).toString('base64');
const signer=(body,key)=>raw({body,signature:crypto.sign(null,raw(body),keys[key].privateKey).toString('base64')});
const trust=Object.fromEntries(roles.map(role=>[role,pub(keys[role])]));
const trustRaw=raw({schema:'DECAM_ORION_ROLE_TRUST_V2',...trust});
const program={observerKeySha256:h(keys.observer.publicKey.export({type:'spki',format:'der'})),
    observerManifestSha256:h(inspectObserverFiles(workspace)),launcherSha256:h(fs.readFileSync(__filename)),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:'44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a',slot,
    currentSha256:'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd',
    evidenceSha256:'9501c2a3fe6090b5942b7ec6d7de555398abf609af764d553a7ff7268a84c35c',
    librarySha256:'bdb18a2c039cf7a8ca95340954db7b9b30d5d47550a80a2758a8f9e03fcafef0',
    profileFragmentSha256:'82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499',
    profileContractSha256:'fde318d71a14733c05f6aedaffc0891eeaa0849a4ce73c494409ccd3cf0d4986',
    timeBudgetSha256:h(fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-Scadenze-Native-20261209','budget.json')))};
const subjectRaw=raw({schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V4',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'DECAM_ORION_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(readReservation){
    const claimStore={claim:row=>({sessionNonce:row.sessionNonce,recordSha256:h(raw(row))})};
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+170000};
    const enrollmentRaw=signer({schema:'DECAM_ORION_NATIVE_ENROLLMENT_V2',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'DECAM_ORION_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const inputs={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation,claimStore,readOriginal:()=>null,readTerminal:()=>null,
        verifyExit:()=>false,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256,
        installedCurrentSha256:program.currentSha256,installedLibrarySha256:program.librarySha256,
        installedProfileFragmentSha256:program.profileFragmentSha256,
        installedProfileContractSha256:program.profileContractSha256,installedTimeBudgetSha256:program.timeBudgetSha256,
        installedObserverManifestSha256:program.observerManifestSha256};
    const permit=(body,expiresAtMs=time.expiresAtMs)=>signer({schema:'DECAM_ORION_ACTION_PERMIT_V1',...body,
        sessionNonce,operatorGrantSha256:h(ownerRaw),...time,expiresAtMs},'operator');
    return {permit,inputs,sessionNonce};
}

const scope={operation,reservation:crypto.randomUUID(),session:2,originalParentPid:22101,
    descriptorSha256:program.descriptorSha256,nonce:nonces(),request:'pipe-fixture'};
const start={action:'START_NATIVE',operation,reservation:scope.reservation,session:scope.session,slot,
    bindingSha256:'2'.repeat(64),entrySha256:'3'.repeat(64)};
const close={action:'CLOSE_NATURAL',operation,reservation:scope.reservation,session:scope.session,slot,
    bindingSha256:start.bindingSha256,request:scope.request,nonce:scope.nonce,
    descriptorSha256:scope.descriptorSha256,terminalSha256:'4'.repeat(64),frameSha256:'5'.repeat(64),
    pid:1001,hwnd:1002,creationFiletime:'134400000000000001'};

function setup(exchange){
    const lease={...scope,currentSha256:program.currentSha256,r4ManifestSha256:program.r4ManifestSha256,
        activeSha256:'6'.repeat(64), originalSha256:'7'.repeat(64)};
    const {inputs,permit}=fixture(()=>lease);
    const authority=openAuthority(inputs);
    let acknowledgementCount=0;
    const issue=makeSignerClient({chain:inputs,scope,claim:authority.acquire(),readLease:()=>lease,live:()=>true,
        exchange:payload=>exchange({...payload,permit,lease,ack(){
            acknowledgementCount++;
            return true;
        }})});
    return {issue,lease,authority,count:()=>acknowledgementCount};
}

async function main(){
    const success=setup(({request,verifyReply,permit,ack})=>{
        assert(verifyReply(permit(request,Date.now()+10000)));
        return ack();
    });
    const startPacket=await success.issue(start);
    assert(success.authority.consumeStart(success.authority.start(start,startPacket),start));
    await success.issue(close);
    assert.equal(success.count(),2);
    await assert.rejects(success.issue(close),/DECAM_CLIENT_REQUEST_SCOPE/);

    const badCases={
        foreignRequest:({request,permit})=>permit({...request,entrySha256:'9'.repeat(64)},Date.now()+10000),
        alteredSignature:({request,permit})=>raw({...JSON.parse(permit(request,Date.now()+10000)),
            signature:Buffer.alloc(64).toString('base64')}),
        excessiveTtl:({request,permit})=>permit(request,Date.now()+30000),
        expired:({request,permit})=>permit(request,Date.now()-1),
        r4Drift:({request,permit,lease})=>{
            lease.activeSha256='9'.repeat(64);
            return permit(request,Date.now()+10000);
        }
    };
    for(const [name,mutate] of Object.entries(badCases)){
        const negative=setup(payload=>payload.verifyReply(mutate(payload))&&payload.ack());
        await assert.rejects(negative.issue(start),/DECAM_CLIENT_UNVERIFIED_ACK/,name);
        assert.equal(negative.count(),0,name);
        await assert.rejects(negative.issue(start),/DECAM_CLIENT_FENCED/,name);
    }
    const missingVerification=setup(()=>true);
    await assert.rejects(missingVerification.issue(start),/DECAM_CLIENT_UNVERIFIED_ACK/);
    const duplicated=setup(({request,permit,verifyReply})=>{
        const packet=permit(request,Date.now()+10000);
        assert(verifyReply(packet));
        return verifyReply(packet);
    });
    await assert.rejects(duplicated.issue(start),/DECAM_CLIENT_UNVERIFIED_ACK/);
    const cancelled=setup(({request,permit,verifyReply,ack})=>{
        controller.abort();
        return verifyReply(permit(request,Date.now()+10000))&&ack();
    });
    const controller=new AbortController();
    await assert.rejects(cancelled.issue(start,controller.signal),/DECAM_CLIENT_UNVERIFIED_ACK/);
    assert.equal(cancelled.count(),0);
    const drift=setup(({request,permit,verifyReply,ack})=>verifyReply(permit(request,Date.now()+10000))&&ack());
    await drift.issue(start);
    drift.lease.originalSha256='9'.repeat(64);
    await assert.rejects(drift.issue(close),/DECAM_CLIENT_R4_DRIFT/);
    assert.equal(drift.count(),1);
    console.log(JSON.stringify({verifiedBeforeAck:2,negativeCases:[...Object.keys(badCases),'ackWithoutVerification',
        'verificationReplay','cancelled','r4DriftBetweenActions','requestReplay'],ephemeralKeys:true,
        simulatedTransport:true,canonicalAdmissionRequested:false,pixInsightStarted:false}));
}

main().catch(error=>{console.error(error);process.exitCode=1;});
