'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {spawnSync}=require('node:child_process');

const PIN=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const NUMBER=/^(0|[1-9][0-9]{0,19})$/;
const UUID=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const PYTHON='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const READER='e2f617c960a635399731597db31a8bcb5eed769c5b194ca42a636ce139372094';
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const keys=(row,fields)=>row && Object.keys(row).sort().join(',')===fields.slice().sort().join(',');
const equal=(a,b)=>Object.keys(a).length===Object.keys(b).length&&Object.entries(a).every(([key,v])=>v===b[key]);

function need(test,label){if(!test)throw new Error(label);}

function checked(file,pin){
    need(path.isAbsolute(file)&&fs.realpathSync.native(file).toLowerCase()===file.toLowerCase()&&
         hash(fs.readFileSync(file))===pin,'DECAM_DEPLOYMENT_READER_PIN');
    return file;
}

function bindReadback({sample,claim,handoff}){
    need(typeof sample==='function'&&Buffer.isBuffer(handoff)&&keys(claim,
        ['operation','sessionNonce','enrollmentSha256','operatorGrantSha256','subjectSha256'])&&
        claim.operation===OPERATION&&NONCE.test(claim.sessionNonce)&&
        [claim.enrollmentSha256,claim.operatorGrantSha256,claim.subjectSha256].every(pin=>PIN.test(pin)),
        'DECAM_DEPLOYMENT_READER_CONFIG');
    const exact=Buffer.from(handoff);
    need(exact.length>0&&exact.length<=32768,'DECAM_DEPLOYMENT_READER_SIZE');
    const source=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(exact));
    const {scope,fd3:{scope:original,grant}}=source;
    const expected={operation:OPERATION,reservation:scope.reservation,session:scope.session,
        originalParentPid:scope.originalParentPid,originalParentFiletime:original.originalParentFiletime,
        currentSha256:scope.currentSha256,r4ManifestSha256:scope.r4ManifestSha256,
        activeSha256:grant.activeSha256,originalSha256:grant.originalSha256};
    need(scope.operation===OPERATION&&UUID.test(expected.reservation)&&Number.isSafeInteger(expected.session)&&
         expected.session>0&&Number.isSafeInteger(expected.originalParentPid)&&expected.originalParentPid>0&&
         NUMBER.test(expected.originalParentFiletime)&&expected.originalParentFiletime!=='0'&&
         [expected.activeSha256,expected.originalSha256,expected.currentSha256,expected.r4ManifestSha256,
             source.acquisitionSha256].every(pin=>PIN.test(pin)),'DECAM_DEPLOYMENT_READER_EXPECTATION');
    const request=exact.toString('base64');
    const wanted={action:'ACQUIRE',sessionNonce:claim.sessionNonce,claimSha256:source.acquisitionSha256};
    const claimCopy=Object.freeze({...claim});
    let identity,failed=false;
    const read=()=>{
        need(!failed,'DECAM_DEPLOYMENT_READER_FENCED');
        try {
            const row=sample({handoff:request,claim:claimCopy});
            need(keys(row,['lease','acquisition','acquisitionIdentity'])&&equal(row.lease,expected)&&
                 equal(row.acquisition,wanted)&&Array.isArray(row.acquisitionIdentity)&&
                 row.acquisitionIdentity.length===5&&row.acquisitionIdentity.every(n=>typeof n==='string'&&NUMBER.test(n)),
                 'DECAM_DEPLOYMENT_READER_SCOPE');
            const stamp=row.acquisitionIdentity.join(':');
            need(identity===undefined||stamp===identity,'DECAM_DEPLOYMENT_READER_DRIFT');
            identity=stamp;
            return row;
        }catch(error){failed=true;throw error;}
    };
    read();
    return Object.freeze({lease:()=>Object.freeze({...read().lease}),
        acquisition:()=>Object.freeze({...read().acquisition}),live(){read();return true;}});
}

function installedReader({python,servicePid,imagePathSha256,...input}){
    const reader=path.join(__dirname,'leggi.py');
    checked(python,PYTHON);
    need(Number.isSafeInteger(servicePid)&&servicePid>0&&PIN.test(imagePathSha256),'DECAM_DEPLOYMENT_READER_CONFIG');
    return bindReadback({...input,sample(row){
        checked(reader,READER);
        const command=JSON.stringify({...row,servicePid,imagePathSha256});
        const result=spawnSync(python,['-I','-S','-B',reader],{input:command,windowsHide:true,timeout:5000,
            maxBuffer:8192,encoding:'utf8'});
        if(result.status!==0){
            const label=result.stderr?.trim();
            throw Error(/^DECAM_[A-Z_]{1,70}$/.test(label)?label:'DECAM_DEPLOYMENT_READER_CHILD');
        }
        return JSON.parse(result.stdout);
    }});
}

function dependency(relative,pin){
    return require(checked(path.resolve(__dirname,'..',relative),pin));
}

function issueInstalled({python,servicePid,imagePathSha256,chain,handoff,observeTrust,consumptionDirectory,consumptionIdentity}){
    const {issuer,packagePins,bindJobConsumption}=dependency(
        'BKL046-MARS-DECam-Mandato-SCM-R5-20261210/mandato.cjs','fe76d27c191ab835db7f0d5018530f9700c93ed842f1595f94b4ab4c240c6be2');
    const {verifyChain}=dependency(
        'BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs','2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0');
    const {bindInstalled}=dependency(
        'BKL046-MARS-DECam-Custodia-Deployment-R5-20261210/custodia-deployment.cjs','6cb8ffa995b3958ea527dd41ce3517578124ad6663a1d175eabe71650f6bcefa');
    const exact=Buffer.from(handoff);
    const signed=Object.freeze(Object.fromEntries(Object.entries(chain).map(([key,value])=>
        [key,Buffer.isBuffer(value)?Buffer.from(value):value])));
    const reviewed=verifyChain({...signed,installedObserverManifestSha256:packagePins().observerManifestSha256});
    const {subjectSha256,enrollmentSha256,operatorGrantSha256}=reviewed;
    const claim={operation:OPERATION,sessionNonce:reviewed.enrollment.sessionNonce,
        subjectSha256,enrollmentSha256,operatorGrantSha256};
    const read=installedReader({python,servicePid,imagePathSha256,claim,handoff:exact});
    const sign=bindInstalled({python,servicePid,imagePathSha256,deploymentKey:reviewed.keys.deployment,
        subjectSha256,trustRaw:signed.trustRaw,lease:read.lease,live:read.live});
    const issue=issuer({chain:signed,verifyChain,observeTrust,readLease:read.lease,readAcquisition:read.acquisition,
        consume:bindJobConsumption(consumptionDirectory,consumptionIdentity),sign});
    return issue(exact);
}

module.exports={bindReadback,installedReader,issueInstalled};