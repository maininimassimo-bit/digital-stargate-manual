'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const authorityPath='O:/BKL046-MARS-DECam-autorita-scientifica-20261203/autorita.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(authorityPath)).digest('hex'),
    '1d5353062795db86d35e3dc35e8c83e7822f9f9c715cf55bd2ccf2d1fb80b325');
const {openAuthority}=require(authorityPath);
const store='O:/BKL046-MARS-DECam-Gaia-autorita-v1/consumo.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(store)).digest('hex'),
    '1285ec087137ab29f768c138020b803f8d5435bb7c3ef2c0e4d5180664a97432');
const {bindClaimStore,directoryIdentity}=require(store);
const scratch=fs.mkdtempSync('O:/BKL046-autorita-decam-fixture-');
const operation='BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001';
const host='DSG-SHARED';
const slot=221;
const h=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const canonical=value=>Array.isArray(value)?'['+value.map(canonical).join(',')+']':value&&typeof value==='object'?
    '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}':JSON.stringify(value);
const raw=value=>Buffer.from(canonical(value));
const roles=['arb','rq','deployment','operator'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const pub=key=>key.publicKey.export({format:'der',type:'spki'}).toString('base64');
const signer=(body,key)=>raw({body,signature:crypto.sign(null,raw(body),keys[key].privateKey).toString('base64')});
const trust=Object.fromEntries(roles.map(role=>[role,pub(keys[role])]));
const trustRaw=raw({schema:'DECAM_SCIENCE_ROLE_TRUST_V1',...trust});
const program={launcherSha256:h(fs.readFileSync(process.argv[2])),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:'87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32',slot,evidenceSha256:'66a883bd13a044554da1c65fde38009558797ae2c5696c31dff9693c15fc752d'};
const subjectRaw=raw({schema:'DECAM_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'DECAM_SCIENCE_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(){
    const directory=fs.mkdtempSync(path.join(scratch,'claim-'));
    const reservation=crypto.randomUUID();
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
    const enrollmentRaw=signer({schema:'DECAM_SCIENCE_NATIVE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'DECAM_SCIENCE_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const row={operation,reservation,originalParentPid:421,session:2,activeSha256:'a'.repeat(64),originalSha256:'b'.repeat(64)};
    const inputs={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation:()=>({...row}),claimStore,readOriginal:()=>({...original}),readTerminal:()=>({...terminal}),
        verifyExit:()=>exitVerified,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256};
    const start={action:'START_NATIVE',operation,reservation,session:2,slot,bindingSha256:'c'.repeat(64),entrySha256:'d'.repeat(64)};
    const close={action:'CLOSE_NATURAL',operation,reservation,slot,bindingSha256:start.bindingSha256,
        descriptorSha256:program.descriptorSha256,pid:522,hwnd:7133,creationFiletime:'134400010000000000',
        request:'test-request',nonce:nonces(),session:2,terminalSha256:'e'.repeat(64),frameSha256:'f'.repeat(64)};
    const permit=body=>signer({schema:'DECAM_SCIENCE_ACTION_PERMIT_V1',...body,sessionNonce,operatorGrantSha256:h(ownerRaw),...time},'operator');
    const original={pid:close.pid,hwnd:close.hwnd,creationFiletime:close.creationFiletime,session:2,originalHandleVerified:true};
    const terminal={receiptSha256:close.terminalSha256,descriptorSha256:close.descriptorSha256,
        bindingSha256:close.bindingSha256,operation,reservation,request:close.request,nonce:close.nonce,slot,session:2};
    let exitVerified=true;
    return {start,close,permit,row,inputs,directory,original,terminal,setExit:value=>{exitVerified=value;}};
}
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const attachPath='O:/BKL046-MARS-roundtrip-ingresso-FITS-v2/canale.cjs';
assert.equal(h(fs.readFileSync(attachPath)),'8e096e0b80f9036657efc24199461fd454fc2959abd439919e5fbaeddc21c412');
const {attach}=require(attachPath);
const {makeController}=require('./canale.cjs');
const python=process.argv[3];
const canon='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json';
const before=fs.readFileSync(canon);

async function run(mode){
    const fixtureData=fixture();
    const child=spawn(python,['-I','-S','-B',path.join(__dirname,'padre-prova.py')],{stdio:['pipe','pipe','inherit']});
    const childExit=once(child,'close');
    const watchdog=setTimeout(()=>child.kill(),16000);
    try{
        const scope={operation,reservation:fixtureData.start.reservation,session:2,originalParentPid:child.pid,
            originalParentFiletime:'134400010000000001'};
        fixtureData.row.originalParentPid=child.pid;
        const authority=openAuthority(fixtureData.inputs);
        authority.acquire();
        const profile={imageSha256:program.pixInsightSha256,slot:221,title:'Fixture',windowClass:'QtWidget'};
        let intact=true,outcomeRecorded=0,deadlineWasAborted=false;
        const controller=makeController({
            scope,guard:seen=>intact&&child.exitCode===null&&seen.originalParentPid===child.pid,authority,
            async issueStartPacket(body,signal){
                if(mode==='drift') intact=false;
                if(mode==='timeout') return await new Promise(resolve=>signal.addEventListener('abort',()=>{
                    deadlineWasAborted=true;
                    resolve(fixtureData.permit(body));
                },{once:true}));
                return fixtureData.permit(body);
            },
            issueClosePacket:body=>fixtureData.permit(body),reviewedUi:profile,
            descriptorSha256:program.descriptorSha256,signerDeadlineMs:mode==='timeout'?60:3000,
            recordOutcome(body,releaseGrant){
                outcomeRecorded++;
                return body.pid===fixtureData.close.pid&&releaseGrant.action==='RELEASE'&&
                       releaseGrant.reservation===scope.reservation;
            },
        });
        const wire=attach(child, async request=>{
            const reply=await controller(request);
            if(mode==='reply'&&reply.verb==='REVIEW') return {...reply,requestSha256:'0'.repeat(64)};
            if(mode==='terminal'&&reply.verb==='ISSUE_CLOSE') fixtureData.terminal.receiptSha256='0'.repeat(64);
            return reply;
        });
        child.stdin.write(JSON.stringify([scope,profile,fixtureData.start,fixtureData.close,mode])+'\n');
        const [exit]=await childExit;
        assert.equal(exit,mode==='valid'?0:13);
        assert.equal(outcomeRecorded,mode==='valid'?1:0);
        assert.equal(wire(),null);
        assert.equal(deadlineWasAborted,mode==='timeout');
        return {mode,exit,outcomeRecorded,deadlineWasAborted};
    }finally{
        clearTimeout(watchdog);
        if(child.exitCode===null&&child.signalCode===null) child.kill();
    }
}

(async()=>{
    try{
        const cases=[];
        for(const mode of ['valid','replay','reply','drift','timeout','early','terminal']) cases.push(await run(mode));
        assert.deepEqual(fs.readFileSync(canon),before);
        console.log(JSON.stringify({cases,pidBoundPythonChild:true,realNodePythonPipes:true,
            ephemeralEd25519Signatures:true,fixtureObservations:true,canonicalRegistrySha256:h(before),
            pixInsightStarted:false,admissionRequested:false}));
    }finally{
        for(const entry of fs.readdirSync(scratch)) {
            const directory=path.join(scratch,entry);
            for(const leaf of fs.readdirSync(directory)) fs.unlinkSync(path.join(directory,leaf));
            fs.rmdirSync(directory);
        }
        fs.rmdirSync(scratch);
    }
})().catch(error=>{console.error(error);process.exitCode=1;});