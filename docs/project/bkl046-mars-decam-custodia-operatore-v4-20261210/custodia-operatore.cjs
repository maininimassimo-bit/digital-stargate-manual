'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {bindCustodiedSigner}=require('../BKL046-MARS-DECam-Firmatario-V3-20261209/custodia.cjs');

const ROLE='operator';
const SID='S-1-5-80-726993227-3746257700-2751424190-944329698-1838485362';
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const canonical=row=>Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(row).sort())));

function need(value,reason){if(!value)throw Error(reason);}

function fromCanonical(raw,fields){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=65536,'DECAM_VAULT_BYTES');
    const row=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(row&&Object.keys(row).sort().join(',')===fields.slice().sort().join(',')&&
        canonical(row).equals(raw),'DECAM_VAULT_RECORD');
    return row;
}

function decodeBase64(value){
    need(typeof value==='string','DECAM_VAULT_BASE64');
    const data=Buffer.from(value,'base64');
    if(!data.length||data.toString('base64')!==value){
        data.fill(0);
        throw Error('DECAM_VAULT_BASE64');
    }
    return data;
}

function verifyRoleIdentity(publicRaw,{sid,operatorKey}){
    const fields=['schema','operation','host','role','sid','spki','spkiSha256','commissionedAtUtc','proof'];
    const {proof,...body}=fromCanonical(publicRaw,fields);
    need(operatorKey?.type==='public'&&operatorKey.asymmetricKeyType==='ed25519','DECAM_VAULT_OPERATOR_KEY');
    const der=operatorKey.export({format:'der',type:'spki'});
    const identity={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation:OPERATION,host:'DSG-SHARED',
        role:ROLE,sid,spki:der.toString('base64'),spkiSha256:hash(der)};
    need(Object.entries(identity).every(([key,value])=>body[key]===value)&&
        Number.isFinite(Date.parse(body.commissionedAtUtc)),'DECAM_VAULT_PUBLIC_SCOPE');
    const signature=decodeBase64(proof);
    need(signature.length===64&&crypto.verify(null,canonical(body),operatorKey,signature),'DECAM_VAULT_PUBLIC_PROOF');
    return Object.freeze(identity);
}

function bindOperatorVault({publicRaw,operatorKey,sid,readVault,bindKeyCustody,python,
                            enrollmentNonce,operatorGrantSha256}){
    const identity=verifyRoleIdentity(publicRaw,{sid,operatorKey});
    const fields=[...Object.keys(identity),'blob','blobSha256'];
    function readBlob(){
        const raw=readVault();
        try {
            const row=fromCanonical(raw,fields);
            need(Object.entries(identity).every(([key,value])=>row[key]===value),'DECAM_VAULT_PROTECTED_SCOPE');
            const blob=decodeBase64(row.blob);
            if(hash(blob)!==row.blobSha256){
                blob.fill(0);
                throw Error('DECAM_VAULT_BLOB_PIN');
            }
            return {blob,pin:row.blobSha256};
        } finally {
            if(Buffer.isBuffer(raw)) raw.fill(0);
        }
    }
    const initial=readBlob();
    initial.blob.fill(0);
    let activeBlob;
    const sign=bindCustodiedSigner({bindKeyCustody,python,sid,operatorPublicKeySha256:identity.spkiSha256,
        sealedBlobSha256:initial.pin,expectedEnrollmentNonce:enrollmentNonce,
        expectedOperatorGrantSha256:operatorGrantSha256,readSealedBlob(){
            const next=readBlob();
            activeBlob=next.blob;
            need(next.pin===initial.pin,'DECAM_VAULT_BLOB_DRIFT');
            return activeBlob;
        }});
    return payload=>{
        try {return sign(payload);}
        finally {
            if(activeBlob)activeBlob.fill(0);
            activeBlob=undefined;
        }
    };
}

function readRegular(file){
    const before=fs.lstatSync(file,{bigint:true});
    need(before.isFile()&&!before.isSymbolicLink()&&
        fs.realpathSync.native(file).toLowerCase()===file.toLowerCase()&&
        before.size>0n&&before.size<=65536n,'DECAM_VAULT_PATH');
    const fd=fs.openSync(file,'r');
    try {
        const same=stat=>['dev','ino','size','mtimeNs'].every(name=>stat[name]===before[name]);
        need(same(fs.fstatSync(fd,{bigint:true})),'DECAM_VAULT_FILE_ID');
        const data=Buffer.alloc(Number(before.size));
        if(fs.readSync(fd,data,0,data.length,0)!==data.length||!same(fs.fstatSync(fd,{bigint:true}))||
            !same(fs.lstatSync(file,{bigint:true}))){
            data.fill(0);
            throw Error('DECAM_VAULT_FILE_DRIFT');
        }
        return data;
    } finally {fs.closeSync(fd);}
}

// Called only by the SCM entry point after verifying its restricted operator token.
function bindInstalledOperator({chain,trustObservation,bindKeyCustody,python}){
    need(process.env.COMPUTERNAME?.toUpperCase()==='DSG-SHARED'&&
        trustObservation?.schema==='BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1'&&
        trustObservation.status==='ATTESTED'&&trustObservation.trustSha256===TRUST&&
        trustObservation.repositoryId===1299488083&&trustObservation.pullId===5592595238&&
        trustObservation.localAndPublishedTrustMatch===true&&trustObservation.selfProofsVerified===5&&
        trustObservation.ownerComment?.authorId===304545711&&
        Number.isSafeInteger(trustObservation.ownerComment.id)&&trustObservation.ownerComment.id>0,
        'DECAM_VAULT_OWNER_ATTESTATION');
    need(chain?.trustSha256===TRUST&&hash(chain.trustRaw)===TRUST,'DECAM_VAULT_TRUST_PIN');
    const {verifyChain}=require('../BKL046-MARS-DECam-Cliente-Mandati-V4-20261210/autorita.cjs');
    const reviewed=verifyChain(chain);
    const base=path.join(process.env.ProgramData,'DSG-DECam-V4');
    return bindOperatorVault({publicRaw:readRegular(path.join(base,'public',ROLE,'key.json')),
        readVault:()=>readRegular(path.join(base,'vault',ROLE,'key.dpapi.json')),
        operatorKey:reviewed.keys.operator,sid:SID,python,bindKeyCustody,
        enrollmentNonce:reviewed.enrollment.sessionNonce,operatorGrantSha256:reviewed.operatorGrantSha256});
}

module.exports={bindInstalledOperator,bindOperatorVault,verifyRoleIdentity};
