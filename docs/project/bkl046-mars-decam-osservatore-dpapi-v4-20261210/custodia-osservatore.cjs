'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const HOST='DSG-SHARED', ROLE='observer', OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const PIN=/^[a-f0-9]{64}$/;
const SID=/^S-1-5-21-(?:[0-9]+-){3}[0-9]+$/;
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function need(ok,reason){if(!ok)throw Error(reason);}

function canonical(item){
    if(item&&typeof item==='object')
        return '{'+Object.keys(item).sort().map(key=>JSON.stringify(key)+':'+canonical(item[key])).join(',')+'}';
    return JSON.stringify(item);
}
const encode=value=>Buffer.from(canonical(value));

function exact(raw,fields){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=65536,'DECAM_OBSERVER_VAULT_BYTES');
    const row=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(row&&Object.keys(row).sort().join(',')===fields.slice().sort().join(',')&&raw.equals(encode(row)),
         'DECAM_OBSERVER_VAULT_RECORD');
    return row;
}

function readBounded(file){
    const base=fs.lstatSync(file,{bigint:true});
    need(base.isFile()&&!base.isSymbolicLink()&&base.size>0n&&base.size<=65536n&&
         fs.realpathSync.native(file).toLowerCase()===file.toLowerCase(),'DECAM_OBSERVER_VAULT_PATH');
    const fd=fs.openSync(file,'r');
    try{
        const matches=row=>['dev','ino','size','mtimeNs','ctimeNs'].every(key=>row[key]===base[key]);
        need(matches(fs.fstatSync(fd,{bigint:true})),'DECAM_OBSERVER_VAULT_DRIFT');
        const raw=Buffer.alloc(Number(base.size));
        if(fs.readSync(fd,raw,0,raw.length,0)!==raw.length||!matches(fs.fstatSync(fd,{bigint:true}))||
           !matches(fs.lstatSync(file,{bigint:true}))){
            raw.fill(0);
            throw Error('DECAM_OBSERVER_VAULT_DRIFT');
        }
        return raw;
    }finally{fs.closeSync(fd);}
}

function load(file,expected){
    need(hash(readBounded(file))===expected,'DECAM_OBSERVER_VAULT_MODULE_PIN');
    return require(file);
}

function bindVault({publicRaw,observerKey,python,bindKeyCustody,readKey,readCurrentScope,live}){
    need(observerKey?.type==='public'&&observerKey.asymmetricKeyType==='ed25519'&&
         [readKey,readCurrentScope,live].every(fn=>typeof fn==='function'),'DECAM_OBSERVER_VAULT_CONFIG');
    const {proof,commissionedAtUtc,...identity}=exact(publicRaw,[
        'schema','operation','host','role','sid','spki','spkiSha256','proof','commissionedAtUtc']);
    const der=observerKey.export({format:'der',type:'spki'});
    const proofBytes=Buffer.from(proof,'base64');
    need(identity.schema==='BKL046_DECAM_V4_ROLE_IDENTITY_V1'&&identity.operation===OPERATION&&
         identity.host===HOST&&identity.role===ROLE&&SID.test(identity.sid)&&identity.spki===der.toString('base64')&&
         identity.spkiSha256===hash(der)&&proofBytes.length===64&&proofBytes.toString('base64')===proof&&
         Number.isFinite(Date.parse(commissionedAtUtc))&&
         crypto.verify(null,encode({...identity,commissionedAtUtc}),observerKey,proofBytes),
         'DECAM_OBSERVER_VAULT_PUBLIC_IDENTITY');
    const custody=bindKeyCustody({python,sid:identity.sid,publicKeySha256:identity.spkiSha256});
    let keyRecordPin;
    const used=new Set();
    return function sign(payload,challenge){
        function recheck(){
            const now=Date.now();
            need(live()===true&&challenge?.schema==='BKL046_DECAM_INTERACTIVE_WINDOW_V1'&&
                 /^[a-f0-9]{32}$/.test(challenge.challenge)&&
                 Number.isSafeInteger(challenge.issuedMs)&&Number.isSafeInteger(challenge.expiresMs)&&
                 challenge.expiresMs-challenge.issuedMs===5000&&challenge.issuedMs<=now&&now<challenge.expiresMs&&
                 challenge.scope?.operation===OPERATION&&encode(readCurrentScope()).equals(encode(challenge.scope)),
                 'DECAM_OBSERVER_VAULT_LIVE_SCOPE');
        }
        recheck();
        const body=exact(payload,['schema','challengeSha256','observation','observedMs']);
        need(body.schema===challenge.schema&&body.challengeSha256===hash(encode(challenge))&&
             Number.isSafeInteger(body.observedMs)&&body.observedMs>=challenge.issuedMs&&body.observedMs<=Date.now()&&
             encode(body.observation).equals(encode(challenge.scope)),'DECAM_OBSERVER_VAULT_PROOF_SCOPE');
        need(!used.has(challenge.challenge)&&used.size<3,'DECAM_OBSERVER_VAULT_REPLAY');
        used.add(challenge.challenge);
        const raw=readKey();
        let blob;
        try{
            const row=exact(raw,[...Object.keys(identity),'blob','blobSha256']);
            need(Object.entries(identity).every(([key,value])=>row[key]===value),'DECAM_OBSERVER_VAULT_PROTECTED_IDENTITY');
            blob=Buffer.from(row.blob,'base64');
            const current=hash(raw);
            need((keyRecordPin===undefined||keyRecordPin===current)&&PIN.test(row.blobSha256)&&
                 blob.length>0&&blob.toString('base64')===row.blob&&hash(blob)===row.blobSha256,
                 'DECAM_OBSERVER_VAULT_BLOB');
            keyRecordPin=current;
            const key=custody.open(blob,row.blobSha256);
            recheck();
            const signature=crypto.sign(null,payload,key);
            need(crypto.verify(null,payload,observerKey,signature),'DECAM_OBSERVER_VAULT_SIGNED_KEY');
            return signature;
        }finally{
            blob?.fill(0);
            if(Buffer.isBuffer(raw))raw.fill(0);
        }
    };
}

function bindInstalledObserver({chain,trustObservation,python,readCurrentScope,live}){
    need(process.env.COMPUTERNAME?.toUpperCase()===HOST&&trustObservation?.status==='ATTESTED'&&
         trustObservation.schema==='BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1'&&
         trustObservation.repositoryId===1299488083&&trustObservation.pullId===5592595238&&
         trustObservation.ownerComment?.authorId===304545711&&Number.isSafeInteger(trustObservation.ownerComment.id)&&
         trustObservation.ownerComment.id>0&&trustObservation.localAndPublishedTrustMatch===true&&
         trustObservation.selfProofsVerified===5&&trustObservation.trustSha256===TRUST&&
         chain?.trustSha256===TRUST&&hash(chain.trustRaw)===TRUST,'DECAM_OBSERVER_VAULT_ATTESTATION');
    const check=load(path.resolve(__dirname,'../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs'),'2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0');
    const reviewed=check.verifyChain(chain);
    const base='C:\\ProgramData\\DSG-DECam-V4';
    const {bindKeyCustody}=load(path.join(base,'code','chiave.cjs'),'04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5');
    const publicFile=path.join(base,'public',ROLE,'key.json');
    const vault=path.join(base,'vault',ROLE,'key.dpapi.json');
    return bindVault({publicRaw:readBounded(publicFile),observerKey:reviewed.keys.observer,
        python,bindKeyCustody,readKey:()=>readBounded(vault),readCurrentScope,live});
}

function bindObservedProof({chain,trustObservation,python,live,observerPublicKey,observerKeySha256,
                            readLease,observeWindow,verifyWin32}){
    const {bindLocalObserver}=load(path.resolve(__dirname,
        '../BKL046-MARS-DECam-Osservatore-Locale-V4-20261210/osservatore-locale.cjs'),'21cbbff71639540b24a2bf0b133b9bf7e4908db09e5ce406f3b68fe94922d28f');
    const attach=sign=>bindLocalObserver({subjectSha256:chain.subjectSha256,observerPublicKey,observerKeySha256,
        readLease,observeWindow,verifyWin32,sign});
    const {scope}=attach(()=>{throw Error('DECAM_OBSERVER_SCOPE_ONLY');});
    const sign=bindInstalledObserver({chain,trustObservation,python,readCurrentScope:scope,live});
    return Object.freeze({scope,respond:challenge=>attach(raw=>sign(raw,challenge)).respond(challenge)});
}
module.exports={bindVault,bindInstalledObserver,bindObservedProof};
