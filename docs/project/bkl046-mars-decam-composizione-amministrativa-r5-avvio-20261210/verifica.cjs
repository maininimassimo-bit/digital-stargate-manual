'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const OP='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const HOST='DSG-SHARED';
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const HASH=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const COMPONENT=/^[A-Za-z0-9_-]+\/[A-Za-z0-9_.-]+$/;
const LIMIT=2*1024*1024;
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const isPin=value=>typeof value==='string'&&HASH.test(value);
function need(ok,label){if(!ok)throw Error(label);}
function canonical(row){
    if(Array.isArray(row))return '['+row.map(canonical).join(',')+']';
    if(row&&typeof row==='object')return '{'+Object.keys(row).sort().map(key=>JSON.stringify(key)+':'+canonical(row[key])).join(',')+'}';
    return JSON.stringify(row);
}
const encode=row=>Buffer.from(canonical(row));
function fields(row,wanted){
    return row&&Object.getPrototypeOf(row)===Object.prototype&&Object.keys(row).length===wanted.length&&
        wanted.every(key=>Object.hasOwn(row,key));
}
function packet(raw,max=16384){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=max,'DECAM_COMPOSITION_LENGTH');
    const row=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(raw.equals(encode(row)),'DECAM_COMPOSITION_NONCANONICAL');
    return row;
}
function exact(row,expected,label){need(encode(row).equals(encode(expected)),label);}
function signature(raw,key){
    const row=packet(raw);
    need(fields(row,['body','signature'])&&typeof row.signature==='string','DECAM_COMPOSITION_SIGNATURE_FORMAT');
    const sig=Buffer.from(row.signature,'base64');
    need(key?.type==='public'&&key.asymmetricKeyType==='ed25519'&&sig.length===64&&
        sig.toString('base64')===row.signature&&crypto.verify(null,encode(row.body),key,sig),
        'DECAM_COMPOSITION_SIGNATURE');
    return row.body;
}

function readBounded(root, relative, maximum){
    need(typeof relative==='string'&&COMPONENT.test(relative)&&!relative.endsWith('.')&&
        !relative.split('/').some(part=>['.','..'].includes(part)),'DECAM_COMPOSITION_PATH');
    const file=path.join(root,...relative.split('/'));
    const final=fs.realpathSync.native(file);
    const before=fs.lstatSync(file,{bigint:true});
    need(final.toLowerCase()===file.toLowerCase()&&before.isFile()&&!before.isSymbolicLink()&&before.nlink===1n&&
        before.size>0n&&before.size<=BigInt(maximum),'DECAM_COMPOSITION_PATH');
    const handle=fs.openSync(file,'r');
    function same(stat){
        return ['dev','ino','size','mtimeNs','birthtimeNs'].every(key=>stat[key]===before[key]);
    }
    try{
        need(same(fs.fstatSync(handle,{bigint:true})),'DECAM_COMPOSITION_OPEN_DRIFT');
        const raw=Buffer.alloc(Number(before.size));
        need(fs.readSync(handle,raw,0,raw.length,0)===raw.length&&same(fs.fstatSync(handle,{bigint:true}))&&
             same(fs.lstatSync(file,{bigint:true}))&&fs.realpathSync.native(file).toLowerCase()===file.toLowerCase(),
             'DECAM_COMPOSITION_READ_DRIFT');
        return raw;
    }finally{fs.closeSync(handle);}
}

function measurement({root,manifestRaw,requiredIds}){
    need(typeof root==='string'&&path.isAbsolute(root)&&
        fs.realpathSync.native(root).toLowerCase()===path.normalize(root).toLowerCase(),'DECAM_COMPOSITION_ROOT');
    need(Array.isArray(requiredIds)&&requiredIds.length>0&&new Set(requiredIds).size===requiredIds.length&&
        requiredIds.every(id=>typeof id==='string'&&/^[a-z][A-Za-z0-9]+$/.test(id)),'DECAM_COMPOSITION_REQUIRED');
    const manifest=packet(manifestRaw,65536);
    need(fields(manifest,['schema','operation','host','files'])&&
         manifest.schema==='BKL046_DECAM_SCM_COMPOSITION_V1'&&manifest.operation===OP&&manifest.host===HOST&&
         Array.isArray(manifest.files)&&manifest.files.length===requiredIds.length,
         'DECAM_COMPOSITION_MANIFEST');
    const entries=new Map();
    const seen=new Set();
    for(const entry of manifest.files){
        need(fields(entry,['id','path','sha256','size'])&&requiredIds.includes(entry.id)&&!entries.has(entry.id)&&
             typeof entry.path==='string'&&COMPONENT.test(entry.path)&&!seen.has(entry.path.toLowerCase())&&
             isPin(entry.sha256)&&Number.isSafeInteger(entry.size)&&entry.size>0&&entry.size<=LIMIT,
             'DECAM_COMPOSITION_MEMBER');
        entries.set(entry.id,Object.freeze({...entry}));
        seen.add(entry.path.toLowerCase());
    }
    const rootPin=fs.lstatSync(root,{bigint:true});
    const manifestSha256=hash(manifestRaw);
    function recheck(){
        const observed=fs.lstatSync(root,{bigint:true});
        need(rootPin.isDirectory()&&!rootPin.isSymbolicLink()&&
             ['dev','ino','birthtimeNs'].every(key=>rootPin[key]===observed[key])&&
             fs.realpathSync.native(root).toLowerCase()===path.normalize(root).toLowerCase(),
             'DECAM_COMPOSITION_ROOT_DRIFT');
        for(const entry of entries.values()){
            const raw=readBounded(root,entry.path,entry.size);
            need(raw.length===entry.size&&hash(raw)===entry.sha256,'DECAM_COMPOSITION_MEMBER_PIN');
        }
        return manifestSha256;
    }
    recheck();
    return Object.freeze({manifestSha256,recheck,files:Object.freeze(Object.fromEntries(entries))});
}

function scopeSubject(reviewed, measured, trustPin){
    need(isPin(trustPin)&&isPin(reviewed?.subjectSha256)&&isPin(reviewed?.program?.launcherSha256)&&
         isPin(measured?.manifestSha256)&&measured.recheck()===measured.manifestSha256,
         'DECAM_COMPOSITION_SUBJECT');
    return encode({schema:'BKL046_DECAM_SCM_COMPLETE_SUBJECT_V1',operation:OP,host:HOST,
        trustSha256:trustPin,compositionManifestSha256:measured.manifestSha256,
        scienceSubjectSha256:reviewed.subjectSha256,nativeParentManifestSha256:reviewed.program.launcherSha256});
}

function verify({reviewed,measured,trustPin,subjectRaw,arbRaw,rqRaw,enrollmentBindingRaw,clock=Date.now}){
    const expected=scopeSubject(reviewed,measured,trustPin);
    need(Buffer.isBuffer(subjectRaw)&&subjectRaw.equals(expected),'DECAM_COMPOSITION_SUBJECT');
    const common={schema:'BKL046_DECAM_SCM_COMPLETE_REVIEW_V1',operation:OP,host:HOST,
        decision:'APPROVED',subjectSha256:hash(expected)};
    const {keys,enrollment,owner,enrollmentSha256,operatorGrantSha256}=reviewed;
    const a=keys.arb.export({format:'der',type:'spki'});
    const q=keys.rq.export({format:'der',type:'spki'});
    need(!a.equals(q),'DECAM_COMPOSITION_REVIEW_INDEPENDENCE');
    exact(signature(arbRaw,keys.arb),{...common,role:'ARB'},'DECAM_COMPOSITION_ARB');
    exact(signature(rqRaw,keys.rq),{...common,role:'RQ',arbSha256:hash(arbRaw)},'DECAM_COMPOSITION_RQ');
    const binding=signature(enrollmentBindingRaw,keys.deployment);
    need(fields(binding,['schema','operation','host','subjectSha256','arbSha256','rqSha256','enrollmentSha256',
        'operatorGrantSha256','sessionNonce','notBeforeMs','expiresAtMs'])&&NONCE.test(enrollment.sessionNonce),
        'DECAM_COMPOSITION_ENROLLMENT');
    const expectedBinding={schema:'BKL046_DECAM_SCM_COMPLETE_ENROLLMENT_V1',operation:OP,host:HOST,
        subjectSha256:common.subjectSha256,arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),enrollmentSha256,
        operatorGrantSha256,sessionNonce:enrollment.sessionNonce,notBeforeMs:binding.notBeforeMs,expiresAtMs:binding.expiresAtMs};
    exact(binding,expectedBinding,'DECAM_COMPOSITION_ENROLLMENT');
    function recheck(){
        const now=clock();
        need([now,binding.notBeforeMs,binding.expiresAtMs,owner.notBeforeMs,owner.expiresAtMs,
            enrollment.notBeforeMs,enrollment.expiresAtMs].every(Number.isSafeInteger)&&
            Math.max(owner.notBeforeMs,enrollment.notBeforeMs)<=binding.notBeforeMs&&
            binding.notBeforeMs<=now&&now<binding.expiresAtMs&&
            binding.expiresAtMs<=Math.min(owner.expiresAtMs,enrollment.expiresAtMs),
            'DECAM_COMPOSITION_ENROLLMENT_TIME');
        need(measured.recheck()===measured.manifestSha256,'DECAM_COMPOSITION_MEASUREMENT_DRIFT');
        return true;
    }
    recheck();
    return Object.freeze({compositionSubjectSha256:common.subjectSha256,manifestSha256:measured.manifestSha256,
        enrollmentSha256,sessionNonce:enrollment.sessionNonce,expiresAtMs:binding.expiresAtMs,recheck});
}

const REQUIRED=Object.freeze(['nativeParentArchive','nativeParentManifest','operatorInstallManifest','operatorRuntimeArchive',
    'operatorControl','operatorVerifier','operatorDispatcher','operatorNativeBudget','operatorActivation','operatorDelivery',
    'deploymentRuntimeManifest','deploymentRuntimeArchive','deploymentInstaller','deploymentActivation','adminController',
    'adminChannel','adminBridge','adminTransport','launcherIdentity','launcherSession','launcher','launcherGate',
    'launcherSender','launcherPreparation','launchAuthority','launcherProcessAcl','liveTrustObserver','completeSession',
    'compositionVerifier','administrativeVerifier','operatorInstaller','controllerBootChannel',
    'controllerBootBridge','controllerBootEntry','controllerBootLauncher']);
function verifyCandidate({root,manifestRaw,chain,subjectRaw,arbRaw,rqRaw,enrollmentBindingRaw}){
    const code=path.resolve(__dirname,'../BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs');
    need(hash(fs.readFileSync(code))==='2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0'&&
         chain.trustSha256===TRUST,'DECAM_COMPOSITION_TRUST');
    const reviewed=require(code).verifyChain(chain);
    const measured=measurement({root,manifestRaw,requiredIds:REQUIRED});
    need(measured.files.nativeParentManifest.sha256===reviewed.program.launcherSha256&&
         measured.files.operatorNativeBudget.sha256===reviewed.program.timeBudgetSha256,
         'DECAM_COMPOSITION_NATIVE_DRIFT');
    return verify({reviewed,measured,trustPin:TRUST,subjectRaw,arbRaw,rqRaw,enrollmentBindingRaw});
}
module.exports={encode,measurement,scopeSubject,verify,verifyCandidate,REQUIRED};
