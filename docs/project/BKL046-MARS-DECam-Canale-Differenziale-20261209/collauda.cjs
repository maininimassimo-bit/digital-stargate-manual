'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority}=require('../BKL046-MARS-DECam-Mandato-Differenziale-20261209/autorita.cjs');
const {bindClaimStore,directoryIdentity}=require('../BKL046-MARS-DECam-Mandato-Differenziale-20261209/consumo.cjs');
const scratch=fs.mkdtempSync('O:/BKL046-autorita-decam-fixture-');
const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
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
const trustRaw=raw({schema:'DECAM_ORION_ROLE_TRUST_V1',...trust});
const program={launcherSha256:h(fs.readFileSync(process.argv[2])),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:'44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a',slot,
    currentSha256:'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd',
    evidenceSha256:'9501c2a3fe6090b5942b7ec6d7de555398abf609af764d553a7ff7268a84c35c',
    librarySha256:'4893de0c2a19a4982c8efd86594fd60d8c09cf31c97412f64c533267a81ff888'};
const subjectRaw=raw({schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V1',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'DECAM_ORION_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(){
    const directory=fs.mkdtempSync(path.join(scratch,'claim-'));
    const reservation=crypto.randomUUID();
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
    const enrollmentRaw=signer({schema:'DECAM_ORION_NATIVE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'DECAM_ORION_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const row={operation,reservation,originalParentPid:421,session:2,activeSha256:'a'.repeat(64),originalSha256:'b'.repeat(64),
        currentSha256:program.currentSha256,r4ManifestSha256:program.r4ManifestSha256};
    const inputs={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation:()=>({...row}),claimStore,readOriginal:()=>null,readTerminal:()=>null,
        verifyExit:()=>false,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256,
        installedCurrentSha256:program.currentSha256,installedLibrarySha256:program.librarySha256};
    const permit=body=>signer({schema:'DECAM_ORION_ACTION_PERMIT_V1',...body,sessionNonce,operatorGrantSha256:h(ownerRaw),...time},'operator');
    return {permit,row,inputs,directory};
}

const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {makeController}=require('./canale.cjs');
const attachPath='O:/BKL046-MARS-roundtrip-ingresso-FITS-v2/canale.cjs';
assert.equal(h(fs.readFileSync(attachPath)),'8e096e0b80f9036657efc24199461fd454fc2959abd439919e5fbaeddc21c412');
const {attach}=require(attachPath);
const [, , , python, packagePath, sessionText]=process.argv;
const session=Number(sessionText);
assert(Number.isSafeInteger(session)&&session>0);

async function run(mode){
    const f=fixture();
    const evidence=path.join(f.directory,'witness-evidence.json');
    const child=spawn(python,['-I','-S','-B',path.join(__dirname,'padre-prova.py')],{stdio:['pipe','pipe','inherit']});
    const closed=once(child,'close');
    const deadline=setTimeout(()=>child.kill(),28000);
    try {
        Object.assign(f.row,{originalParentPid:child.pid,session});
        const scope={...f.row,request:'integration-'+f.row.reservation};
        const authority=openAuthority(f.inputs);
        const claim=authority.acquire();
        const claimPath=path.join(f.directory,claim.sessionNonce+'.json');
        assert.equal(h(fs.readFileSync(claimPath)),claim.claimSha256);
        const profile={slot,title:'Differential fixture',windowClass:'Fixture'};
        let parentIntact=true, requested, consumed=0, abortObserved=false;
        const controller=makeController({
            scope,guard:seen=>parentIntact&&child.exitCode===null&&seen.originalParentPid===child.pid,
            authority:{...authority,consumeStart(permit,request){
                assert.deepEqual(request,requested);
                const result=authority.consumeStart(permit,request);
                consumed++;
                return result;
            }},
            async issueStartPacket(target,signal){
                requested=target;
                if(mode==='drift') parentIntact=false;
                if(mode==='timeout') return await new Promise(resolve=>signal.addEventListener('abort',()=>{
                    abortObserved=true;
                    resolve(f.permit(target));
                },{once:true}));
                return f.permit(mode==='altered'?{...target,entrySha256:'0'.repeat(64)}:target);
            },
            issueClosePacket:()=>{throw Error('Close is outside this witness');},
            recordOutcome:()=>false,reviewedUi:profile,descriptorSha256:program.descriptorSha256,
            signerDeadlineMs:mode==='timeout'?60:3000,
        });
        const wire=attach(child,async request=>{
            const reply=await controller(request);
            if(mode==='reply'&&reply.verb==='ISSUE_START') return {...reply,requestSha256:'0'.repeat(64)};
            return reply;
        });
        child.stdin.write(JSON.stringify([scope,profile,packagePath,mode,evidence])+'\n');
        const [exit]=await closed;
        assert.equal(exit,0);
        assert.equal(wire(),null);
        const result=JSON.parse(fs.readFileSync(evidence,'utf8'));
        assert.equal(consumed,mode==='valid'?1:0);
        assert.equal(abortObserved,mode==='timeout');
        if(mode==='valid'){
            assert.equal(result.exitCode,37);
            assert.equal(result.replayRefused,true);
            assert.equal(result.entrySha256,requested.entrySha256);
            assert.equal(result.bindingSha256,requested.bindingSha256);
        }else assert.equal(result.witnessStarted,false);
        return {mode,consumed,abortObserved,...result};
    } finally {
        clearTimeout(deadline);
        if(child.exitCode===null&&child.signalCode===null) child.kill();
        await closed.catch(()=>{});
    }
}

(async()=>{
    try {
        const cases=[];
        for(const mode of ['valid','altered','drift','reply','timeout']) cases.push(await run(mode));
        console.log(JSON.stringify({cases,pidBoundPythonChild:true,realNodePythonPipes:true,
            ephemeralEd25519Signatures:true,claimReadbackVerified:true,fixtureR4Observation:true,
            pixInsightStarted:false,admissionRequested:false},null,2));
    }finally{
        for(const entry of fs.readdirSync(scratch)) {
            const directory=path.join(scratch,entry);
            for(const leaf of fs.readdirSync(directory)) fs.unlinkSync(path.join(directory,leaf));
            fs.rmdirSync(directory);
        }
        fs.rmdirSync(scratch);
    }
})().catch(error=>{console.error(error);process.exitCode=1;});
