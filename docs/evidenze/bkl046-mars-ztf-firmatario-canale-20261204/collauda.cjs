'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const authorityPath=path.join(__dirname,'autorita.cjs');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(authorityPath)).digest('hex'),
    '9cab4ebdbf2460379e88d7bf26f3076279246e528b99a676885a11286a0c1caf');
const {openAuthority}=require(authorityPath);
const issuerPath=path.join(__dirname,'firmatario.cjs');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(issuerPath)).digest('hex'),
    '96c1e2f8b88c2eed4f4a4e591a62949c09b2c6c532a6b5351334e4c37f969dfe');
const {makeIssuer}=require(issuerPath);
const {bindCustodiedSigner}=require('./custodia.cjs');
const custodyPath='O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs';
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(custodyPath)).digest('hex'),
    '04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(custodyPath);
const python=process.argv[3],sid=process.argv[4];
const store=path.join(__dirname,'consumo.cjs');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(store)).digest('hex'),
    'c853cf61dae3cd27fa04de19cfa3e445f0cf0a33d1955a106b4e29edc8677939');
const {bindClaimStore,directoryIdentity}=require(store);
const scratch=fs.mkdtempSync('O:/BKL046-autorita-decam-fixture-');
const operation='BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC';
const host='DSG-SHARED';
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
const program={launcherSha256:h(fs.readFileSync(process.argv[2])),
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    descriptorSha256:'4cbb288ec7fd82641ba0ddad7d8482d89255f62feff4400ceb112f9b23a4cd71',slot,evidenceSha256:'8097338363ea090877efb3e14986228e291e49f2baacbae72120e331464b1ca9'};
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
    const inputs={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation:()=>({...row}),claimStore,readOriginal:()=>({...original}),readTerminal:()=>({...terminal}),
        verifyExit:()=>exitVerified,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256};
    const start={action:'START_NATIVE',operation,reservation,session:2,slot,bindingSha256:'c'.repeat(64),entrySha256:'d'.repeat(64)};
    const close={action:'CLOSE_NATURAL',operation,reservation,slot,bindingSha256:start.bindingSha256,
        descriptorSha256:program.descriptorSha256,pid:522,hwnd:7133,creationFiletime:'134400010000000000',
        request:'test-request',nonce:nonces(),session:2,terminalSha256:'e'.repeat(64),frameSha256:'f'.repeat(64)};
    const permit=body=>signer({schema:'ZTF_SCIENCE_ACTION_PERMIT_V1',...body,sessionNonce,operatorGrantSha256:h(ownerRaw),...time},'operator');
    const original={pid:close.pid,hwnd:close.hwnd,creationFiletime:close.creationFiletime,session:2,originalHandleVerified:true};
    const terminal={receiptSha256:close.terminalSha256,descriptorSha256:close.descriptorSha256,
        bindingSha256:close.bindingSha256,operation,reservation,request:close.request,nonce:close.nonce,slot,session:2,
        readbackVerified:true,receiptReadSha256:h("fixture read"),continuationStartSha256:h("fixture consent"),
        outcome:"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"};
    let exitVerified=true;
    return {start,close,permit,row,inputs,directory,original,terminal,sessionNonce,ownerRaw,enrollmentRaw};
}
const states=[];
const operatorPublicKeySha256=h(keys.operator.publicKey.export({format:'der',type:'spki'}));
const custody=bindKeyCustody({python,sid,publicKeySha256:operatorPublicKeySha256});
const blob=custody.seal(keys.operator.privateKey);

function setup(){
    const f=fixture();
    const authority=openAuthority(f.inputs);
    authority.acquire();
    const capture=JSON.parse(fs.readFileSync(path.join(f.directory,f.sessionNonce+'.json')));
    delete capture.schema;
    const directory=path.join(f.directory,'signed');
    fs.mkdirSync(directory);
    const actionStore=bindClaimStore(directory,directoryIdentity(directory));
    let observedBlob=blob;
    let signCount=0,onSign=null;
    const config={bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256:h(blob),
                  readSealedBlob:()=>observedBlob,expectedEnrollmentNonce:f.sessionNonce,
                  expectedOperatorGrantSha256:h(f.ownerRaw)};
    const sign=bindCustodiedSigner(config);
    const options={chain:f.inputs,readClaim:()=>capture,readReservation:()=>({...f.row}),
        readPreparedStart:()=>({reservation:f.row.reservation,originalParentPid:f.row.originalParentPid,
                                entrySha256:f.start.entrySha256,bindingSha256:f.start.bindingSha256}),
        readCloseTarget:()=>({...f.close,originalParentPid:f.row.originalParentPid,originalHandleVerified:true,
                              startPermitConsumed:true}),
        readTerminal:()=>({...f.terminal}),
        actionStore,signCustodied(raw){
            signCount++;
            const result=sign(raw);
            if(onSign!==null)onSign();
            return result;
        } };
    return {f,authority,issuer:makeIssuer(options),config,signCount:()=>signCount,
            replaceBlob:value=>{observedBlob=value;},onSignature:callback=>{onSign=callback;}};
}

function verifyCase(name,test){test(setup());states.push(name);}
try {
    verifyCase('dpapi-start-and-close',({f,authority,issuer,signCount})=>{
        const start=authority.start(f.start,issuer(f.start));
        assert(authority.consumeStart(start,f.start));
        const close=authority.close(f.close,issuer(f.close));
        assert(authority.consumeClose(close,f.close));
        assert.equal(signCount(),2);
    });
    verifyCase('missing-terminal-readback',({f,authority,issuer,signCount})=>{
        assert(authority.consumeStart(authority.start(f.start,issuer(f.start)),f.start));
        f.terminal.readbackVerified=false;
        assert.throws(()=>issuer(f.close),/ZTF_ISSUER_TERMINAL_READBACK/);
        assert.equal(signCount(),1);
    });
    verifyCase('terminal-scope-mismatch',({f,authority,issuer,signCount})=>{
        assert(authority.consumeStart(authority.start(f.start,issuer(f.start)),f.start));
        f.terminal.receiptSha256=h("foreign receipt");
        assert.throws(()=>issuer(f.close),/ZTF_ISSUER_TERMINAL_SCOPE/);
        assert.equal(signCount(),1);
    });
    verifyCase('terminal-drift-during-dpapi',({f,authority,issuer,onSignature})=>{
        assert(authority.consumeStart(authority.start(f.start,issuer(f.start)),f.start));
        onSignature(()=>{f.terminal.receiptReadSha256=h("foreign confirmation");});
        assert.throws(()=>issuer(f.close),/ZTF_ISSUER_DRIFT_AFTER_SIGN/);
        assert.throws(()=>issuer(f.close),/ZTF_ISSUER_FENCED/);
    });
    verifyCase('changed-blob',({issuer,f,replaceBlob})=>{
        const mutated=Buffer.from(blob);mutated[0]^=1;replaceBlob(mutated);
        assert.throws(()=>issuer(f.start),/ZTF_KEY_BLOB_PIN/);
    });
    verifyCase('wrong-public-key-context',({config,f})=>{
        const wrong=bindCustodiedSigner({...config,operatorPublicKeySha256:h(keys.rq.publicKey.export({format:'der',type:'spki'}))});
        const permit=JSON.parse(f.permit(f.start));
        assert.throws(()=>wrong(Buffer.from(canonical(permit.body))),/PJSR_KEY_/);
    });
    verifyCase('unrelated-action',({config,f})=>{
        const bound=bindCustodiedSigner(config);
        const permit=JSON.parse(f.permit(f.start));
        assert.throws(()=>bound(Buffer.from(canonical({...permit.body,action:'RELEASE'}))),/ZTF_KEY_PAYLOAD_SCOPE/);
    });
    verifyCase('unrelated-enrollment',({config,f})=>{
        const bound=bindCustodiedSigner(config);
        const permit=JSON.parse(f.permit(f.start));
        assert.throws(()=>bound(Buffer.from(canonical({...permit.body,sessionNonce:'0'.repeat(32)}))),/ZTF_KEY_PAYLOAD_SCOPE/);
    });
    verifyCase('duplicate-action-field',({config,f})=>{
        const bound=bindCustodiedSigner(config);
        const permit=JSON.parse(f.permit(f.start));
        const raw=canonical(permit.body).replace('"action":','"action":"CLOSE_NATURAL","action":');
        assert.throws(()=>bound(Buffer.from(raw)),/ZTF_KEY_PAYLOAD_SCOPE/);
    });
    console.log(JSON.stringify({cases:states,win32DpapiCurrentUser:true,actualSignerAndVerifier:true,
        ephemeralKey:true,privateKeyWritten:false,serviceAccountTested:false,
        canonicalAdmissionRequested:false,pixInsightStarted:false}));
} finally {
    blob.fill(0);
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