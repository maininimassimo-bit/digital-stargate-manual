'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const ROOT=path.dirname(__dirname);
const MANIFEST='BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210';
const FOLDER='BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210';
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const hash=raw=>createHash('sha256').update(raw).digest('hex');
const COMPONENTS=Object.freeze({
    innerComposition:MANIFEST+'/manifest-candidato.json',
    distributionArchive:MANIFEST+'/controller-runtime.zip',
    installEntry:FOLDER+'/installa.py',
    launchEntry:FOLDER+'/avvia.cjs',
    custodySetup:FOLDER+'/custodia.py',
    deploymentPolicyInstaller:FOLDER+'/installa-deployment.py',
    releaseVerifier:FOLDER+'/verifica-rilascio.cjs',
});
const PROOF=Object.freeze({manifestRaw:65536,subjectRaw:16384,arbRaw:16384,rqRaw:16384,enrollmentBindingRaw:16384});

function need(ok,label){if(!ok)throw Error(label);}
function pinned(relative,pin){
    const file=path.join(ROOT,relative);
    need(fs.realpathSync.native(file).toLowerCase()===file.toLowerCase()&&
        hash(fs.readFileSync(file))===pin,'DECAM_RELEASE_DEPENDENCY');
    return require(file);
}
const contract=pinned(MANIFEST+'/verifica.cjs','dfc1d2a9c450126290a5019ce2c9e5709c4c0f0ddb20036debbf69f645332381');

function proof(row){
    need(row&&typeof row==='object'&&Object.keys(row).length===Object.keys(PROOF).length,
        'DECAM_RELEASE_PROOF');
    return Object.fromEntries(Object.entries(PROOF).map(([field,max])=>{
        const text=row[field];
        need(typeof text==='string'&&text.length<=Math.ceil(max/3)*4,'DECAM_RELEASE_PROOF');
        const raw=Buffer.from(text,'base64');
        need(raw.length>0&&raw.length<=max&&raw.toString('base64')===text,'DECAM_RELEASE_PROOF');
        return [field,raw];
    }));
}

function verifyPair({reviewed,inner,measured,trustPin,release,clock}){
    need(inner.recheck()&&measured.files.innerComposition.sha256===inner.manifestSha256&&
        Object.entries(COMPONENTS).every(([id,relative])=>measured.files[id]?.path===relative),
        'DECAM_RELEASE_SCOPE');
    const approval=contract.verify({reviewed,measured,trustPin,...release,clock});
    need(approval.sessionNonce===inner.sessionNonce&&approval.enrollmentSha256===inner.enrollmentSha256&&
        approval.expiresAtMs===inner.expiresAtMs,'DECAM_RELEASE_ENROLLMENT_LINK');
    return approval;
}

function verifyRelease({chain,composition,release}){
    need(chain.trustSha256===TRUST,'DECAM_RELEASE_TRUST');
    const authority=pinned('BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs',
        '2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0');
    const reviewed=authority.verifyChain(chain);
    const inner=contract.verifyCandidate({root:ROOT,chain,...composition});
    const measured=contract.measurement({root:ROOT,manifestRaw:release.manifestRaw,requiredIds:Object.keys(COMPONENTS)});
    return verifyPair({reviewed,inner,measured,trustPin:TRUST,release});
}

if(require.main===module){
    try{
        const raw=fs.readFileSync(0);
        need(raw.length>0&&raw.length<=393216,'DECAM_RELEASE_LENGTH');
        const row=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
        const chain=Object.fromEntries(Object.entries(row.chain).map(([key,value])=>{
            if(!key.endsWith('Raw'))return [key,value];
            need(typeof value==='string'&&value.length<=43692,'DECAM_RELEASE_CHAIN');
            const bytes=Buffer.from(value,'base64');
            need(bytes.length>0&&bytes.length<=32768&&bytes.toString('base64')===value,'DECAM_RELEASE_CHAIN');
            return [key,bytes];
        }));
        const result=verifyRelease({chain,composition:proof(row.composition),release:proof(row.release)});
        const {compositionSubjectSha256,manifestSha256,enrollmentSha256,sessionNonce,expiresAtMs}=result;
        console.log(JSON.stringify({compositionSubjectSha256,manifestSha256,enrollmentSha256,sessionNonce,expiresAtMs}));
    }catch(error){
        console.error(/^(?:DECAM_|MARS_AUTH_)[A-Z0-9_]+$/.test(error.message)?error.message:'DECAM_RELEASE_FAILED');
        process.exitCode=13;
    }
}
module.exports={COMPONENTS,proof,verifyPair,verifyRelease};
