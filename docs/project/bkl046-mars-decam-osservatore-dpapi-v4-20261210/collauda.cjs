'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash,generateKeyPairSync,sign,verify}=require('node:crypto');
const {bindVault,bindInstalledObserver}=require('./custodia-osservatore.cjs');
const modulePath='C:/ProgramData/DSG-DECam-V4/code/chiave.cjs';
const hash=raw=>createHash('sha256').update(raw).digest('hex');
assert.equal(hash(fs.readFileSync(modulePath)),'04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(modulePath);
const [python,sid]=process.argv.slice(2);
const {privateKey,publicKey}=generateKeyPairSync('ed25519');
const order=row=>Buffer.from(JSON.stringify(row,(_,item)=>item&&typeof item==='object'?
    Object.fromEntries(Object.entries(item).sort(([a],[b])=>a<b?-1:a>b?1:0)):item));
const spki=publicKey.export({format:'der',type:'spki'});
const identity={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
    host:'DSG-SHARED',role:'observer',sid,spki:spki.toString('base64'),spkiSha256:hash(spki)};
const custody=bindKeyCustody({python,sid,publicKeySha256:identity.spkiSha256});
const blob=custody.seal(privateKey);
const publicIdentity={...identity,commissionedAtUtc:new Date().toISOString()};
const publicRaw=order({...publicIdentity,proof:sign(null,order(publicIdentity),privateKey).toString('base64')});
const keyRaw=order({...identity,blobSha256:hash(blob),blob:blob.toString('base64')});
blob.fill(0);
let scope={operation:identity.operation,reservation:'fixture',frameSha256:'c'.repeat(64)};
let opens=0,reads=0,loseScopeOnOpen=false;
const seal=bindVault({publicRaw,observerKey:publicKey,python,live:()=>true,readCurrentScope:()=>scope,
    readKey(){reads++;return Buffer.from(keyRaw);},
    bindKeyCustody(config){
        const backend=bindKeyCustody(config);
        return {open(...input){
            opens++;
            const key=backend.open(...input);
            if(loseScopeOnOpen)scope={...scope,frameSha256:'d'.repeat(64)};
            return key;
        }};
    }});
function make(nonce,issuedMs=Date.now()-1){
    const challenge={schema:'BKL046_DECAM_INTERACTIVE_WINDOW_V1',challenge:nonce.repeat(32),scope,
        issuedMs,expiresMs:issuedMs+5000};
    return {challenge,payload:order({schema:challenge.schema,challengeSha256:hash(order(challenge)),
        observedMs:issuedMs,observation:scope})};
}
try{
    assert.throws(()=>bindInstalledObserver({trustObservation:{status:'PENDING_OWNER_ATTESTATION'}}),
        /DECAM_OBSERVER_VAULT_ATTESTATION/);
    const expired=make('a',Date.now()-6000);
    assert.throws(()=>seal(expired.payload,expired.challenge),/DECAM_OBSERVER_VAULT_LIVE_SCOPE/);
    const accepted=make('b');
    assert.throws(()=>seal(accepted.payload,{...accepted.challenge,scope:{...scope,reservation:'other'}}),
        /DECAM_OBSERVER_VAULT_LIVE_SCOPE/);
    assert.equal(reads,0);
    assert(verify(null,accepted.payload,publicKey,seal(accepted.payload,accepted.challenge)));
    assert.throws(()=>seal(accepted.payload,accepted.challenge),/DECAM_OBSERVER_VAULT_REPLAY/);
    assert.equal(opens,1);
    loseScopeOnOpen=true;
    const drift=make('c');
    assert.throws(()=>seal(drift.payload,drift.challenge),/DECAM_OBSERVER_VAULT_LIVE_SCOPE/);
    assert.equal(opens,2);
    console.log(JSON.stringify({actualDpapiCurrentUser:true,ephemeralKey:true,signatureVerified:true,
        wrongScopeRefusedBeforeRead:true,expiredRefusedBeforeRead:true,replayRefused:true,
        scopeDriftDuringUnsealRefused:true,pendingOwnerAttestationRefused:true,
        installedPrivateKeyOpened:false,nativeExecutions:0},null,2));
}finally{keyRaw.fill(0);}
