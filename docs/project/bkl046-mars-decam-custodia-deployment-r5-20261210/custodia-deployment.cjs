'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const SUBJECT='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const SID='S-1-5-80-1971840987-1227746385-4222169090-3446975832-2680377561';
const SERVICE='DSGDecamV4Deployment';
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const HASH=/^[a-f0-9]{64}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function need(ok,reason){if(!ok)throw Error(reason);}
const encode=row=>Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(row).sort(([a],[b])=>a<b?-1:a>b?1:0))));
function record(raw,fields){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=65536,'DECAM_DEPLOYMENT_VAULT_LENGTH');
    const value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(value&&Object.keys(value).sort().join(',')===fields.slice().sort().join(',')&&
        raw.equals(encode(value)),'DECAM_DEPLOYMENT_VAULT_RECORD');
    return value;
}

function readBounded(file){
    const pre=fs.lstatSync(file,{bigint:true});
    need(pre.isFile()&&!pre.isSymbolicLink()&&pre.nlink===1n&&pre.size>0n&&pre.size<=65536n&&
        fs.realpathSync.native(file).toLowerCase()===file.toLowerCase(),'DECAM_DEPLOYMENT_VAULT_PATH');
    const fd=fs.openSync(file,'r');
    try{
        const same=other=>['dev','ino','size','mtimeNs','birthtimeNs'].every(key=>other[key]===pre[key]);
        need(same(fs.fstatSync(fd,{bigint:true})),'DECAM_DEPLOYMENT_VAULT_DRIFT');
        const raw=Buffer.alloc(Number(pre.size));
        if(fs.readSync(fd,raw,0,raw.length,0)!==raw.length||!same(fs.fstatSync(fd,{bigint:true}))||
            !same(fs.lstatSync(file,{bigint:true}))){
            raw.fill(0);throw Error('DECAM_DEPLOYMENT_VAULT_DRIFT');
        }
        return raw;
    }finally{fs.closeSync(fd);}
}

function bindVault({python,sid,publicRaw,deploymentKey,verifyRole,validateBody,readVault,bindKeyCustody}){
    need([verifyRole,validateBody,readVault].every(fn=>typeof fn==='function')&&
         deploymentKey?.type==='public'&&deploymentKey.asymmetricKeyType==='ed25519',
         'DECAM_DEPLOYMENT_VAULT_CONFIG');
    verifyRole();
    const der=deploymentKey.export({format:'der',type:'spki'});
    const identity={schema:'BKL046_DECAM_V4_ROLE_IDENTITY_V1',operation:SUBJECT,host:'DSG-SHARED',
        role:'deployment',sid,spki:der.toString('base64'),spkiSha256:sha(der)};
    const {proof,commissionedAtUtc,...publicIdentity}=record(publicRaw,[...Object.keys(identity),'proof','commissionedAtUtc']);
    const proofBytes=Buffer.from(proof,'base64');
    need(encode(publicIdentity).equals(encode(identity))&&Number.isFinite(Date.parse(commissionedAtUtc))&&
        proofBytes.length===64&&proofBytes.toString('base64')===proof&&
        crypto.verify(null,encode({...identity,commissionedAtUtc}),deploymentKey,proofBytes),
        'DECAM_DEPLOYMENT_VAULT_PUBLIC_IDENTITY');
    const protection=bindKeyCustody({python,sid,publicKeySha256:identity.spkiSha256});
    let opened=false;
    return function sign(raw){
        need(!opened&&Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=8192,'DECAM_DEPLOYMENT_VAULT_ALREADY_USED');
        const value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
        const recheck=()=>{
            verifyRole();
            const now=Date.now();
            need(raw.equals(encode(value))&&value.schema==='BKL046_DECAM_SCM_JOB_V2'&&
                value.host==='DSG-SHARED'&&value.operation===SUBJECT&&HASH.test(value.handoffSha256)&&
                Number.isSafeInteger(value.notBeforeMs)&&Number.isSafeInteger(value.expiresAtMs)&&
                value.notBeforeMs<=now&&now<value.expiresAtMs&&value.expiresAtMs-value.notBeforeMs<=60000&&
                validateBody(value)===true,'DECAM_DEPLOYMENT_VAULT_SCOPE');
        };
        recheck();
        opened=true;
        const storage=readVault();
        let blob;
        try{
            const row=record(storage,[...Object.keys(identity),'blob','blobSha256']);
            need(Object.keys(identity).every(name=>identity[name]===row[name]),'DECAM_DEPLOYMENT_VAULT_IDENTITY');
            blob=Buffer.from(row.blob,'base64');
            need(blob.length>0&&blob.toString('base64')===row.blob&&HASH.test(row.blobSha256)&&sha(blob)===row.blobSha256,
                'DECAM_DEPLOYMENT_VAULT_BLOB');
            const key=protection.open(blob,row.blobSha256);
            recheck();
            const signature=crypto.sign(null,raw,key);
            need(crypto.verify(null,raw,deploymentKey,signature),'DECAM_DEPLOYMENT_VAULT_SIGNATURE');
            return signature;
        }finally{
            blob?.fill(0);
            if(Buffer.isBuffer(storage))storage.fill(0);
        }
    };
}

function bindInstalled({python,servicePid,imagePathSha256,deploymentKey,trustRaw,subjectSha256,lease,live}){
    const probe=path.join(__dirname,'verifica-ruolo.py');
    need(path.isAbsolute(python)&&sha(fs.readFileSync(python))===
        'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'&&
        sha(fs.readFileSync(probe))==='97632024c04af9074b897b224795992c9ac70720406f771711bc47a504d3c7c6'&&Number.isSafeInteger(servicePid)&&
        servicePid>0&&HASH.test(imagePathSha256),'DECAM_DEPLOYMENT_VAULT_GUARD');
    const verifyRole=()=>{
        const result=spawnSync(python,['-I','-S','-B',probe,String(servicePid),imagePathSha256],
            {windowsHide:true,timeout:5000,maxBuffer:16384,encoding:'utf8'});
        need(result.status===0,'DECAM_DEPLOYMENT_VAULT_ROLE');
        const data=JSON.parse(result.stdout);
        need(data.service===SERVICE&&data.pid===servicePid&&data.callerPid===process.pid&&
             data.session===0&&data.restricted===true&&data.imagePathSha256===imagePathSha256,
             'DECAM_DEPLOYMENT_VAULT_ROLE');
    };
    verifyRole();
    need(Buffer.isBuffer(trustRaw)&&sha(trustRaw)===TRUST&&HASH.test(subjectSha256)&&
         typeof live==='function'&&typeof lease==='function','DECAM_DEPLOYMENT_VAULT_TRUST');
    const trust=JSON.parse(trustRaw);
    need(deploymentKey?.export({format:'der',type:'spki'}).toString('base64')===trust.deployment,
        'DECAM_DEPLOYMENT_VAULT_TRUST_KEY');
    const source=path.resolve(__dirname,'../BKL046-MARS-DECam-Mandato-SCM-R5-20261210/mandato.cjs');
    need(sha(fs.readFileSync(source))==='fe76d27c191ab835db7f0d5018530f9700c93ed842f1595f94b4ab4c240c6be2','DECAM_DEPLOYMENT_VAULT_SOURCE');
    const pins=require(source).packagePins();
    const base=path.normalize('C:/ProgramData/DSG-DECam-V4');
    const helper=path.join(base,'code','chiave.cjs');
    need(sha(readBounded(helper))==='04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5',
         'DECAM_DEPLOYMENT_VAULT_DPAPI_PIN');
    const {bindKeyCustody}=require(helper);
    return bindVault({python,sid:SID,deploymentKey,verifyRole,bindKeyCustody,
        publicRaw:readBounded(path.join(base,'public','deployment','key.json')),
        readVault:()=>readBounded(path.join(base,'vault','deployment','key.dpapi.json')),
        validateBody(body){
            const observed=lease();
            return live()===true&&body.subjectSha256===subjectSha256&&body.reservation===observed.reservation&&
                body.activeSha256===observed.activeSha256&&observed.operation===SUBJECT&&
                Object.entries(pins).every(([key,pin])=>body[key]===pin);
        }
    });
}
module.exports={bindVault,bindInstalled};
