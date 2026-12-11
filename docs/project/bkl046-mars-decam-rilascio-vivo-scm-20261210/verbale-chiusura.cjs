'use strict';

const crypto=require('node:crypto');

function canonical(value){
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(name=>JSON.stringify(name)+':'+canonical(value[name])).join(',')+'}';
    return JSON.stringify(value);
}

function need(value,reason){if(!value)throw Error(reason);}

// The ephemeral public key reaches this controlled fixture through the service-only DACL.
function verifyClose({mandate,ticket,lease,proofSha256}){
    need(mandate.schema==='BKL046_DECAM_SCM_LIVE_CLOSE_FIXTURE_V1'&&
        mandate.windowProofSha256===proofSha256,'DECAM_CLOSE_PROOF');
    const key=crypto.createPublicKey({type:'spki',format:'der',key:Buffer.from(mandate.operatorPublic,'base64')});
    let consumed=false;
    return ({body,signature},now=Date.now())=>{
        need(!consumed,'DECAM_CLOSE_REPLAY');
        need(key.asymmetricKeyType==='ed25519'&&crypto.verify(null,Buffer.from(canonical(body)),
            key,Buffer.from(signature,'base64')),'DECAM_CLOSE_SIGNATURE');
        need(body.schema==='DECAM_ORION_ACTION_PERMIT_V1'&&body.action==='CLOSE_NATURAL'&&
            ['operation','reservation','request','nonce','bindingSha256','terminalSha256','frameSha256',
                'pid','hwnd','session','creationFiletime'].every(name=>body[name]===ticket[name])&&
            ['operation','reservation','session','originalParentPid'].every(name=>lease[name]===ticket[name]),
            'DECAM_CLOSE_SCOPE');
        need(Number.isSafeInteger(body.notBeforeMs)&&Number.isSafeInteger(body.expiresAtMs)&&
            body.notBeforeMs<=now&&now<body.expiresAtMs,'DECAM_CLOSE_EXPIRED');
        consumed=true;
        return true;
    };
}

module.exports={canonical,verifyClose};
