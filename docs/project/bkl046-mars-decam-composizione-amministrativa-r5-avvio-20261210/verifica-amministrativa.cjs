'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const VERIFIER='dfc1d2a9c450126290a5019ce2c9e5709c4c0f0ddb20036debbf69f645332381';
const FIELDS=Object.freeze({
    manifestRaw:65536,subjectRaw:16384,arbRaw:16384,rqRaw:16384,enrollmentBindingRaw:16384,
});
const DIGEST=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}
function decode(text,limit){
    need(typeof text==='string'&&text.length<=Math.ceil(limit/3)*4,'DECAM_ADMIN_COMPOSITION_PACKET');
    const raw=Buffer.from(text,'base64');
    need(raw.length>0&&raw.length<=limit&&raw.toString('base64')===text,'DECAM_ADMIN_COMPOSITION_PACKET');
    return raw;
}

function main(){
    const input=fs.readFileSync(0);
    need(input.length>0&&input.length<=262144,'DECAM_ADMIN_COMPOSITION_LENGTH');
    const row=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(input));
    need(DIGEST.test(row.scienceSubjectSha256)&&NONCE.test(row.nonce)&&row.composition&&
        Object.keys(row.composition).length===Object.keys(FIELDS).length,'DECAM_ADMIN_COMPOSITION_INPUT');
    const composition=Object.fromEntries(Object.entries(FIELDS).map(([field,limit])=>[
        field,decode(row.composition[field],limit),
    ]));
    const chain=Object.fromEntries(Object.entries(row.chain).map(([key,value])=>[
        key,key.endsWith('Raw')?decode(value,32768):value,
    ]));
    need(chain.subjectSha256===row.scienceSubjectSha256,'DECAM_ADMIN_COMPOSITION_SCOPE');
    const module=path.join(__dirname,'verifica.cjs');
    need(fs.realpathSync.native(module).toLowerCase()===module.toLowerCase()&&
        hash(fs.readFileSync(module))===VERIFIER,'DECAM_ADMIN_COMPOSITION_VERIFIER');
    const verified=require(module).verifyCandidate({...composition,chain,root:path.dirname(__dirname)});
    need(verified.sessionNonce===row.nonce&&verified.recheck(),'DECAM_ADMIN_COMPOSITION_SCOPE');
    console.log(JSON.stringify({manifestSha256:verified.manifestSha256,
        compositionSubjectSha256:verified.compositionSubjectSha256,expiresAtMs:verified.expiresAtMs}));
}

try{main();}
catch(error){
    const label=error?.message;
    console.error(typeof label==='string'&&/^(DECAM_|MARS_AUTH_)[A-Z0-9_]+$/.test(label)?
        label:'DECAM_ADMIN_COMPOSITION_FAILED');
    process.exitCode=13;
}
