'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {openAuthority}=require('./autorita.cjs');
const {bindClaimStore,directoryIdentity}=require('../BKL046-MARS-DECam-Mandato-Differenziale-20261209/consumo.cjs');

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
    librarySha256:'bdb18a2c039cf7a8ca95340954db7b9b30d5d47550a80a2758a8f9e03fcafef0',
    profileFragmentSha256:'82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499',
    profileContractSha256:'fde318d71a14733c05f6aedaffc0891eeaa0849a4ce73c494409ccd3cf0d4986',
    timeBudgetSha256:h(fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-Scadenze-Native-20261209','budget.json')))};
const subjectRaw=raw({schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V3',operation,host,launcherComplete:true,...program});
const subjectSha256=h(subjectRaw);
const review={schema:'DECAM_ORION_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
const arbRaw=signer({...review,role:'ARB'},'arb');
const rqRaw=signer({...review,role:'RQ',arbSha256:h(arbRaw)},'rq');
const nonces=()=>crypto.randomBytes(16).toString('hex');
function fixture(directory,readReservation){
    const claimStore=bindClaimStore(directory,directoryIdentity(directory));
    const sessionNonce=nonces();
    const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+170000};
    const enrollmentRaw=signer({schema:'DECAM_ORION_NATIVE_ENROLLMENT_V1',operation,host,subjectSha256,
        arbSha256:h(arbRaw),rqSha256:h(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
    const ownerRaw=signer({schema:'DECAM_ORION_OPERATOR_GRANT_V1',enrollmentSha256:h(enrollmentRaw),operation,sessionNonce,
        actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
    const inputs={trustRaw,trustSha256:h(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
        readReservation,claimStore,readOriginal:()=>null,readTerminal:()=>null,
        verifyExit:()=>false,installedEvidenceSha256:program.evidenceSha256,installedLauncherSha256:program.launcherSha256,
        installedPixInsightSha256:program.pixInsightSha256,installedR4ManifestSha256:program.r4ManifestSha256,
        installedCurrentSha256:program.currentSha256,installedLibrarySha256:program.librarySha256,
        installedProfileFragmentSha256:program.profileFragmentSha256,
        installedProfileContractSha256:program.profileContractSha256,installedTimeBudgetSha256:program.timeBudgetSha256};
    const permit=(body,expiresAtMs=time.expiresAtMs)=>signer({schema:'DECAM_ORION_ACTION_PERMIT_V1',...body,
        sessionNonce,operatorGrantSha256:h(ownerRaw),...time,expiresAtMs},'operator');
    return {permit,inputs,sessionNonce};
}

const {makeIssuer}=require('./firmatario.cjs');
const {bindCustodiedSigner}=require('./custodia.cjs');
const {observePreparedStart}=require('./materiale.cjs');
const custodyFile='O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs';
assert.equal(h(fs.readFileSync(custodyFile)),'04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(custodyFile);
const python=process.argv[3],sid=process.argv[4];
const operatorPublicKeySha256=h(keys.operator.publicKey.export({format:'der',type:'spki'}));
const keyCustody=bindKeyCustody({python,sid,publicKeySha256:operatorPublicKeySha256});
const sealed=keyCustody.seal(keys.operator.privateKey);
const library=fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-Profilo-Nativo-Differenziale-20261209','finali','libreria.js'));
const fragment=fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203','decam-fragment.xspd'));
assert.equal(h(library),program.librarySha256);
assert.equal(h(fragment),program.profileFragmentSha256);
const scratch=fs.mkdtempSync('O:/decam-issuer-v3-');

function setup(){
    const root=fs.mkdtempSync(path.join(scratch,'run-'));
    const row={operation,reservation:crypto.randomUUID(),session:2,request:'issuer-witness',nonce:nonces(),
       originalParentPid:421,activeSha256:'a'.repeat(64),originalSha256:'b'.repeat(64),
       currentSha256:program.currentSha256,r4ManifestSha256:program.r4ManifestSha256};
    const directory=path.join(root,row.reservation);
    const claims=path.join(root,'claims');
    const actions=path.join(root,'actions');
    for(const child of [directory,claims,actions])fs.mkdirSync(child);
    const f=fixture(claims,()=>({...row}));
    const pi='C:\\Program Files\\PixInsight\\bin\\PixInsight.exe';
    const temp=path.join('\\\\172.30.246.1\\DSG-K-Work$\\BKL046-archivi-scientifici\\decam-scratch',row.reservation);
    const authorityRow={parentPid:row.originalParentPid,currentSha256:row.currentSha256,
        activeSha256:row.activeSha256,originalSha256:row.originalSha256};
    const manifest={argv:[pi,'--new=221','--automation-mode','--no-startup-check-updates',
                  '--startup-script='+path.join(directory,'decam-orion-startup.js')],cwd:directory,
        authority:authorityRow,tempEnvironment:{TEMP:temp,TMP:temp},librarySha256:program.librarySha256,
        planSha256:program.descriptorSha256,reviewSha256:program.evidenceSha256,
        installedRuntimeSha256:program.pixInsightSha256,profileContractSha256:program.profileContractSha256,
        timeBudgetSha256:program.timeBudgetSha256,profileFragment:{path:path.join(directory,'decam-fragment.xspd'),
            sha256:program.profileFragmentSha256,byteLength:fragment.length}};
    const input={authority:authorityRow,plan:{descriptorSha256:program.descriptorSha256,nonce:row.nonce,
        scope:{operation,reservation:row.reservation,session:row.session,request:row.request}}};
    const manifestRaw=raw(manifest);
    const entry=Buffer.concat([Buffer.from('#engine v8\n'),library,Buffer.from('\nrunDecamDifferentialEntry('),
        raw(input),Buffer.from(');\n')]);
    fs.writeFileSync(path.join(directory,'launch-binding.json'),manifestRaw,{flag:'wx'});
    fs.writeFileSync(path.join(directory,'decam-orion-startup.js'),entry,{flag:'wx'});
    fs.writeFileSync(path.join(directory,'decam-fragment.xspd'),fragment,{flag:'wx'});
    const start={action:'START_NATIVE',operation,reservation:row.reservation,session:row.session,slot,
        bindingSha256:h(manifestRaw),entrySha256:h(entry)};
    const close={action:'CLOSE_NATURAL',operation,reservation:row.reservation,session:row.session,slot,
        bindingSha256:start.bindingSha256,descriptorSha256:program.descriptorSha256,nonce:row.nonce,request:row.request,
        terminalSha256:'5'.repeat(64),frameSha256:'6'.repeat(64),pid:123,hwnd:467,creationFiletime:'134413000000000057'};
    const terminal={...close,receiptSha256:close.terminalSha256,originalHandleVerified:true};
    const authority=openAuthority({...f.inputs,readOriginal:()=>terminal,readTerminal:()=>terminal,verifyExit:()=>true});
    authority.acquire();
    const readClaim=()=>{
        const {schema,...claim}=JSON.parse(fs.readFileSync(path.join(claims,f.sessionNonce+'.json')));
        assert.equal(schema,'DECAM_ORION_ENROLLMENT_CONSUMED_V1');
        return claim;
    };
    const use=bindCustodiedSigner({bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256:h(sealed),
        readSealedBlob:()=>sealed,expectedEnrollmentNonce:f.sessionNonce,expectedOperatorGrantSha256:h(f.inputs.ownerRaw)});
    let signCount=0,drift=false;
    const options={chain:f.inputs,readClaim,readReservation:()=>({...row}),
        readPreparedStart:()=>observePreparedStart({root,scope:row,program,leaseLive:()=>true}),
        readCloseTarget:()=>({...terminal,originalParentPid:row.originalParentPid,startPermitConsumed:true}),
        actionStore:bindClaimStore(actions,directoryIdentity(actions)),
        signCustodied(payload){signCount++;const sig=use(payload);if(drift)row.activeSha256='0'.repeat(64);return sig;}};
    return {start,close,authority,issuer:makeIssuer(options),options,directory,actions,
        signCount:()=>signCount,induceDrift:()=>{drift=true;}};
}

function acceptStart(f){
    const permit=f.authority.start(f.start,f.issuer(f.start));
    assert.equal(f.authority.consumeStart(permit,f.start),true);
}
const cases=[];
function test(name,check){check(setup());cases.push(name);}
try{
    test('custodied-start-and-close',f=>{
        acceptStart(f);
        const response=f.authority.close(f.close,f.issuer(f.close));
        assert.equal(f.authority.consumeClose(response,f.close),true);
        assert.equal(f.signCount(),2);
        assert.equal(fs.readdirSync(f.actions).length,2);
    });
    test('fragment-drift-before-signature',f=>{
        fs.appendFileSync(path.join(f.directory,'decam-fragment.xspd'),'\n');
        assert.throws(()=>f.issuer(f.start),/DECAM_PREPARED_FRAGMENT/);
        assert.equal(f.signCount(),0);
    });
    test('startup-library-drift-before-signature',f=>{
        const file=path.join(f.directory,'decam-orion-startup.js');
        const changed=fs.readFileSync(file);
        changed[20]^=1;
        fs.writeFileSync(file,changed);
        assert.throws(()=>f.issuer(f.start),/DECAM_PREPARED_LIBRARY/);
        assert.equal(f.signCount(),0);
    });
    test('action-replay-after-recreating-issuer',f=>{
        acceptStart(f);
        assert.throws(()=>makeIssuer(f.options)(f.start),/MARS_CLAIM_ALREADY_CONSUMED/);
        assert.equal(f.signCount(),1);
    });
    test('different-closure-frame',f=>{
        acceptStart(f);
        assert.throws(()=>f.issuer({...f.close,frameSha256:'0'.repeat(64)}),/DECAM_ISSUER_CLOSE_SCOPE/);
        assert.equal(f.signCount(),1);
    });
    test('lease-drifts-during-signing',f=>{
        f.induceDrift();
        assert.throws(()=>f.issuer(f.start),/DECAM_PREPARED_BOUND_ENTRY|DECAM_ISSUER_DRIFT_AFTER_SIGN/);
        assert.equal(f.signCount(),1);
        assert.equal(fs.readdirSync(f.actions).length,1);
    });
    console.log(JSON.stringify({cases,actualDpapiCurrentUser:true,actualEd25519Signatures:true,
        sealedKeyWritten:false,serviceAccountQualified:false,scopeObservationsSimulated:true,
        activeCanonicalAccess:false,pixInsightStarted:false},null,2));
}finally{
    sealed.fill(0);
    for(const entry of fs.readdirSync(scratch)) {
        const root=path.join(scratch,entry);
        for(const leaf of fs.readdirSync(root)) {
            const directory=path.join(root,leaf);
            for(const file of fs.readdirSync(directory)) fs.unlinkSync(path.join(directory,file));
            fs.rmdirSync(directory);
        }
        fs.rmdirSync(root);
    }
    fs.rmdirSync(scratch);
}

