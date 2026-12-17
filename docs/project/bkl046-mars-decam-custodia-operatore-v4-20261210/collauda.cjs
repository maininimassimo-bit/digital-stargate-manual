'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {bindInstalledOperator,bindOperatorVault,verifyRoleIdentity}=require('./custodia-operatore.cjs');

const [python,sid]=process.argv.slice(2);
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const canonical=row=>Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(row).sort())));
const rawTrust=fs.readFileSync(path.join(__dirname,'..','BKL046-MARS-DECam-Identita-V4-20261210','trust-candidato.json'));
assert.equal(digest(rawTrust),'fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906');
const installedPublic=fs.readFileSync(path.join(process.env.ProgramData,'DSG-DECam-V4','public','operator','key.json'));
const operatorKey=crypto.createPublicKey({type:'spki',format:'der',key:Buffer.from(JSON.parse(rawTrust).operator,'base64')});
const installed=verifyRoleIdentity(installedPublic,{sid:'S-1-5-80-726993227-3746257700-2751424190-944329698-1838485362',
    operatorKey});
assert.throws(()=>bindInstalledOperator({trustObservation:{status:'PENDING_OWNER_ATTESTATION'}}),
    /DECAM_VAULT_OWNER_ATTESTATION/);

const source='O:/BKL046-MARS-PJSR-chiave-servizio-v370/chiave.cjs';
assert.equal(digest(fs.readFileSync(source)),'04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(source);
const ephemeral=crypto.generateKeyPairSync('ed25519');
const der=ephemeral.publicKey.export({format:'der',type:'spki'});
const identity={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation:installed.operation,host:'DSG-SHARED',
    role:'operator',sid,spki:der.toString('base64'),spkiSha256:digest(der)};
const publicBody={...identity,commissionedAtUtc:new Date().toISOString()};
const publicRaw=canonical({...publicBody,proof:crypto.sign(null,canonical(publicBody),ephemeral.privateKey).toString('base64')});
const custody=bindKeyCustody({python,sid,publicKeySha256:identity.spkiSha256});
const sealed=custody.seal(ephemeral.privateKey);
const replacement=custody.seal(ephemeral.privateKey);

try {
    const record={...identity,blob:sealed.toString('base64'),blobSha256:digest(sealed)};
    const enrollmentNonce=crypto.randomBytes(16).toString('hex');
    const operatorGrantSha256=digest(Buffer.from('ephemeral grant fixture'));
    let current=record,lastRead;
    const options={publicRaw,sid,operatorKey:ephemeral.publicKey,bindKeyCustody,python,
        enrollmentNonce,operatorGrantSha256,readVault:()=>lastRead=canonical(current)};
    const sign=bindOperatorVault(options);
    assert(lastRead.every(value=>value===0));
    const now=Date.now();
    const permit={schema:'DECAM_ORION_ACTION_PERMIT_V1',operation:installed.operation,action:'START_NATIVE',
        sessionNonce:enrollmentNonce,operatorGrantSha256,notBeforeMs:now,expiresAtMs:now+15000};
    assert(crypto.verify(null,canonical(permit),ephemeral.publicKey,sign(canonical(permit))));
    assert(lastRead.every(value=>value===0));
    assert.throws(()=>sign(canonical({...permit,sessionNonce:'0'.repeat(32)})),/DECAM_KEY_PAYLOAD_SCOPE/);
    current={...record,role:'rq'};
    assert.throws(()=>sign(canonical(permit)),/DECAM_VAULT_PROTECTED_SCOPE/);
    current={...record,blobSha256:'0'.repeat(64)};
    assert.throws(()=>sign(canonical(permit)),/DECAM_VAULT_BLOB_PIN/);
    current={...record,blob:replacement.toString('base64'),blobSha256:digest(replacement)};
    assert.throws(()=>sign(canonical(permit)),/DECAM_VAULT_BLOB_DRIFT/);
    const invalid=canonical({...publicBody,proof:Buffer.alloc(64).toString('base64')});
    assert.throws(()=>bindOperatorVault({...options,publicRaw:invalid}),/DECAM_VAULT_PUBLIC_PROOF/);
    console.log(JSON.stringify({installedPublicProofVerified:true,installedSpkiSha256:installed.spkiSha256,
        installedPrivateCustodyOpened:false,ephemeralDpapiSignatureVerified:true,
        ownerPendingRefused:true,foreignEnrollmentRefused:true,wrongRoleRefused:true,alteredBlobRefused:true,
        swappedBlobRefused:true,alteredPublicProofRefused:true,canonicalAdmissionRequested:false,pixInsightStarted:false}));
} finally {
    sealed.fill(0);
    replacement.fill(0);
}
