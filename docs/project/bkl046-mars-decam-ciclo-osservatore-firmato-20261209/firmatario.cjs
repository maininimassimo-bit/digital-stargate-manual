'use strict';

const crypto=require('node:crypto');
const {verifyChain}=require('../BKL046-MARS-DECam-Firmatario-V3-20261209/autorita.cjs');
const OP='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const SHA=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const digest=value=>crypto.createHash('sha256').update(value).digest('hex');

function canonical(value){
    if(Array.isArray(value)) return '['+value.map(canonical).join(',')+']';
    if(value&&typeof value==='object') return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function requireExact(actual,expected,error){
    if(canonical(actual)!==canonical(expected)) throw Error(error);
}

function makeIssuer({chain,readClaim,readReservation,readPreparedStart,readCloseTarget,actionStore,signCustodied}){
    const verified=verifyChain(chain);
    const {enrollment,owner,operatorGrantSha256,enrollmentSha256,subjectSha256,keys,program}=verified;
    if([readClaim,readReservation,readPreparedStart,readCloseTarget,actionStore?.claim,signCustodied]
        .some(value=>typeof value!=='function')) throw Error('DECAM_ISSUER_CONFIGURATION');
    const enrollmentClaim={operation:OP,sessionNonce:enrollment.sessionNonce,enrollmentSha256,operatorGrantSha256,subjectSha256};
    let phase='BOUND',failed=false,startBinding=null,startObservation=null;

    function observed(request,action){
        requireExact(readClaim(),enrollmentClaim,'DECAM_ISSUER_ENROLLMENT_CLAIM');
        const live=readReservation();
        if(live?.operation!==OP||live?.reservation!==request.reservation||live?.session!==request.session||
           !Number.isSafeInteger(live.originalParentPid)||live.originalParentPid<1||
           ![live.activeSha256,live.originalSha256].every(value=>SHA.test(value))||
           live.currentSha256!==program.currentSha256||live.r4ManifestSha256!==program.r4ManifestSha256)
            throw Error('DECAM_ISSUER_R4_SCOPE');
        const common={action,operation:OP,reservation:live.reservation,session:live.session,slot:program.slot};
        if(action==='START_NATIVE'){
            const material=readPreparedStart();
            if(material?.reservation!==live.reservation||material?.originalParentPid!==live.originalParentPid||
               ![material?.entrySha256,material?.bindingSha256].every(value=>SHA.test(value))||
               material?.timeBudgetSha256!==program.timeBudgetSha256||
               material?.profileFragmentSha256!==program.profileFragmentSha256||
               material?.profileContractSha256!==program.profileContractSha256||
               material?.librarySha256!==program.librarySha256)
                throw Error('DECAM_ISSUER_START_MATERIAL');
            requireExact(request,{...common,entrySha256:material.entrySha256,bindingSha256:material.bindingSha256},
                         'DECAM_ISSUER_START_SCOPE');
        }else{
            const close=readCloseTarget();
            if(close?.originalHandleVerified!==true||close?.startPermitConsumed!==true||
               close?.reservation!==live.reservation||close?.originalParentPid!==live.originalParentPid||
               close?.session!==live.session||close?.bindingSha256!==startBinding||
               ![close?.frameSha256,close?.terminalSha256].every(value=>SHA.test(value))||!NONCE.test(close?.nonce)||
               !/^[A-Za-z0-9_-]{1,128}$/.test(close?.request)||
               !/^[1-9][0-9]{0,19}$/.test(close?.creationFiletime)||
               ![close?.pid,close?.hwnd].every(value=>Number.isSafeInteger(value)&&value>0))
                throw Error('DECAM_ISSUER_CLOSE_OBSERVATION');
            requireExact(request,{...common,descriptorSha256:program.descriptorSha256,bindingSha256:startBinding,
                         terminalSha256:close.terminalSha256,frameSha256:close.frameSha256,request:close.request,
                         nonce:close.nonce,pid:close.pid,hwnd:close.hwnd,creationFiletime:close.creationFiletime},
                         'DECAM_ISSUER_CLOSE_SCOPE');
        }
        return canonical({reservation:live.reservation,session:live.session,originalParentPid:live.originalParentPid,
                          activeSha256:live.activeSha256,originalSha256:live.originalSha256,
                          currentSha256:live.currentSha256,r4ManifestSha256:live.r4ManifestSha256});
    }

    return function issue(proposed,signal){
        if(failed) throw Error('DECAM_ISSUER_FENCED');
        try {
            if(!proposed||Object.getPrototypeOf(proposed)!==Object.prototype) throw Error('DECAM_ISSUER_REQUEST');
            const request=Object.freeze({...proposed});
            const action=request.action;
            if((phase==='BOUND'&&action!=='START_NATIVE')||(phase==='START_SIGNED'&&action!=='CLOSE_NATURAL')||
               phase==='CLOSE_SIGNED') throw Error('DECAM_ISSUER_ORDER');
            const opened=Date.now();
            if(signal?.aborted||opened<owner.notBeforeMs||opened>=owner.expiresAtMs)
                throw Error('DECAM_ISSUER_EXPIRED');
            const observation=observed(request,action);
            if(action==='CLOSE_NATURAL'&&observation!==startObservation) throw Error('DECAM_ISSUER_R4_DRIFT');
            const actionNonce=digest(canonical({action,sessionNonce:enrollment.sessionNonce,
                                               operatorGrantSha256,subjectSha256})).slice(0,32);
            const consumed=actionStore.claim({...enrollmentClaim,sessionNonce:actionNonce});
            if(consumed?.sessionNonce!==actionNonce||!SHA.test(consumed.recordSha256))
                throw Error('DECAM_ISSUER_ACTION_CLAIM');
            if(signal?.aborted||Date.now()>=owner.expiresAtMs||observed(request,action)!==observation)
                throw Error('DECAM_ISSUER_DRIFT_BEFORE_SIGN');
            const now=Date.now();
            const expiresAtMs=Math.min(owner.expiresAtMs,now+(action==='START_NATIVE'?20000:15000));
            if(signal?.aborted||now<opened||expiresAtMs<=now) throw Error('DECAM_ISSUER_SIGNING_TIME');
            const body={schema:'DECAM_ORION_ACTION_PERMIT_V1',...request,sessionNonce:enrollment.sessionNonce,
                        operatorGrantSha256,notBeforeMs:now,expiresAtMs};
            const raw=Buffer.from(canonical(body));
            const signature=signCustodied(Buffer.from(raw));
            if(!Buffer.isBuffer(signature)||signature.length!==64||!crypto.verify(null,raw,keys.operator,signature))
                throw Error('DECAM_ISSUER_SIGNATURE');
            if(signal?.aborted||Date.now()>=expiresAtMs||observed(request,action)!==observation)
                throw Error('DECAM_ISSUER_DRIFT_AFTER_SIGN');
            if(action==='START_NATIVE'){startBinding=request.bindingSha256;startObservation=observation;}
            phase=action==='START_NATIVE'?'START_SIGNED':'CLOSE_SIGNED';
            return Buffer.from(canonical({body,signature:signature.toString('base64')}));
        }catch(error){
            failed=true;
            throw error;
        }
    };
}

module.exports={makeIssuer};
