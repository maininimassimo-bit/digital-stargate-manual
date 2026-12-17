'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const {spawnSync}=require('node:child_process');
const {createHash,generateKeyPairSync,sign,verify}=require('node:crypto');
const {bindVault,bindInstalled}=require('./custodia-deployment.cjs');
const modulePath='C:/ProgramData/DSG-DECam-V4/code/chiave.cjs';
const hash=raw=>createHash('sha256').update(raw).digest('hex');
assert.equal(hash(fs.readFileSync(modulePath)),'04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(modulePath);
const [python,sid]=process.argv.slice(2);
const probe=spawnSync(python,['-I','-S','-B',require.resolve('./verifica-ruolo.py'),'123','a'.repeat(64)],{encoding:'utf8'});
assert.equal(probe.status,13,probe.error?.message);
assert.equal(probe.stderr.trim(),'DECAM_DEPLOYMENT_GUARD_TOKEN');
assert.throws(()=>bindInstalled({python,servicePid:123,imagePathSha256:'a'.repeat(64)}),
    /DECAM_DEPLOYMENT_VAULT_ROLE/);

const {privateKey,publicKey}=generateKeyPairSync('ed25519');
const order=row=>Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(row).sort(([a],[b])=>a<b?-1:a>b?1:0))));
const spki=publicKey.export({format:'der',type:'spki'});
const scope={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
    host:'DSG-SHARED',role:'deployment',sid,spki:spki.toString('base64'),spkiSha256:hash(spki)};
const protection=bindKeyCustody({python,sid,publicKeySha256:scope.spkiSha256});
const blob=protection.seal(privateKey);
const metadata={...scope,commissionedAtUtc:new Date().toISOString()};
const publicRaw=order({...metadata,proof:sign(null,order(metadata),privateKey).toString('base64')});
const keyRaw=order({...scope,blobSha256:hash(blob),blob:blob.toString('base64')});
const wrongCustody=order({...JSON.parse(keyRaw),role:'operator'});
blob.fill(0);
let roleLive=true,sameScope='fixture',reads=0,opens=0,changeOnOpen;
const opts={python,sid,publicRaw,deploymentKey:publicKey,
    verifyRole(){assert(roleLive,'FIXTURE_TOKEN');},
    validateBody(body){return body.reservation===sameScope;},
    readVault(){reads++;return Buffer.from(keyRaw);},
    bindKeyCustody(config){
        const backend=bindKeyCustody(config);
        return {open(...input){
            opens++;
            const key=backend.open(...input);
            changeOnOpen?.();
            return key;
        }};
    }};
function body(overrides){
    const now=Date.now();
    return order({schema:'BKL046_DECAM_SCM_JOB_V2',operation:scope.operation,host:'DSG-SHARED',
        handoffSha256:'a'.repeat(64),notBeforeMs:now-50,expiresAtMs:now+45000,reservation:'fixture',...overrides});
}

try{
    assert.throws(()=>bindVault({...opts,publicRaw:order({...JSON.parse(publicRaw),role:'operator'})}),
        /DECAM_DEPLOYMENT_VAULT_PUBLIC_IDENTITY/);
    const issue=bindVault(opts);
    assert.throws(()=>issue(body({reservation:'other'})),/DECAM_DEPLOYMENT_VAULT_SCOPE/);
    assert.throws(()=>issue(body({notBeforeMs:Date.now()-4000,expiresAtMs:Date.now()-2000})),
        /DECAM_DEPLOYMENT_VAULT_SCOPE/);
    roleLive=false;
    assert.throws(()=>issue(body()),/FIXTURE_TOKEN/);
    roleLive=true;
    assert.equal(reads,0);
    const payload=body();
    assert(verify(null,payload,publicKey,issue(payload)));
    assert.throws(()=>issue(payload),/DECAM_DEPLOYMENT_VAULT_ALREADY_USED/);
    assert.equal(reads,1);
    assert.equal(opens,1);

    const issueWrong=bindVault({...opts,readVault:()=>Buffer.from(wrongCustody)});
    assert.throws(()=>issueWrong(body()),/DECAM_DEPLOYMENT_VAULT_IDENTITY/);
    assert.throws(()=>issueWrong(body()),/DECAM_DEPLOYMENT_VAULT_ALREADY_USED/);
    assert.equal(opens,1);
    changeOnOpen=()=>{sameScope='other';};
    const issueDrift=bindVault(opts);
    assert.throws(()=>issueDrift(body()),/DECAM_DEPLOYMENT_VAULT_SCOPE/);
    assert.throws(()=>issueDrift(body()),/DECAM_DEPLOYMENT_VAULT_ALREADY_USED/);
    assert.equal(opens,2);

    console.log(JSON.stringify({host:process.env.COMPUTERNAME,actualDpapiCurrentUser:true,ephemeralKey:true,
        ordinarySessionRefused:true,signatureVerified:true,wrongPublicRoleRefused:true,wrongCustodyRoleRefused:true,
        wrongScopeRefusedBeforeRead:true,expiredRefusedBeforeRead:true,tokenDriftRefusedBeforeRead:true,
        replayRefused:true,scopeDriftDuringUnsealRefused:true,installedPrivateKeyOpened:false,nativeExecutions:0},null,2));
}finally{keyRaw.fill(0);wrongCustody.fill(0);}