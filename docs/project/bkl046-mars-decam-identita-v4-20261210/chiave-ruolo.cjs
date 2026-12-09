'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {bindKeyCustody}=require('./chiave.cjs');
const [role,sid,python]=process.argv.slice(2);
const roles=['arb','rq','deployment','operator','observer'];
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function need(value,reason){if(!value)throw Error(reason);}
function bytes(value){return Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(value).sort())));}

need(roles.includes(role)&&process.env.COMPUTERNAME?.toUpperCase()==='DSG-SHARED','DECAM_IDENTITY_ROLE');
const base=path.join(process.env.ProgramData,'DSG-DECam-V4');
need(__dirname.toLowerCase()===path.join(base,'code').toLowerCase(),'DECAM_IDENTITY_LOCATION');
const custodyFile=path.join(base,'vault',role,'key.dpapi.json');
const publicFile=path.join(base,'public',role,'key.json');
const scope={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
    host:'DSG-SHARED',role,sid};

function publish(file,raw){
    const pending=file+'.pending';
    const fd=fs.openSync(pending,'wx');
    try {fs.writeFileSync(fd,raw);fs.fsyncSync(fd);}finally{fs.closeSync(fd);}
    need(!fs.existsSync(file),'DECAM_IDENTITY_ALREADY_PUBLISHED');
    fs.renameSync(pending,file);
}

function stableRead(file){
    const raw=fs.readFileSync(file);
    const row=JSON.parse(raw);
    need(raw.equals(bytes(row)),'DECAM_IDENTITY_RECORD_CANONICAL');
    return row;
}

let blob,privateKey;
try {
    let spki,spkiSha256,custody;
    if(fs.existsSync(custodyFile)){
        const row=stableRead(custodyFile);
        need(Object.entries(scope).every(([key,value])=>row[key]===value),'DECAM_IDENTITY_CUSTODY_SCOPE');
        ({spki,spkiSha256}=row);
        custody=bindKeyCustody({python,sid,publicKeySha256:spkiSha256});
        blob=Buffer.from(row.blob,'base64');
        need(blob.toString('base64')===row.blob&&hash(blob)===row.blobSha256,'DECAM_IDENTITY_CUSTODY_PIN');
        privateKey=custody.open(blob,row.blobSha256);
    }else{
        need(!fs.existsSync(publicFile),'DECAM_IDENTITY_MISSING_CUSTODY');
        const generated=crypto.generateKeyPairSync('ed25519');
        const publicDer=generated.publicKey.export({format:'der',type:'spki'});
        spki=publicDer.toString('base64');
        spkiSha256=hash(publicDer);
        custody=bindKeyCustody({python,sid,publicKeySha256:spkiSha256});
        blob=custody.seal(generated.privateKey);
        privateKey=custody.open(blob,hash(blob));
        publish(custodyFile,bytes({...scope,spki,spkiSha256,blob:blob.toString('base64'),blobSha256:hash(blob)}));
    }
    const publicDer=crypto.createPublicKey(privateKey).export({format:'der',type:'spki'});
    need(publicDer.toString('base64')===spki&&hash(publicDer)===spkiSha256,'DECAM_IDENTITY_KEY_PIN');
    if(!fs.existsSync(publicFile)){
        const body={...scope,spki,spkiSha256,commissionedAtUtc:new Date().toISOString()};
        const proof=crypto.sign(null,bytes(body),privateKey);
        publish(publicFile,bytes({...body,proof:proof.toString('base64')}));
    }
    const {proof,...body}=stableRead(publicFile);
    need(Object.entries({...scope,spki,spkiSha256}).every(([key,value])=>body[key]===value)&&
         crypto.verify(null,bytes(body),crypto.createPublicKey(privateKey),Buffer.from(proof,'base64')),
         'DECAM_IDENTITY_PUBLIC_PROOF');
    console.log(JSON.stringify({role,spkiSha256,publicProofVerified:true}));
} finally {
    if(blob)blob.fill(0);
    privateKey=null;
}
