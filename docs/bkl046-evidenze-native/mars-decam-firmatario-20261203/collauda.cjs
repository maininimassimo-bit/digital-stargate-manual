'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority}=require('./autorita.cjs');
const {makeIssuer}=require('./firmatario.cjs');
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
    return {start,close,permit,row,inputs,directory,original,terminal,sessionNonce,ownerRaw,enrollmentRaw};
}
const cases=[];
function setup(){
    const f=fixture();
    const authority=openAuthority(f.inputs);
    authority.acquire();
    const claimFile=path.join(f.directory,f.sessionNonce+'.json');
    const captured=JSON.parse(fs.readFileSync(claimFile));
    delete captured.schema;
    const directory=path.join(f.directory,'signed');
    fs.mkdirSync(directory);
    const actionStore=bindClaimStore(directory,directoryIdentity(directory));
    let signCount=0;
    const observations={
        claim:captured,
        prepared:{reservation:f.row.reservation,originalParentPid:f.row.originalParentPid,
                  entrySha256:f.start.entrySha256,bindingSha256:f.start.bindingSha256},
        close:{...f.close,originalParentPid:f.row.originalParentPid,originalHandleVerified:true,startPermitConsumed:false},
    };
    const options={chain:f.inputs,readClaim:()=>observations.claim,readReservation:()=>({...f.row}),
        readPreparedStart:()=>observations.prepared,readCloseTarget:()=>observations.close,actionStore,
        signCustodied(raw){
            signCount++;
            return crypto.sign(null,raw,keys.operator.privateKey);
        },
    };
    return {f,authority,observations,options,issuer:makeIssuer(options),signCount:()=>signCount};
}

function start({f,authority,issuer}){
    const packet=issuer(f.start);
    const permit=authority.start(f.start,packet);
    assert(authority.consumeStart(permit,f.start));
}
function check(name,test){test(setup());cases.push(name);}
try {
    check('valid',s=>{
        start(s);
        const {authority,f,issuer,observations}=s;
        observations.close.startPermitConsumed=true;
        const permit=authority.close(f.close,issuer(f.close));
        assert(authority.consumeClose(permit,f.close));
        const proof=Object.fromEntries(['reservation','terminalSha256','frameSha256','pid','creationFiletime'].map(k=>[k,f.close[k]]));
        assert.equal(authority.release({...proof,exitCode:0,windowGone:true,originalHandleVerified:true}).action,'RELEASE');
        assert.equal(s.signCount(),2);
    });
    check('wrong-review-before-key-access',s=>{
        assert.throws(()=>makeIssuer({...s.options,chain:{...s.f.inputs,installedEvidenceSha256:'0'.repeat(64)}}),/MARS_AUTH_SUBJECT_SCOPE/);
        assert.equal(s.signCount(),0);
    });
    check('missing-claim',s=>{
        s.observations.claim=null;
        assert.throws(()=>s.issuer(s.f.start),/DECAM_ISSUER_ENROLLMENT_CLAIM/);
        assert.equal(s.signCount(),0);
    });
    check('tampered-start',s=>{
        assert.throws(()=>s.issuer({...s.f.start,entrySha256:'0'.repeat(64)}),/DECAM_ISSUER_START_SCOPE/);
        assert.equal(s.signCount(),0);
    });
    check('tampered-close',s=>{
        start(s);
        s.observations.close.startPermitConsumed=true;
        assert.throws(()=>s.issuer({...s.f.close,terminalSha256:'0'.repeat(64)}),/DECAM_ISSUER_CLOSE_SCOPE/);
        assert.equal(s.signCount(),1);
    });
    check('close-before-start-consumed',s=>{
        s.issuer(s.f.start);
        assert.throws(()=>s.issuer(s.f.close),/DECAM_ISSUER_CLOSE_OBSERVATION/);
        assert.equal(s.signCount(),1);
    });
    check('claim-survives-signer-restart',s=>{
        s.issuer(s.f.start);
        assert.throws(()=>makeIssuer(s.options)(s.f.start),/MARS_CLAIM_ALREADY_CONSUMED/);
        assert.equal(s.signCount(),1);
    });
    check('cancelled-request-before-key-access',s=>{
        const signal=AbortSignal.abort();
        assert.throws(()=>s.issuer(s.f.start,signal),/DECAM_ISSUER_EXPIRED/);
        assert.equal(s.signCount(),0);
    });
    check('lease-drift-across-permits',s=>{
        start(s);
        s.observations.close.startPermitConsumed=true;
        s.f.row.originalSha256='0'.repeat(64);
        assert.throws(()=>s.issuer(s.f.close),/DECAM_ISSUER_R4_DRIFT/);
        assert.equal(s.signCount(),1);
    });
    check('drift-while-signing-burns-claim',s=>{
        const signer=makeIssuer({...s.options,signCustodied(raw){
            const signature=s.options.signCustodied(raw);
            s.f.row.activeSha256='0'.repeat(64);
            return signature;
        }});
        assert.throws(()=>signer(s.f.start),/DECAM_ISSUER_DRIFT_AFTER_SIGN/);
        assert.throws(()=>makeIssuer(s.options)(s.f.start),/MARS_CLAIM_ALREADY_CONSUMED/);
        assert.equal(s.signCount(),1);
    });
    check('unexpected-custody-public-key',s=>{
        const wrong=makeIssuer({...s.options,signCustodied:raw=>crypto.sign(null,raw,keys.rq.privateKey)});
        assert.throws(()=>wrong(s.f.start),/DECAM_ISSUER_SIGNATURE/);
    });
    console.log(JSON.stringify({cases,persistentNtfsActionClaims:true,verificationAndIssuanceComposed:true,
        ephemeralEd25519Keys:true,custodyServiceInstalled:false,productionAttestation:false,
        canonicalAdmissionRequested:false,pixInsightStarted:false}));
}finally{
    for(const entry of fs.readdirSync(scratch)) {
        const directory=path.join(scratch,entry);
        for(const leaf of fs.readdirSync(directory)) {
            const item=path.join(directory,leaf);
            if(fs.lstatSync(item).isDirectory()) {
                for(const child of fs.readdirSync(item)) fs.unlinkSync(path.join(item,child));
                fs.rmdirSync(item);
            } else fs.unlinkSync(item);
        }
        fs.rmdirSync(directory);
    }
    fs.rmdirSync(scratch);
}