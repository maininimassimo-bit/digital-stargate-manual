'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {bindVault,bindInstalled}=require('./firma.cjs');
const {prepareReplica,issueReviews,issueEnrollment,issueOperatorGrant,issueBindings}=
    require('../BKL046-MARS-DECam-Emissione-Ricevute-R5-20261210/ricevute.cjs');
const {encode}=require('../BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/verifica.cjs');
const {verifyChain}=require('../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs');
const {installedPins}=require('../BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/avvia.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const python=path.normalize('C:/Program Files/DSG-MARS-v12-Signer/python/python.exe');
const commissioned=path.normalize('C:/ProgramData/DSG-DECam-V4/code/chiave.cjs');
assert.equal(sha(fs.readFileSync(commissioned)),'04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
const {bindKeyCustody}=require(commissioned);
const sid=process.argv[2];
const root=path.dirname(__dirname);
const read=name=>fs.readFileSync(path.join(root,name));
const pairs=Object.fromEntries(['arb','rq','deployment','operator','observer'].map(role=>[
    role,crypto.generateKeyPairSync('ed25519'),
]));
const published=Object.fromEntries(Object.entries(pairs).map(([role,pair])=>
    [role,pair.publicKey.export({format:'der',type:'spki'}).toString('base64')]));
const trustRaw=encode({schema:'DECAM_ORION_ROLE_TRUST_V2',...published});
const data={trustRaw,trustedPin:sha(trustRaw),pins:installedPins(),
    compositionRaw:read('BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210/manifest-candidato.json'),
    releaseRaw:read('BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/manifest-rilascio.json')};
const prepared=prepareReplica(data);
const used=new Set();
const reads={arb:0,rq:0,deployment:0,operator:0};
const fixtures=new Map();
function fixture(role){
    const pair=pairs[role],der=Buffer.from(published[role],'base64');
    const identity={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
        host:'DSG-SHARED',role,sid,spki:published[role],spkiSha256:sha(der)};
    const body={...identity,commissionedAtUtc:'2026-12-10T00:00:00.000Z'};
    const proof=crypto.sign(null,encode(body),pair.privateKey).toString('base64');
    const protectedKey=bindKeyCustody({python,sid,publicKeySha256:identity.spkiSha256}).seal(pair.privateKey);
    const vault=encode({...identity,blobSha256:sha(protectedKey),blob:protectedKey.toString('base64')});
    protectedKey.fill(0);
    let revoked=false;
    const approved=record=>!revoked&&record.role===role&&Object.entries(record.subjects).every(([kind,pin])=>
        sha(prepared.subjects[kind])===pin);
    const requestId=record=>role+':'+record.identifier+':'+record.bodySha256;
    const cfg={role,sid,python,key:pair.publicKey,bindKeyCustody,
        verifyRole(){assert(!revoked);},authorizedAndConsumed:record=>approved(record)&&used.has(requestId(record)),
        readPublic:()=>encode({...body,proof}),readVault(){
            reads[role]++;
            return Buffer.from(vault);
        }};
    const signature=bindVault(cfg);
    const authority={guard:approved,consume(record){
        const key=requestId(record);
        if(used.has(key))return false;
        used.add(key);
        return true;
    },sign:signature};
    fixtures.set(role,{cfg,signature,authority,vault,revoke(){revoked=true;}});
    return authority;
}

const arb=fixture('arb'),rq=fixture('rq'),deployment=fixture('deployment'),operator=fixture('operator');
try{
    const commissionTrust=read('BKL046-MARS-DECam-Identita-V4-20261210/trust-candidato.json');
    for(const role of Object.keys(reads)){
        assert.throws(()=>bindInstalled({role,servicePid:999,requestSha256:'0'.repeat(64),trustRaw:commissionTrust,
            authorizedAndConsumed:()=>true}),/DECAM_RECEIPT_KEY_TOKEN/);
    }
    const arbRows=issueReviews(prepared,{role:'arb',authority:arb});
    assert.equal(reads.arb,3);
    const signed=JSON.parse(arbRows.science);
    const request={role:'arb',identifier:'science-review',bodySha256:sha(encode(signed.body)),
        subjects:Object.fromEntries(Object.entries(prepared.subjects).map(([kind,raw])=>[kind,sha(raw)]))};
    assert.throws(()=>fixtures.get('arb').signature(encode(signed.body),request),/DECAM_RECEIPT_KEY_REPLAY/);
    assert.throws(()=>fixtures.get('rq').signature(encode(signed.body),request),/DECAM_RECEIPT_KEY_REQUEST/);
    const missingConsumption=bindVault({...fixtures.get('arb').cfg,authorizedAndConsumed:()=>false});
    assert.throws(()=>missingConsumption(encode(signed.body),request),/DECAM_RECEIPT_KEY_AUTHORIZATION/);
    assert.deepEqual(reads,{arb:3,rq:0,deployment:0,operator:0});
    const rqRows=issueReviews(prepared,{role:'rq',arb:arbRows,authority:rq});
    const now=Date.now(),clock=()=>now,window={sessionNonce:'3'.repeat(32),notBeforeMs:now-1000,expiresAtMs:now+120000};
    const enrollmentRaw=issueEnrollment(prepared,{arb:arbRows,rq:rqRows,window,authority:deployment,clock});
    const ownerRaw=issueOperatorGrant(prepared,{arb:arbRows,rq:rqRows,window,enrollmentRaw,authority:operator,clock});
    const proofs=issueBindings(prepared,{arb:arbRows,rq:rqRows,enrollmentRaw,ownerRaw,authority:deployment,clock});
    assert.equal(verifyChain(proofs.chain).enrollment.sessionNonce,window.sessionNonce);
    assert.deepEqual(reads,{arb:3,rq:3,deployment:3,operator:1});
    const revoked=fixtures.get('arb');
    revoked.revoke();
    assert.throws(()=>revoked.signature(encode(signed.body),request),assert.AssertionError);
    assert.equal(reads.arb,3);
    console.log(JSON.stringify({actualDpapiCurrentUserWithEphemeralRoleKeys:true,actualReceiptChainVerified:true,
        vaultReads:reads,ordinaryTokenRejectedByAllInstalledRoleGuards:true,
        mismatchedRoleAndAbsentConsumptionRefusedBeforeVaultRead:true,repeatAndRevocationRefused:true,
        commissionedKeysOpened:false,servicesStarted:false,admissionRequested:false,pixInsightStarted:false},null,2));
}finally{
    for(const material of fixtures.values())material.vault.fill(0);
}
