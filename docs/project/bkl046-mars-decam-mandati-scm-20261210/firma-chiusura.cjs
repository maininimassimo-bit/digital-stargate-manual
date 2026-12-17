'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const {createInterface}=require('node:readline');
const {makeIssuer}=require('./firmatario.cjs');
const {openAuthority}=require('./autorita.cjs');
const {bindKeyCustody}=require('./chiave.cjs');
const {bindCustodiedSigner}=require('./custodia.cjs');

const [python,sid,fixtureNonce,observerSid,bindingPin]=process.argv.slice(2);
const input=createInterface({input:process.stdin,crlfDelay:Infinity});
const lines=input[Symbol.asyncIterator]();
async function receive(){
    const row=await lines.next();
    assert(!row.done&&Buffer.byteLength(row.value)<16384);
    return JSON.parse(row.value);
}
async function main(){
const {ticket,windowProof,observerPublic}=await receive();
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
function canonical(value){
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}
const raw=value=>Buffer.from(canonical(value));
const nonce=()=>crypto.randomBytes(16).toString('hex');
const roles=['arb','rq','deployment','operator','observer'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const publicDer=role=>keys[role].publicKey.export({format:'der',type:'spki'});
const observerDer=Buffer.from(observerPublic,'base64');
const trust={...Object.fromEntries(roles.map(role=>[role,publicDer(role).toString('base64')])),observer:observerPublic};
const trustRaw=raw({schema:'DECAM_ORION_ROLE_TRUST_V2',...trust});
const sign=(body,role)=>raw({body,signature:crypto.sign(null,raw(body),keys[role].privateKey).toString('base64')});
const operation='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',host='DSG-SHARED',slot=221;
const program={
    launcherSha256:hash(fs.readFileSync(__filename)),slot,
    pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
    r4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
    currentSha256:'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd',
    descriptorSha256:'44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a',
    evidenceSha256:'9501c2a3fe6090b5942b7ec6d7de555398abf609af764d553a7ff7268a84c35c',
    librarySha256:'bdb18a2c039cf7a8ca95340954db7b9b30d5d47550a80a2758a8f9e03fcafef0',
    profileFragmentSha256:'82b7946636ba3be29ae988c9a6af231d88de3f4bb9e0b997ac6fb10e1b34f499',
    profileContractSha256:'fde318d71a14733c05f6aedaffc0891eeaa0849a4ce73c494409ccd3cf0d4986',
    timeBudgetSha256:'998ce826a46bb0a04d09f0d49f7811d2403cc8f66333880b6730767d90c8474f',
    observerKeySha256:hash(observerDer),observerManifestSha256:hash(fs.readFileSync(path.join(__dirname,'broker_pipe.py')))
};
const subjectRaw=raw({schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V4',operation,host,launcherComplete:true,...program});
const subjectSha256=hash(subjectRaw);
const review={schema:'DECAM_ORION_REVIEW_V1',operation,subjectSha256,decision:'APPROVED'};
const arbRaw=sign({...review,role:'ARB'},'arb');
const rqRaw=sign({...review,role:'RQ',arbSha256:hash(arbRaw)},'rq');
const sessionNonce=nonce();
const time={notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()+60000};
const enrollmentRaw=sign({schema:'DECAM_ORION_NATIVE_ENROLLMENT_V2',operation,host,subjectSha256,
    arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),...program,...time,sessionNonce,operatorPublic:trust.operator},'deployment');
const ownerRaw=sign({schema:'DECAM_ORION_OPERATOR_GRANT_V1',enrollmentSha256:hash(enrollmentRaw),operation,sessionNonce,
    actions:['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'],maxStarts:1,...time},'operator');
const expectedClaim={operation,sessionNonce,enrollmentSha256:hash(enrollmentRaw),operatorGrantSha256:hash(ownerRaw),
    subjectSha256};
let r4Samples=0;
function readLease(){
    const observed=spawnSync(python,['-I','-S','-B',path.join(__dirname,'testimone.py'),'read-live',
        fixtureNonce,observerSid,bindingPin],{timeout:5000,maxBuffer:16384,windowsHide:true});
    assert.equal(observed.status,0,observed.stderr.toString());
    const row=JSON.parse(observed.stdout);
    assert.equal(row.operation,operation);
    assert.equal(row.currentSha256,program.currentSha256);
    assert.equal(row.r4ManifestSha256,program.r4ManifestSha256);
    r4Samples++;
    return row;
}
const row=readLease();
assert.equal(windowProof.proofVerified,true);
for(const name of ['reservation','pid','hwnd','session','creationFiletime','frameSha256'])
    assert.equal(windowProof[name],ticket[name]);
for(const name of ['operation','reservation','session','originalParentPid'])
    assert.equal(ticket[name],row[name]);
const common={operation,reservation:row.reservation,session:row.session,slot};
const start={...common,action:'START_NATIVE',bindingSha256:ticket.bindingSha256,entrySha256:'d'.repeat(64)};
const close={...common,action:'CLOSE_NATURAL',bindingSha256:start.bindingSha256,
    descriptorSha256:program.descriptorSha256,terminalSha256:ticket.terminalSha256,frameSha256:ticket.frameSha256,
    request:ticket.request,nonce:ticket.nonce,pid:ticket.pid,hwnd:ticket.hwnd,creationFiletime:ticket.creationFiletime};
let consumed=false;
const claims=new Set();
const claimStore={claim(value){
    assert(!claims.has(value.sessionNonce),'FIXTURE_DUPLICATE_CLAIM');
    claims.add(value.sessionNonce);
    return {sessionNonce:value.sessionNonce,recordSha256:hash(raw(value))};
}};
const terminal={...close,originalHandleVerified:true,receiptSha256:close.terminalSha256};
const installed=Object.fromEntries(Object.entries(program)
    .filter(([name])=>!['descriptorSha256','observerKeySha256','slot'].includes(name))
    .map(([name,value])=>['installed'+name[0].toUpperCase()+name.slice(1),value]));
let observedExit;
const chain={...installed,trustRaw,trustSha256:hash(trustRaw),subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
    readReservation:readLease,claimStore,readOriginal:()=>terminal,readTerminal:()=>terminal,
    verifyExit:proof=>observedExit&&canonical(proof)===canonical(observedExit)};
const operatorPublicKeySha256=hash(publicDer('operator'));
const custody=bindKeyCustody({python,sid,publicKeySha256:operatorPublicKeySha256});
const protectedKey=custody.seal(keys.operator.privateKey);
keys.operator.privateKey=null;
try {
    let signCount=0;
    const sealedBlobSha256=hash(protectedKey);
    const configuration={bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256,
        expectedEnrollmentNonce:sessionNonce,expectedOperatorGrantSha256:hash(ownerRaw)};
    const signing=bindCustodiedSigner({...configuration,readSealedBlob:()=>protectedKey});
    const authority=openAuthority(chain);
    const claim=authority.acquire();
    const issue=makeIssuer({
        chain,readClaim:()=>expectedClaim,readReservation:readLease,
        readPreparedStart:()=>({...start,originalParentPid:row.originalParentPid,
            timeBudgetSha256:program.timeBudgetSha256,profileFragmentSha256:program.profileFragmentSha256,
            profileContractSha256:program.profileContractSha256,librarySha256:program.librarySha256}),
        readCloseTarget:()=>({...terminal,startPermitConsumed:consumed,originalParentPid:row.originalParentPid}),
        actionStore:claimStore,
        signCustodied(value){signCount++;return signing(value);}
    });
    const startPacket=issue(start);
    const publicChain=Object.fromEntries(Object.entries(chain)
        .filter(([,value])=>Buffer.isBuffer(value)||typeof value==='string')
        .map(([name,value])=>[name,Buffer.isBuffer(value)?value.toString('base64'):value]));
    const startHash=hash(startPacket);
    console.log(JSON.stringify({chain:publicChain,claim,start,close,startPacket:JSON.parse(startPacket)}));
    assert.deepEqual(await receive(),{startAck:startHash});
    assert(authority.consumeStart(authority.start(start,startPacket),start));
    consumed=true;
    const closePacket=issue(close);
    assert(authority.consumeClose(authority.close(close,closePacket),close));
    assert.equal(signCount,2);
    assert.equal(claims.size,3);
    const startBody=JSON.parse(startPacket).body;
    const corrupted=Buffer.from(protectedKey);
    try {
        corrupted[0]^=1;
        const replaced=bindCustodiedSigner({...configuration,readSealedBlob:()=>corrupted});
        assert.throws(()=>replaced(raw(startBody)),/DECAM_KEY_BLOB_PIN/);
        assert.throws(()=>signing(raw({...startBody,sessionNonce:'0'.repeat(32)})),/DECAM_KEY_PAYLOAD_SCOPE/);
    } finally {corrupted.fill(0);}
    assert.throws(()=>issue(close),/DECAM_ISSUER_ORDER/);
    const output=[startPacket,closePacket].map(packet=>JSON.parse(packet));
    assert(r4Samples>=8);
    console.log(JSON.stringify({schema:'BKL046_DECAM_SCM_LIVE_CLOSE_FIXTURE_V1',
        operatorPublic:trust.operator,publicAttestationOnly:true,ephemeralKey:true,protectedKeyWritten:false,
        actualDpapiCurrentUser:true,actualSignerV4:true,actualReplicaReadbacks:r4Samples,signatureCount:signCount,
        simulatedPreparedMaterial:true,windowProofSha256:windowProof.packetSha256,
        blobChangeRejected:true,foreignEnrollmentRejected:true,repeatRejected:true,closePacket:output[1]}));
    observedExit=await receive();
    const grant=authority.release(observedExit);
    assert.deepEqual(grant,{action:'RELEASE',reservation:close.reservation,claimSha256:claim.claimSha256});
    assert.throws(()=>authority.release(observedExit),/MARS_AUTH_ORDER/);
    console.log(JSON.stringify({grant,replayRejected:true,r4Samples}));
} finally {
    protectedKey.fill(0);
}
}

main().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>input.close());
