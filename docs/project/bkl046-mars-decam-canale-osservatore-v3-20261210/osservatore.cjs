'use strict';

const crypto=require('node:crypto');
const SCHEMA='BKL046_DECAM_INTERACTIVE_WINDOW_V1';
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const SHA=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const UUID=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const FILETIME=/^[1-9][0-9]{0,19}$/;
const POLICY_MS=5000;
const BYTES=4096;

function need(ok,reason){if(!ok)throw Error(reason);}
function canonical(row){
    if(row&&typeof row==='object')
        return '{'+Object.keys(row).sort().map(key=>JSON.stringify(key)+':'+canonical(row[key])).join(',')+'}';
    return JSON.stringify(row);
}
function raw(row){return Buffer.from(canonical(row));}
function pin(bytes){return crypto.createHash('sha256').update(bytes).digest('hex');}
function integer(value){return Number.isSafeInteger(value)&&value>0;}
function same(left,right){return canonical(left)===canonical(right);}

function scope(subjectSha256,lease,ticket){
    const {
        operation,reservation,originalParentPid,originalParentFiletime,session,currentSha256,
        activeSha256,originalSha256
    }=lease;
    const {pid,hwnd,creationFiletime,imageSha256,bindingSha256,terminalSha256,frameSha256,request,nonce}=ticket;
    need(operation===OPERATION&&ticket.operation===operation&&UUID.test(reservation)&&ticket.reservation===reservation&&
         ticket.originalParentPid===originalParentPid&&integer(originalParentPid)&&FILETIME.test(originalParentFiletime)&&
         ticket.session===session&&integer(session)&&integer(pid)&&pid!==originalParentPid&&integer(hwnd)&&
         FILETIME.test(creationFiletime)&&/^[A-Za-z0-9_-]{1,128}$/.test(request)&&NONCE.test(nonce)&&
         [subjectSha256,currentSha256,activeSha256,originalSha256,imageSha256,bindingSha256,terminalSha256,frameSha256]
             .every(value=>typeof value==='string'&&SHA.test(value)),
         'DECAM_WINDOW_WITNESS_SCOPE');
    return Object.freeze({subjectSha256,operation,reservation,originalParentPid,originalParentFiletime,session,
        currentSha256,activeSha256,originalSha256,pid,hwnd,creationFiletime,imageSha256,bindingSha256,
        terminalSha256,frameSha256,request,nonce});
}

function proof(challenge,observedMs){
    return {schema:SCHEMA,challengeSha256:pin(raw(challenge)),observation:challenge.scope,observedMs};
}

function respondWindowChallenge(challenge,{subjectSha256,readLease,readExpectedWindow,verifyWin32,sign,now=Date.now}){
    const first=now();
    need(challenge?.schema===SCHEMA&&NONCE.test(challenge.challenge)&&
         Number.isSafeInteger(challenge.issuedMs)&&Number.isSafeInteger(challenge.expiresMs)&&
         challenge.issuedMs<=first&&first<challenge.expiresMs&&challenge.expiresMs-challenge.issuedMs===POLICY_MS,
         'DECAM_WINDOW_WITNESS_CHALLENGE');
    const ticket=readExpectedWindow();
    const expected=scope(subjectSha256,readLease(),ticket);
    need(same(expected,challenge.scope)&&verifyWin32(ticket)===true,'DECAM_WINDOW_WITNESS_LOCAL_READBACK');
    const time=now();
    need(time>=first&&time<challenge.expiresMs&&same(scope(subjectSha256,readLease(),readExpectedWindow()),expected),
         'DECAM_WINDOW_WITNESS_OBSERVATION_DRIFT');
    const body=proof(challenge,time);
    const signature=sign(raw(body));
    need(Buffer.isBuffer(signature)&&signature.length===64,'DECAM_WINDOW_WITNESS_SIGNATURE_TYPE');
    return raw({body,signature:signature.toString('base64')});
}

function bindChallengeFactory({subjectSha256,observerPublicKey,observerKeySha256,readLease,now=Date.now}){
    need(observerPublicKey?.asymmetricKeyType==='ed25519'&&
         pin(observerPublicKey.export({type:'spki',format:'der'}))===observerKeySha256,
         'DECAM_WINDOW_WITNESS_KEY_PIN');
    return function prepareWindow(ticket){
        const bound=Object.freeze({...ticket});
        const observed=scope(subjectSha256,readLease(),bound);
        const issuedMs=now();
        const challenge=Object.freeze({schema:SCHEMA,challenge:crypto.randomBytes(16).toString('hex'),
            issuedMs,expiresMs:issuedMs+POLICY_MS,scope:observed});
        let consumed=false;
        function verify(packet){
            need(!consumed,'DECAM_WINDOW_WITNESS_CHALLENGE_CONSUMED');
            consumed=true;
            need(Buffer.isBuffer(packet)&&packet.length>0&&packet.length<=BYTES,'DECAM_WINDOW_WITNESS_PACKET_SIZE');
            const signed=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(packet));
            need(packet.equals(raw(signed))&&Object.keys(signed).sort().join(',')==='body,signature'&&
                 typeof signed.signature==='string','DECAM_WINDOW_WITNESS_PACKET_CANONICAL');
            const {body}=signed, signature=Buffer.from(signed.signature,'base64');
            const latest=now();
            need(signature.length===64&&signature.toString('base64')===signed.signature&&
                 crypto.verify(null,raw(body),observerPublicKey,signature),'DECAM_WINDOW_WITNESS_SIGNATURE');
            need(Number.isSafeInteger(body.observedMs)&&body.observedMs>=issuedMs&&body.observedMs<=latest&&
                 latest<challenge.expiresMs&&same(body,proof(challenge,body.observedMs)),
                 'DECAM_WINDOW_WITNESS_PROOF_SCOPE');
            need(same(scope(subjectSha256,readLease(),bound),observed),'DECAM_WINDOW_WITNESS_LEASE_DRIFT');
            return true;
        }
        return Object.freeze({challenge,verify});
    };
}

function bindRemoteWindowVerifier({exchange,...authority}){
    const prepare=bindChallengeFactory(authority);
    return ticket=>{
        const {challenge,verify}=prepare(ticket);
        return verify(exchange(challenge));
    };
}

module.exports={bindChallengeFactory,bindRemoteWindowVerifier,respondWindowChallenge};
