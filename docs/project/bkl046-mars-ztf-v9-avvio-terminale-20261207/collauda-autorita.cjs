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
    const inputs={installedDescriptorRaw,validatedLaunchBindingSha256:'c'.repeat(64),validatedStartupScriptSha256:startupPin,trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation:()=>({...row}),claimStore,readOriginal:()=>({...original}),readTerminal:()=>({...terminal}),
        verifyExit:()=>exitVerified,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256};
    const start={action:'START_NATIVE',operation,reservation,session:2,slot,bindingSha256:'c'.repeat(64),entrySha256:descriptor.pjsrSha256,startupScriptSha256:startupPin};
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
const cases=[];
function running(f){
    const authority=openAuthority(f.inputs);
    authority.acquire();
    const start=authority.start(f.start,f.permit(f.start));
    assert(authority.consumeStart(start,f.start));
    assert(authority.assertRunning(f.start.reservation));
    return authority;
}
function exiting(f,authority){
    const close=authority.close(f.close,f.permit(f.close));
    assert(authority.consumeClose(close,f.close));
    const proof=Object.fromEntries(['reservation','terminalSha256','frameSha256','pid','creationFiletime'].map(k=>[k,f.close[k]]));
    return {...proof,exitCode:0,windowGone:true,originalHandleVerified:true};
}
function test(name,check){check(fixture());cases.push(name);}
try {
    test('altered-installed-descriptor',f=>{
        const changed=raw({...descriptor,staticPlanSha256:'0'.repeat(64)});
        assert.throws(()=>openAuthority({...f.inputs,installedDescriptorRaw:changed}),/MARS_AUTH_V9_DESCRIPTOR_PIN/);
    });
    test('prior-ztf-descriptor-with-valid-review-signatures',f=>{
        const subjectRaw=raw({schema:'ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',operation,host,launcherComplete:true,
            ...program,descriptorSha256:'4cbb288ec7fd82641ba0ddad7d8482d89255f62feff4400ceb112f9b23a4cd71'});
        const subjectSha256=h(subjectRaw);
        const arbRaw=signer({...review,role:'ARB',subjectSha256},'arb');
        const rqRaw=signer({...review,role:'RQ',subjectSha256,arbSha256:h(arbRaw)},'rq');
        assert.throws(()=>openAuthority({...f.inputs,subjectRaw,subjectSha256,arbRaw,rqRaw}),/MARS_AUTH_SUBJECT_SCOPE/);
        assert.equal(fs.readdirSync(f.directory).length,0);
    });
    test('valid',f=>{
        const authority=running(f);
        assert.equal(authority.release(exiting(f,authority)).action,'RELEASE');
    });
    test('enrollment-replay',f=>{
        running(f);
        assert.throws(()=>openAuthority(f.inputs).acquire(),/MARS_CLAIM_ALREADY_CONSUMED/);
    });
    test('historical-subject-domain',f=>{
        const prior=raw({schema:'DECAM_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',
            operation:'BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001',host,launcherComplete:true,...program});
        assert.throws(()=>openAuthority({...f.inputs,subjectRaw:prior,subjectSha256:h(prior)}),/MARS_AUTH_SUBJECT_SCOPE/);
    });
    test('wrong-descriptor',f=>{
        const prior=raw({schema:'ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',operation,host,launcherComplete:true,
            ...program,descriptorSha256:'0'.repeat(64)});
        assert.throws(()=>openAuthority({...f.inputs,subjectRaw:prior,subjectSha256:h(prior)}),/MARS_AUTH_SUBJECT_SCOPE/);
    });
    test('missing-readback',f=>{
        const authority=running(f);f.terminal.readbackVerified=false;
        assert.throws(()=>authority.close(f.close,f.permit(f.close)),/MARS_AUTH_CLOSE_TERMINAL_READBACK/);
    });
    test('readback-lost-after-permit',f=>{
        const authority=running(f);const packet=authority.close(f.close,f.permit(f.close));
        f.terminal.receiptReadSha256=null;
        assert.throws(()=>authority.consumeClose(packet,f.close),/MARS_AUTH_CLOSE_TERMINAL_READBACK/);
    });
    test('readback-drift-after-permit',f=>{
        const authority=running(f);const packet=authority.close(f.close,f.permit(f.close));
        f.terminal.receiptReadSha256=h("foreign receipt");
        assert.throws(()=>authority.consumeClose(packet,f.close),/MARS_AUTH_CLOSE_TERMINAL_READBACK_DRIFT/);
    });
    test('inconclusive-terminal',f=>{
        const authority=running(f);f.terminal.outcome="INCONCLUSIVE_MISSING_DIAGNOSTIC";
        assert.throws(()=>authority.close(f.close,f.permit(f.close)),/MARS_AUTH_CLOSE_TERMINAL_READBACK/);
    });
    test('wrong-review',f=>{
        assert.throws(()=>openAuthority({...f.inputs,rqRaw:signer({...review,role:'RQ',arbSha256:'0'.repeat(64)},'rq')}),
                      /MARS_AUTH_RQ_SCOPE/);
    });
    test('wrong-evidence',f=>{
        assert.throws(()=>openAuthority({...f.inputs,installedEvidenceSha256:'0'.repeat(64)}),/MARS_AUTH_V9_DESCRIPTOR_SCOPE/);
    });
    test('valid-signature-for-unapproved-pjsr-entry',f=>{
        const a=openAuthority(f.inputs);a.acquire();
        const different={...f.start,entrySha256:'0'.repeat(64)};
        assert.throws(()=>a.start(different,f.permit(different)),/MARS_AUTH_START_SCOPE/);
        assert.throws(()=>a.start(f.start,f.permit(f.start)),/MARS_AUTH_FENCED/);
    });
    test('valid-signature-for-unapproved-startup-script',f=>{
        const a=openAuthority(f.inputs);a.acquire();
        const different={...f.start,startupScriptSha256:crypto.createHash('sha256').update(fs.readFileSync(process.argv[3])).digest('hex')};
        assert.throws(()=>a.start(different,f.permit(different)),/MARS_AUTH_START_SCOPE/);
        assert.throws(()=>a.start(f.start,f.permit(f.start)),/MARS_AUTH_FENCED/);
    });
    test('wrong-start-signature-scope',f=>{
        const a=openAuthority(f.inputs);a.acquire();
        assert.throws(()=>a.start(f.start,f.permit({...f.start,entrySha256:'0'.repeat(64)})),/MARS_AUTH_ACTION_PACKET_SCOPE/);
    });
    test('start-replay',f=>{
        const a=openAuthority(f.inputs);a.acquire();
        const permit=a.start(f.start,f.permit(f.start));
        assert(a.consumeStart(permit,f.start));
        assert.throws(()=>a.consumeStart(permit,f.start),/MARS_AUTH_ORDER/);
    });
    test('original-hwnd-mismatch',f=>{
        const a=running(f);f.original.hwnd++;
        assert.throws(()=>a.close(f.close,f.permit(f.close)),/MARS_AUTH_CLOSE_ORIGINAL/);
    });
    test('different-terminal-after-close-issue',f=>{
        const a=running(f);const cp=a.close(f.close,f.permit(f.close));f.terminal.receiptSha256='0'.repeat(64);
        assert.throws(()=>a.consumeClose(cp,f.close),/MARS_AUTH_CLOSE_TERMINAL/);
    });
    test('signed-frame-substitution',f=>{
        const a=running(f);
        assert.throws(()=>a.close(f.close,f.permit({...f.close,frameSha256:'0'.repeat(64)})),/MARS_AUTH_ACTION_PACKET_SCOPE/);
    });
    test('lease-drift-after-close-issue',f=>{
        const a=running(f);const cp=a.close(f.close,f.permit(f.close));f.row.originalSha256='0'.repeat(64);
        assert.throws(()=>a.consumeClose(cp,f.close),/MARS_AUTH_RESERVATION_DRIFT/);
    });
    test('refuse-unverified-exit',f=>{
        const a=running(f);const proof=exiting(f,a);f.setExit(false);
        assert.throws(()=>a.release(proof),/MARS_AUTH_EXIT_UNVERIFIED/);
    });
    test('different-exit-process',f=>{
        const a=running(f);const proof=exiting(f,a);
        assert.throws(()=>a.release({...proof,pid:proof.pid+1}),/MARS_AUTH_RELEASE_EXIT/);
    });
    test('close-permit-replay',f=>{
        const a=running(f);const cp=a.close(f.close,f.permit(f.close));a.consumeClose(cp,f.close);
        assert.throws(()=>a.consumeClose(cp,f.close),/MARS_AUTH_ORDER/);
    });
    console.log(JSON.stringify({cases,startupPin,fixtureSignatures:'Ephemeral Ed25519 keys',subjectSha256,
        actualARB:false,actualRQ:false,isolatedClaimStore:true,admissionRequested:false,pixInsightStarted:false}));
} finally {
    for(const entry of fs.readdirSync(scratch)) {
        const directory=path.join(scratch,entry);
        for(const leaf of fs.readdirSync(directory)) fs.unlinkSync(path.join(directory,leaf));
        fs.rmdirSync(directory);
    }
    fs.rmdirSync(scratch);
}