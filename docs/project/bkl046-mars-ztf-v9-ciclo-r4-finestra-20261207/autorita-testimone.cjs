'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority}=require('./autorita.cjs');
const store=path.join(__dirname,'consumo.cjs');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(store)).digest('hex'),
    'c853cf61dae3cd27fa04de19cfa3e445f0cf0a33d1955a106b4e29edc8677939');
const {bindClaimStore,directoryIdentity}=require(store);
const scratch=fs.mkdtempSync(path.join(__dirname,'autorita-fixture-'));
const operation='BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC';
const host='DSG-SHARED';
const installedDescriptorRaw=fs.readFileSync(path.join(__dirname,'descrittore.json'));
const descriptor=JSON.parse(installedDescriptorRaw);
const startupPin=crypto.createHash('sha256').update(fs.readFileSync(process.argv[2])).digest('hex');
const slot=1;
const h=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const canonical=value=>Array.isArray(value)?'['+value.map(canonical).join(',')+']':value&&typeof value==='object'?
    '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}':JSON.stringify(value);
const raw=value=>Buffer.from(canonical(value));
const roles=['arb','rq','deployment','operator'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const pub=key=>key.publicKey.export({format:'der',type:'spki'}).toString('base64');
const signer=(body,key)=>raw({body,signature:crypto.sign(null,raw(body),keys[key].privateKey).toString('base64')});
const trust=Object.fromEntries(roles.map(role=>[role,pub(keys[role])]));
const trustRaw=raw({schema:'ZTF_SCIENCE_ROLE_TRUST_V1',...trust});
const program={launcherSha256:h(fs.readFileSync(path.join(__dirname,'autorita.cjs'))),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:h(installedDescriptorRaw),slot,evidenceSha256:descriptor.evidenceSha256};
const subjectRaw=raw({schema:'ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'ZTF_SCIENCE_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(){
    const directory=fs.mkdtempSync(path.join(scratch,'claim-'));
    const reservation=crypto.randomUUID();
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
    const enrollmentRaw=signer({schema:'ZTF_SCIENCE_NATIVE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'ZTF_SCIENCE_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const row={operation,reservation,originalParentPid:421,session:2,activeSha256:'a'.repeat(64),originalSha256:'b'.repeat(64)};
    const inputs={installedDescriptorRaw,validatedLaunchBindingSha256:'c'.repeat(64),readPreparedStart:()=>({...start}),trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation:()=>({...row}),claimStore,readOriginal:()=>({...original}),readTerminal:()=>({...terminal}),
        verifyExit:()=>exitVerified,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256};
    const start={action:'START_NATIVE',operation,reservation,session:2,slot,bindingSha256:'c'.repeat(64),entrySha256:descriptor.pjsrSha256,startupScriptSha256:startupPin,profileSlot:221,argvSha256:h("fixture argv")};
    const close={action:'CLOSE_NATURAL',operation,reservation,slot,bindingSha256:start.bindingSha256,
        descriptorSha256:program.descriptorSha256,pid:522,hwnd:7133,creationFiletime:'134400010000000000',
        request:'test-request',nonce:nonces(),session:2,terminalSha256:'e'.repeat(64),frameSha256:'f'.repeat(64)};
    const permit=body=>signer({schema:'ZTF_SCIENCE_ACTION_PERMIT_V1',...body,sessionNonce,operatorGrantSha256:h(ownerRaw),...time},'operator');
    const original={pid:close.pid,hwnd:close.hwnd,creationFiletime:close.creationFiletime,session:2,originalHandleVerified:true};
    const terminal={receiptSha256:close.terminalSha256,descriptorSha256:close.descriptorSha256,
        bindingSha256:close.bindingSha256,operation,reservation,request:close.request,nonce:close.nonce,slot,session:2,
        readbackVerified:true,receiptReadSha256:h("fixture readback"),continuationStartSha256:h("fixture continuation"),
        outcome:"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"};
    let exitVerified=true;
    return {start,close,permit,row,inputs,directory,original,terminal,setExit:value=>{exitVerified=value;}};
}
const lines=require("node:readline").createInterface({input:process.stdin,crlfDelay:Infinity});
let f,authority;
lines.on("line",raw=>{
    let result=null,reason=null;
    try{
        const args=JSON.parse(raw);
        if(args.command==="init"){
            f=fixture();
            Object.assign(f.row,{reservation:args.request.reservation,session:args.request.session});
            Object.assign(f.start,{reservation:args.request.reservation,session:args.request.session});
            Object.assign(f.close,args.request);
            Object.assign(f.original,args.identity);
            Object.assign(f.terminal,args.terminal);
            authority=openAuthority(f.inputs);
            authority.acquire();
            authority.consumeStart(authority.start(f.start,f.permit(f.start)),f.start);
            result=true;
        }else if(args.command==="authorize"){
            const signed=f.permit(args.deny?{...f.close,frameSha256:"0".repeat(64)}:f.close);
            result=authority.close(args.request,signed);
        }else if(args.command==="consume"){
            result=authority.consumeClose(args.permission,args.request);
        }else if(args.command==="release"){
            f.setExit(args.exitVerified===true);
            result=authority.release(args.proof);
        }else{
            throw Error("FIXTURE_COMMAND");
        }
    }catch(error){reason=error.message;}
    console.log(JSON.stringify({result,reason}));
});
lines.on("close",()=>{
    const exact=fs.realpathSync(scratch);
    assert.equal(path.dirname(exact).toLowerCase(),fs.realpathSync(__dirname).toLowerCase());
    assert.match(path.basename(exact),/^autorita-fixture-[A-Za-z0-9]+$/);
    fs.rmSync(exact,{recursive:true,force:true});
});