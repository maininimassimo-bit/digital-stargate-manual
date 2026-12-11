'use strict';

const {verifyActionPacket,verifyChain}=require('./autorita.cjs');
const ACTIONS=['START_NATIVE','CLOSE_NATURAL'];
const COMMON=['action','operation','reservation','session','slot','bindingSha256'];
const CLOSE_FIELDS=['request','nonce','descriptorSha256','terminalSha256','frameSha256','pid','hwnd','creationFiletime'];
const HASH=/^[a-f0-9]{64}$/;

function need(value,reason){if(!value)throw Error(reason);}

// exchange owns the peer-checked pipe. It sends its ACK only when verifyReply returns true.
function makeSignerClient({chain,scope,claim,readLease,live,exchange}){
    const reviewed=verifyChain(chain);
    need([readLease,live,exchange].every(fn=>typeof fn==='function')&&
        claim?.action==='ACQUIRE'&&claim.sessionNonce===reviewed.enrollment.sessionNonce&&HASH.test(claim.claimSha256),
        'DECAM_CLIENT_CONFIGURATION');
    need(scope.operation===reviewed.enrollment.operation&&
        scope.descriptorSha256===reviewed.program.descriptorSha256,'DECAM_CLIENT_CONFIGURATION');
    const bound=Object.freeze({...scope});
    let phase=0, pending=false, fenced=false, bindingSha256, firstLease;

    function checkLive(signal){
        need(!signal?.aborted&&live()===true,'DECAM_CLIENT_CANCELLED_OR_STALE');
        const lease=readLease();
        need(['operation','reservation','session','originalParentPid'].every(name=>lease[name]===bound[name])&&
            lease.currentSha256===reviewed.program.currentSha256&&
            lease.r4ManifestSha256===reviewed.program.r4ManifestSha256&&
            [lease.activeSha256,lease.originalSha256].every(value=>HASH.test(value)),'DECAM_CLIENT_R4_SCOPE');
        return JSON.stringify([lease.activeSha256,lease.originalSha256]);
    }

    return async function issue(target,signal){
        if(fenced||pending){fenced=true;throw Error('DECAM_CLIENT_FENCED');}
        pending=true;
        try{
            const action=ACTIONS[phase];
            const extra=phase===0?['entrySha256']:CLOSE_FIELDS;
            const request=Object.freeze({...target});
            need(action&&request.action===action&&
                Object.keys(request).length===COMMON.length+extra.length&&
                [...COMMON,...extra].every(name=>Object.hasOwn(request,name))&&
                ['operation','reservation','session'].every(name=>request[name]===bound[name])&&
                request.slot===reviewed.program.slot&&HASH.test(request.bindingSha256),'DECAM_CLIENT_REQUEST_SCOPE');
            if(phase===0) need(HASH.test(request.entrySha256),'DECAM_CLIENT_START_SCOPE');
            else need(request.bindingSha256===bindingSha256&&request.request===bound.request&&
                request.nonce===bound.nonce&&request.descriptorSha256===bound.descriptorSha256&&
                HASH.test(request.terminalSha256)&&HASH.test(request.frameSha256)&&
                [request.pid,request.hwnd].every(value=>Number.isSafeInteger(value)&&value>0)&&
                typeof request.creationFiletime==='string'&&/^[1-9][0-9]{0,19}$/.test(request.creationFiletime),
                'DECAM_CLIENT_CLOSE_SCOPE');
            const baseline=checkLive(signal);
            need(phase===0||baseline===firstLease,'DECAM_CLIENT_R4_DRIFT');
            let accepted, called=false;
            const verifyReply=packet=>{
                if(called){fenced=true;return false;}
                called=true;
                try {
                    need(!fenced&&checkLive(signal)===baseline,'DECAM_CLIENT_R4_DRIFT');
                    const body=verifyActionPacket(packet,request,reviewed);
                    need(body.expiresAtMs-body.notBeforeMs<=(phase===0?20000:15000),'DECAM_CLIENT_PERMIT_TTL');
                    accepted=Buffer.from(packet);
                    return true;
                } catch {
                    fenced=true;
                    return false;
                }
            };
            const acknowledged=await exchange({request,verifyReply,signal});
            need(acknowledged===true&&accepted&&!fenced&&checkLive(signal)===baseline,'DECAM_CLIENT_UNVERIFIED_ACK');
            verifyActionPacket(accepted,request,reviewed);
            if(phase===0){
                bindingSha256=request.bindingSha256;
                firstLease=baseline;
            }
            phase++;
            return accepted;
        }catch(error){
            fenced=true;
            throw error;
        }finally{
            pending=false;
        }
    };
}

module.exports={makeSignerClient};
