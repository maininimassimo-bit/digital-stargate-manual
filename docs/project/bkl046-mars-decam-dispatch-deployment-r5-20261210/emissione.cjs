'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');

const PYTHON='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const STORE='O:/BKL046-MARS-DECam-operazioni-v4/deployment-issuance-r5';
const PIN=/^[a-f0-9]{64}$/;
const ID=/^\d{1,20}:\d{1,20}:\d{1,20}$/;
const MAX_INPUT=131072;
const CHAIN_RAW=['trustRaw','subjectRaw','arbRaw','rqRaw','enrollmentRaw','ownerRaw'];
const CHAIN_PINS=['trustSha256','subjectSha256','installedEvidenceSha256','installedLauncherSha256',
    'installedPixInsightSha256','installedR4ManifestSha256','installedCurrentSha256','installedLibrarySha256',
    'installedProfileFragmentSha256','installedProfileContractSha256','installedTimeBudgetSha256',
    'installedObserverManifestSha256'];
const OWNER_PIN='520bf276946665a1e2ee27500106e28fd70bb4df363791e047e81dad36a48c6b';
const hash=raw=>createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}
function shape(row,fields){return row&&typeof row==='object'&&!Array.isArray(row)&&
    Object.keys(row).sort().join(',')===fields.slice().sort().join(',');}

function bytes(value,limit){
    need(typeof value==='string'&&value.length<=Math.ceil(limit/3)*4,'DECAM_DEPLOYMENT_ENTRY_BLOB');
    const raw=Buffer.from(value,'base64');
    need(raw.length>0&&raw.length<=limit&&raw.toString('base64')===value,'DECAM_DEPLOYMENT_ENTRY_BLOB');
    return raw;
}

function assemble(data,issue){
    need(shape(data,['scope','request'])&&shape(data.scope,['servicePid','imagePathSha256','consumptionIdentity'])&&
         Number.isSafeInteger(data.scope.servicePid)&&data.scope.servicePid>0&&data.scope.servicePid<=0xffffffff&&
         typeof data.scope.imagePathSha256==='string'&&PIN.test(data.scope.imagePathSha256)&&
         typeof data.scope.consumptionIdentity==='string'&&ID.test(data.scope.consumptionIdentity)&&
         shape(data.request,['schema','chain','handoff','handoffSha256'])&&data.request.schema==='BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1'&&
         shape(data.request.chain,[...CHAIN_RAW,...CHAIN_PINS]),'DECAM_DEPLOYMENT_ENTRY_INPUT');
    const handoff=bytes(data.request.handoff,32768);
    need(hash(handoff)===data.request.handoffSha256&&
        CHAIN_PINS.every(key=>typeof data.request.chain[key]==='string'&&PIN.test(data.request.chain[key])),
        'DECAM_DEPLOYMENT_ENTRY_PINS');
    const chain={...data.request.chain};
    for(const key of CHAIN_RAW) chain[key]=bytes(chain[key],16384);
    need(hash(chain.trustRaw)===chain.trustSha256&&hash(chain.subjectRaw)===chain.subjectSha256,
        'DECAM_DEPLOYMENT_ENTRY_MATERIAL');
    const result=issue({python:path.normalize(PYTHON),consumptionDirectory:path.normalize(STORE),...data.scope,chain,handoff});
    need(Buffer.isBuffer(result?.request)&&result.request.length>0&&result.request.length<=98304&&
         result.handoffSha256===data.request.handoffSha256&&hash(result.request)===result.jobFileSha256&&
         PIN.test(result.signedJobSha256),'DECAM_DEPLOYMENT_ENTRY_RESULT');
    return {schema:'BKL046_DECAM_DEPLOYMENT_RESPONSE_R5_V1',job:result.request.toString('base64'),
        handoffSha256:result.handoffSha256,jobFileSha256:result.jobFileSha256,signedJobSha256:result.signedJobSha256};
}

function production(raw){
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=MAX_INPUT,'DECAM_DEPLOYMENT_ENTRY_LENGTH');
    const source=path.resolve(__dirname,'../BKL046-MARS-DECam-Attestazione-Servizio-R5-20261210/collega.cjs');
    need(fs.realpathSync.native(source).toLowerCase()===source.toLowerCase()&&hash(fs.readFileSync(source))===OWNER_PIN,
         'DECAM_DEPLOYMENT_ENTRY_OWNER_CODE');
    return assemble(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw)),
        require(source).issueWithOwnerAttestation);
}

if(require.main===module){
    try{
        const raw=Buffer.alloc(MAX_INPUT+1);
        let filled=0;
        while(filled<raw.length){
            const count=fs.readSync(0,raw,filled,raw.length-filled,null);
            if(count===0)break;
            filled+=count;
        }
        console.log(JSON.stringify(production(raw.subarray(0,filled))));
    }catch(error){
        console.error(/^(?:DECAM|MARS_AUTH)_[A-Z0-9_]{1,70}$/.test(error.message)?
            error.message:'DECAM_DEPLOYMENT_ENTRY_FAILED');
        process.exitCode=13;
    }
}
module.exports={assemble};