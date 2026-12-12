'use strict';

const crypto=require('node:crypto');
const SHA=/^[a-f0-9]{64}$/;
const MAX_PAYLOAD_BYTES=8192;
const OP='BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001';
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function canonical(packet){
    return JSON.stringify(Object.fromEntries(Object.keys(packet).sort().map(key=>[key,packet[key]])));
}

function bindCustodiedSigner({bindKeyCustody,python,sid,operatorPublicKeySha256,sealedBlobSha256,
                              readSealedBlob,expectedEnrollmentNonce,expectedOperatorGrantSha256}){
    if(!SHA.test(operatorPublicKeySha256)||!SHA.test(sealedBlobSha256)||
       !SHA.test(expectedOperatorGrantSha256)||!/^[a-f0-9]{32}$/.test(expectedEnrollmentNonce)||
       typeof readSealedBlob!=='function') throw Error('DECAM_KEY_CONFIGURATION');
    const storage=bindKeyCustody({python,sid,publicKeySha256:operatorPublicKeySha256});
    return function signCustodied(payload){
        if(!Buffer.isBuffer(payload)||payload.length<1||payload.length>MAX_PAYLOAD_BYTES)
            throw Error('DECAM_KEY_PAYLOAD_LENGTH');
        const raw=Buffer.from(payload);
        const packet=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
        if(packet===null||typeof packet!=='object'||Array.isArray(packet)||
           !Buffer.from(canonical(packet)).equals(raw)||
           packet.schema!=='DECAM_SCIENCE_ACTION_PERMIT_V1'||packet.operation!==OP||
           !['START_NATIVE','CLOSE_NATURAL'].includes(packet.action)||
           packet.sessionNonce!==expectedEnrollmentNonce||
           packet.operatorGrantSha256!==expectedOperatorGrantSha256||
           ![packet.notBeforeMs,packet.expiresAtMs].every(Number.isSafeInteger)||
           Date.now()<packet.notBeforeMs||Date.now()>=packet.expiresAtMs)
            throw Error('DECAM_KEY_PAYLOAD_SCOPE');
        const observed=readSealedBlob();
        if(!Buffer.isBuffer(observed)) throw Error('DECAM_KEY_BLOB_TYPE');
        const blob=Buffer.from(observed);
        if(digest(blob)!==sealedBlobSha256) throw Error('DECAM_KEY_BLOB_PIN');
        try {
            const key=storage.open(blob,sealedBlobSha256);
            if(Date.now()>=packet.expiresAtMs) throw Error('DECAM_KEY_PAYLOAD_EXPIRED');
            return crypto.sign(null,raw,key);
        }finally{
            blob.fill(0);
        }
    };
}

module.exports={bindCustodiedSigner};
