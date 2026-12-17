'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const PACKAGE=path.resolve(__dirname,'../BKL046-MARS-DECam-Pacchetto-SCM-V4-R5-20261210');
const BRIDGE=path.resolve(__dirname,'../BKL046-MARS-DECam-Pacchetto-SCM-V4-R4-20261210/manifest-sessione.json');
const INSTALL='3498133e1d0ad24400a291f99f973a661381364bb60cf5c39331784f31073d39';
const SESSION='c1b0af5f564e94359a95ece269ea2f50e59800e2b6e24f9bec0c7f10c96bb1a5';
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const HOST='DSG-SHARED';
const HASH=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const FILETIME=/^[1-9][0-9]{0,19}$/;
const UUID=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const KEYS=['trustRaw','subjectRaw','arbRaw','rqRaw','enrollmentRaw','ownerRaw'];
const INSTALLED=['installedEvidenceSha256','installedLauncherSha256','installedPixInsightSha256',
    'installedR4ManifestSha256','installedCurrentSha256','installedLibrarySha256','installedProfileFragmentSha256',
    'installedProfileContractSha256','installedTimeBudgetSha256','installedObserverManifestSha256'];
const LEASE_FIELDS=['operation','reservation','session','originalParentPid','originalParentFiletime','currentSha256',
    'r4ManifestSha256','activeSha256','originalSha256'];
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function need(ok,reason){if(!ok)throw Error(reason);}

function canonical(row){
    if(Array.isArray(row))return '['+row.map(canonical).join(',')+']';
    if(row&&typeof row==='object')
        return '{'+Object.keys(row).sort().map(key=>JSON.stringify(key)+':'+canonical(row[key])).join(',')+'}';
    return JSON.stringify(row);
}
const encode=row=>Buffer.from(canonical(row));
const matches=(left,right,fields)=>!!left&&!!right&&fields.every(key=>Object.hasOwn(left,key)&&Object.hasOwn(right,key)&&left[key]===right[key]);

function packagePins(){
    const raw=fs.readFileSync(path.join(PACKAGE,'manifest-installazione.json'));
    need(hash(raw)===INSTALL&&hash(fs.readFileSync(BRIDGE))===SESSION,'DECAM_JOB_ISSUER_PACKAGE_PIN');
    const install=JSON.parse(raw);
    const pins=new Map(install.files.map(row=>[row.file,row.sha256]));
    for(const [name,sha] of pins){
        need(hash(fs.readFileSync(path.join(PACKAGE,name)))===sha,'DECAM_JOB_ISSUER_PACKAGE_MEMBER');
    }
    const manifest=JSON.parse(fs.readFileSync(path.join(PACKAGE,'manifest-runtime.json')));
    need(manifest.observerManifestSha256===install.observerManifestSha256,'DECAM_JOB_ISSUER_OBSERVER');
    const parent=manifest.files.find(row=>row.runtimePath.endsWith('/manifest-candidato.json'));
    need(parent&&HASH.test(parent.sha256)&&HASH.test(manifest.nativeParentArchive.sha256),
        'DECAM_JOB_ISSUER_PARENT_PIN');
    return Object.freeze({dispatcherSha256:pins.get('dispatcher.py'),runtimeSha256:pins.get('runtime.zip'),
        manifestSha256:pins.get('manifest-runtime.json'),sessionManifestSha256:SESSION,
        observerManifestSha256:install.observerManifestSha256,launcherManifestSha256:parent.sha256,
        launcherArchiveSha256:manifest.nativeParentArchive.sha256});
}

function verifyAttestation(trust, trustPin){
    need(trust?.schema==='BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1'&&trust.status==='ATTESTED'&&
        trust.trustSha256===trustPin&&trust.localAndPublishedTrustMatch===true&&trust.selfProofsVerified===5&&
        trust.repositoryId===1299488083&&trust.pullId===5592595238&&trust.ownerComment?.authorId===304545711&&
        Number.isSafeInteger(trust.ownerComment.id)&&trust.ownerComment.id>0,'DECAM_JOB_ISSUER_ATTESTATION');
}

function issuer({chain,verifyChain,observeTrust,readLease,readAcquisition,consume,sign,trustedPin=TRUST}){
    need([verifyChain,observeTrust,readLease,readAcquisition,consume,sign].every(fn=>typeof fn==='function'),
        'DECAM_JOB_ISSUER_CONFIG');
    const pins=packagePins();
    const reviewed=verifyChain({...chain,installedObserverManifestSha256:pins.observerManifestSha256});
    need(chain.trustSha256===trustedPin&&Buffer.isBuffer(chain.trustRaw)&&hash(chain.trustRaw)===trustedPin&&
        reviewed.program.observerManifestSha256===pins.observerManifestSha256&&
        reviewed.program.launcherSha256===pins.launcherManifestSha256&&NONCE.test(reviewed.enrollment.sessionNonce),
        'DECAM_JOB_ISSUER_SUBJECT');
    const trust=observeTrust();
    verifyAttestation(trust,trustedPin);
    const trustReadback=encode(trust);
    let used=false;

    return handoffBytes=>{
        need(!used&&Buffer.isBuffer(handoffBytes)&&handoffBytes.length>0&&handoffBytes.length<=32768,
            'DECAM_JOB_ISSUER_HANDOFF');
        const immutable=Buffer.from(handoffBytes);
        const handoff=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(immutable));
        const original=handoff.fd3?.scope;
        const grant=handoff.fd3?.grant;
        // The 64-bit NTFS values are bound by the exact handoff bytes. Only the Python reader interprets them.
        const observed=readLease();
        need(observed.operation===OPERATION&&UUID.test(observed.reservation)&&observed.session>0&&
            Number.isSafeInteger(observed.originalParentPid)&&observed.originalParentPid>0&&FILETIME.test(observed.originalParentFiletime)&&
            matches(handoff.scope,observed,['operation','reservation','session','originalParentPid','currentSha256','r4ManifestSha256'])&&
            matches(original,observed,['operation','reservation','session','originalParentPid','originalParentFiletime'])&&
            matches(grant,observed,['operation','reservation','currentSha256','r4ManifestSha256','activeSha256','originalSha256'])&&
            reviewed.program.currentSha256===observed.currentSha256&&reviewed.program.r4ManifestSha256===observed.r4ManifestSha256&&
            [observed.activeSha256,observed.originalSha256,handoff.acquisitionSha256].every(pin=>HASH.test(pin)),
            'DECAM_JOB_ISSUER_LEASE');
        const acquired=readAcquisition();
        need(acquired?.action==='ACQUIRE'&&acquired.sessionNonce===reviewed.enrollment.sessionNonce&&
            acquired.claimSha256===handoff.acquisitionSha256,'DECAM_JOB_ISSUER_ACQUISITION');
        const notBeforeMs=Date.now();
        const expiresAtMs=Math.min(notBeforeMs+60000,reviewed.owner.expiresAtMs,reviewed.enrollment.expiresAtMs);
        need(notBeforeMs>=reviewed.owner.notBeforeMs&&notBeforeMs>=reviewed.enrollment.notBeforeMs&&
            expiresAtMs>notBeforeMs,'DECAM_JOB_ISSUER_EXPIRY');
        const body={...pins, schema:'BKL046_DECAM_SCM_JOB_V2',host:HOST,operation:OPERATION,
            enrollmentSha256:reviewed.enrollmentSha256,subjectSha256:reviewed.subjectSha256,
            sessionNonce:reviewed.enrollment.sessionNonce,ownerCommentId:trust.ownerComment.id,reservation:observed.reservation,
            activeSha256:observed.activeSha256,acquisitionSha256:acquired.claimSha256,handoffSha256:hash(immutable),
            notBeforeMs,expiresAtMs};
        function recheck(){
            const current=readAcquisition();
            need(matches(readLease(),observed,LEASE_FIELDS)&&encode(observeTrust()).equals(trustReadback)&&
                current.action===acquired.action&&current.sessionNonce===acquired.sessionNonce&&
                current.claimSha256===acquired.claimSha256&&Date.now()<expiresAtMs,'DECAM_JOB_ISSUER_DRIFT');
        }
        recheck();
        used=true;
        const payload=encode(body);
        need(consume({subjectSha256:body.subjectSha256,reservation:body.reservation,
            sessionNonce:body.sessionNonce,handoffSha256:body.handoffSha256,
            payloadSha256:hash(payload)})===true,'DECAM_JOB_ISSUER_ALREADY_USED');
        recheck();
        const signature=sign(payload);
        need(Buffer.isBuffer(signature)&&signature.length===64&&
            crypto.verify(null,payload,reviewed.keys.deployment,signature),'DECAM_JOB_ISSUER_KEY_ROLE');
        recheck();
        const encoded=encode({body,signature:signature.toString('base64')});
        const portable=Object.fromEntries([...INSTALLED,'trustSha256','subjectSha256'].map(key=>[key,chain[key]]));
        for(const key of KEYS)portable[key]=chain[key].toString('base64');
        portable.installedObserverManifestSha256=pins.observerManifestSha256;
        const request=encode({chain:portable,job:encoded.toString('base64'),trustObservation:trust});
        return Object.freeze({request,jobFileSha256:hash(request),signedJobSha256:hash(encoded),handoffSha256:body.handoffSha256});
    };
}
function bindJobConsumption(directory,expectedIdentity){
    const helper=path.resolve(__dirname,'../BKL046-MARS-DECam-Mandato-Differenziale-20261209/consumo.cjs');
    need(hash(fs.readFileSync(helper))==='5f486fcec61c644089384f4b21b0b1171e6ae9e5ee6da77bb889a203d670241a','DECAM_JOB_ISSUER_STORE_DEPENDENCY');
    const {directoryIdentity}=require(helper);
    need(typeof directory==='string'&&/^O:[\\/]/i.test(directory)&&path.normalize(directory)===directory&&
        fs.realpathSync.native(directory).toLowerCase()===directory.toLowerCase()&&
        directoryIdentity(directory)===expectedIdentity,'DECAM_JOB_ISSUER_STORE');
    const chain=new Map();
    for(let folder=directory;;folder=path.dirname(folder)){
        chain.set(folder,directoryIdentity(folder));
        if(path.dirname(folder)===folder)break;
    }
    function check(){
        for(const [folder,pin] of chain)
            need(directoryIdentity(folder)===pin,'DECAM_JOB_ISSUER_STORE_DRIFT');
    }
    return record=>{
        need(NONCE.test(record.sessionNonce)&&UUID.test(record.reservation)&&
            [record.subjectSha256,record.handoffSha256,record.payloadSha256].every(pin=>HASH.test(pin)),
            'DECAM_JOB_ISSUER_STORE_RECORD');
        check();
        const file=path.join(directory,record.sessionNonce+'.json');
        const raw=encode({schema:'BKL046_DECAM_SCM_JOB_ISSUANCE_V1',...record});
        let handle;
        try{handle=fs.openSync(file,'wx');}
        catch(error){if(error.code==='EEXIST')return false;throw error;}
        // An incomplete record still consumes this enrollment and is retained for inspection.
        try{
            fs.writeFileSync(handle,raw);
            fs.fsyncSync(handle);
            const opened=fs.fstatSync(handle,{bigint:true});
            const before=fs.lstatSync(file,{bigint:true});
            need(opened.isFile()&&opened.nlink===1n&&before.nlink===1n&&
                ['dev','ino','size','mtimeNs'].every(key=>before[key]===opened[key])&&
                fs.readFileSync(file).equals(raw),'DECAM_JOB_ISSUER_STORE_READBACK');
        }finally{fs.closeSync(handle);}
        check();
        return true;
    };
}

module.exports={issuer,packagePins,bindJobConsumption};
