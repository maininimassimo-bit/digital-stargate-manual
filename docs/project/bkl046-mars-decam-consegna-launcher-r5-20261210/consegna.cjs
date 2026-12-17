'use strict';

const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const INSTALL='3498133e1d0ad24400a291f99f973a661381364bb60cf5c39331784f31073d39';
const DISPATCHER='4094815ad1d68dc6307771d3d26624e9f0e683d1ab173afb503617d3fb450432';
const SESSION='c1b0af5f564e94359a95ece269ea2f50e59800e2b6e24f9bec0c7f10c96bb1a5';
const DEPLOYMENT='DSGDecamV4Deployment';
const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const ENTRY='C:/ProgramData/DSG-DECam-V4/deployment-r5/runtime/BKL046-MARS-DECam-Dispatch-Deployment-R5-20261210/dispatcher.py';
const INSTALL_ROOT='C:/ProgramData/DSG-DECam-V4/operativo-r5';
const RAW=['trustRaw','subjectRaw','arbRaw','rqRaw','enrollmentRaw','ownerRaw'];
const PINS=['trustSha256','subjectSha256','installedEvidenceSha256','installedLauncherSha256',
    'installedPixInsightSha256','installedR4ManifestSha256','installedCurrentSha256','installedLibrarySha256',
    'installedProfileFragmentSha256','installedProfileContractSha256','installedTimeBudgetSha256','installedObserverManifestSha256'];
const HEX=/^[a-f0-9]{64}$/;
const sha=raw=>createHash('sha256').update(raw).digest('hex');
const isPin=value=>typeof value==='string'&&HEX.test(value);
const canonical=row=>Array.isArray(row)?'['+row.map(canonical).join(',')+']':row&&typeof row==='object'?
    '{'+Object.keys(row).sort().map(key=>JSON.stringify(key)+':'+canonical(row[key])).join(',')+'}':JSON.stringify(row);
function need(ok,reason){if(!ok)throw Error(reason);}
const encode=row=>Buffer.from(canonical(row));
const decode=raw=>JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));

function ordinal(row,fields){
    return row && Object.getPrototypeOf(row)===Object.prototype &&
        Object.keys(row).sort().join(',')===fields.slice().sort().join(',');
}

function bytes(value,limit){
    need(typeof value==='string'&&value.length<=Math.ceil(limit/3)*4,'DECAM_DEPLOYMENT_LINK_BASE64');
    const raw=Buffer.from(value,'base64');
    need(raw.length>0&&raw.length<=limit&&raw.toString('base64')===value,'DECAM_DEPLOYMENT_LINK_BASE64');
    return raw;
}

function deploymentImage(requestPin,policyPin){
    need([requestPin,policyPin].every(isPin),'DECAM_DEPLOYMENT_LINK_IMAGE');
    const windows=value=>value.replaceAll('/','\\');
    return sha(Buffer.from('"'+windows(PYTHON)+'" -I -S -B "'+windows(ENTRY)+'" '+requestPin+' '+policyPin));
}

function encodeChain(chain){
    const row={};
    for(const field of RAW){
        const raw=chain[field];
        need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=16384,'DECAM_DEPLOYMENT_LINK_CHAIN');
        row[field]=raw.toString('base64');
    }
    for(const field of PINS){
        need(isPin(chain[field]),'DECAM_DEPLOYMENT_LINK_CHAIN');
        row[field]=chain[field];
    }
    need(sha(chain.trustRaw)===row.trustSha256&&sha(chain.subjectRaw)===row.subjectSha256,'DECAM_DEPLOYMENT_LINK_CHAIN');
    return Object.freeze(row);
}

function bindDispatch({chain,trustObservation,policySha256,startDeployment,startOperator,verifyJob,clock=Date.now}){
    need([startDeployment,startOperator,verifyJob,clock].every(fn=>typeof fn==='function')&&isPin(policySha256)&&
         trustObservation?.status==='ATTESTED'&&trustObservation.trustSha256===chain.trustSha256&&
         Number.isSafeInteger(trustObservation.ownerComment?.id)&&trustObservation.ownerComment.id>0,
         'DECAM_DEPLOYMENT_LINK_CONFIG');
    const expectedChain=encodeChain(chain);
    const expectedTrust=encode(trustObservation);
    let used=false;
    return async function dispatch({handoff,handoffSha256,installationSha256,dispatcherSha256,sessionManifestSha256,signal}){
        need(!used&&!signal?.aborted&&Buffer.isBuffer(handoff)&&handoff.length>0&&handoff.length<=32768&&
             sha(handoff)===handoffSha256&&installationSha256===INSTALL&&dispatcherSha256===DISPATCHER&&
             sessionManifestSha256===SESSION,'DECAM_DEPLOYMENT_LINK_DISPATCH');
        used=true;
        const original=Buffer.from(handoff);
        const facts=decode(original);
        const request=encode({schema:'BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1',chain:expectedChain,
            handoff:original.toString('base64'),handoffSha256});
        need(request.length<126976,'DECAM_DEPLOYMENT_LINK_LENGTH');
        const requestSha256=sha(request);
        const imagePathSha256=deploymentImage(requestSha256,policySha256);
        const delivery=await startDeployment({request:Buffer.from(request),requestSha256,policySha256,imagePathSha256,signal});
        need(!signal?.aborted&&delivery?.service===DEPLOYMENT&&delivery.requestSha256===requestSha256&&
             delivery.imagePathSha256===imagePathSha256&&delivery.policySha256===policySha256&&
             delivery.serviceStopped===true&&delivery.exitCode===0&&Buffer.isBuffer(delivery.response)&&
             delivery.response.length>0&&delivery.response.length<=132096,'DECAM_DEPLOYMENT_LINK_RECEIPT');
        const data=decode(delivery.response);
        need(ordinal(data,['schema','job','handoffSha256','jobFileSha256','signedJobSha256'])&&
             data.schema==='BKL046_DECAM_DEPLOYMENT_RESPONSE_R5_V1'&&data.handoffSha256===handoffSha256&&
             [data.jobFileSha256,data.signedJobSha256].every(isPin),'DECAM_DEPLOYMENT_LINK_RESPONSE');
        const raw=bytes(data.job,98304);
        need(sha(raw)===data.jobFileSha256,'DECAM_DEPLOYMENT_LINK_JOB_PIN');
        const job=decode(raw);
        need(ordinal(job,['chain','job','trustObservation'])&&encode(job.chain).equals(encode(expectedChain))&&
             encode(job.trustObservation).equals(expectedTrust),'DECAM_DEPLOYMENT_LINK_AUTHORITY');
        const confirmed=verifyJob(job);
        need(confirmed.jobSha256===data.signedJobSha256&&confirmed.handoffSha256===handoffSha256&&
             confirmed.dispatcherSha256===dispatcherSha256&&confirmed.sessionManifestSha256===sessionManifestSha256&&
             confirmed.operation===facts.scope?.operation&&confirmed.reservation===facts.scope?.reservation&&
             confirmed.activeSha256===facts.fd3?.grant?.activeSha256&&confirmed.acquisitionSha256===facts.acquisitionSha256&&
             Number.isSafeInteger(confirmed.expiresAtMs)&&clock()<confirmed.expiresAtMs&&!signal?.aborted,
             'DECAM_DEPLOYMENT_LINK_SCOPE');
        return startOperator({job:raw,jobSha256:data.jobFileSha256,handoff:original,handoffSha256,
            installationSha256,dispatcherSha256,sessionManifestSha256,signal});
    };
}

function installedDispatch(options){
    const root=path.normalize(INSTALL_ROOT);
    const file=path.join(root,'verifica-richiesta.cjs');
    const dispatcher=path.join(root,'dispatcher.py');
    need(options.chain?.trustSha256===TRUST&&sha(fs.readFileSync(file))===
         'b08dc34690f42c213bbe1170eda4ea1be9a108db935fe59de57efc93a06dbd03'&&
         sha(fs.readFileSync(dispatcher))===DISPATCHER,'DECAM_DEPLOYMENT_LINK_INSTALLATION');
    const {verifyJob}=require(file);
    return bindDispatch({...options,verifyJob(envelope){
        return verifyJob({...envelope,installedRoot:path.join(root,'runtime'),installedDispatcherSha256:DISPATCHER},TRUST);
    }});
}

module.exports={bindDispatch,installedDispatch,deploymentImage};