'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {spawnSync}=require('node:child_process');

const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const ENDPOINT='https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659';
const PYTHON='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const ATTESTATION='9a6e3811d4e1598d554938d891a858f911fb62362b39c18ca8799513f2590e58';
const ISSUER='75c719df7b1ec68320ec31064a6d085a80847774821e8e6dff0fee8f6cbc1500';

function need(condition,label){if(!condition)throw Error(label);}
function checked(file,pin){
    const location=path.normalize(file);
    need(path.isAbsolute(location)&&fs.realpathSync.native(location).toLowerCase()===location.toLowerCase()&&
         createHash('sha256').update(fs.readFileSync(location)).digest('hex')===pin,
         'DECAM_SERVICE_TRUST_CODE_PIN');
    return location;
}

function check(row){
    need(row?.schema==='BKL046_DECAM_V4_GITHUB_TRUST_OBSERVATION_V1'&&row.trustSha256===TRUST&&
         row.repositoryId===1299488083&&row.pullId===5592595238&&row.localAndPublishedTrustMatch===true&&
         row.selfProofsVerified===5&&row.admissionRequested===false&&
         row.commit==='55a47ac63f0ed67fa018fc40fdaf122a2b0f00fb'&&
         row.gitBlob==='871c7d47dce00b17be5e0315087582dd73c56615','DECAM_SERVICE_TRUST_SCOPE');
    const comment=row.ownerComment;
    if(row.status==='PENDING_OWNER_ATTESTATION'&&comment===null)throw Error('DECAM_SERVICE_TRUST_OWNER_PENDING');
    need(row.status==='ATTESTED'&&comment?.authorId===304545711&&Number.isSafeInteger(comment.id)&&
         comment.id>0&&comment.url===ENDPOINT+'#issuecomment-'+comment.id&&
         Number.isFinite(Date.parse(comment.createdAt))&&
         Date.parse(comment.updatedAt)>=Date.parse(comment.createdAt),'DECAM_SERVICE_TRUST_OWNER_SCOPE');
    return Object.freeze({...row,ownerComment:Object.freeze({...comment})});
}

function source(python){
    const runtime=checked(python,PYTHON);
    const script=path.join(__dirname,'attestazione-servizio.py');
    return ()=>{
        const output=spawnSync(runtime,['-I','-S','-B',checked(script,ATTESTATION)],{
            stdio:['ignore','pipe','pipe'],timeout:10000,maxBuffer:16384,encoding:'utf8',windowsHide:true,
        });
        need(output.status===0&&output.signal===null,'DECAM_SERVICE_TRUST_UNAVAILABLE');
        return check(JSON.parse(output.stdout));
    };
}

function issueWithOwnerAttestation({python,servicePid,imagePathSha256,chain,handoff,consumptionDirectory,consumptionIdentity}){
    const observeTrust=source(python);
    // Verify that issuance is currently possible before opening the R4 reader.
    const expected=JSON.stringify(observeTrust());
    const issuer=checked(path.resolve(__dirname,'../BKL046-MARS-DECam-Lettore-Deployment-R5-20261210/firmatario.cjs'),ISSUER);
    return require(issuer).issueInstalled({python:path.normalize(python),servicePid,imagePathSha256,
        chain,handoff,consumptionDirectory,consumptionIdentity,
        observeTrust(){
            const current=observeTrust();
            need(expected===JSON.stringify(current),'DECAM_SERVICE_TRUST_OWNER_CHANGED');
            return current;
        }});
}

module.exports={check,source,issueWithOwnerAttestation};