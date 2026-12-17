"use strict";

const crypto=require("node:crypto");
const operation="BKL046_MARS_ZTF_ORIENTATION_ONLY";
const roles=["arb","rq","deployment","operator"];
const actions=["ACQUIRE","START_ORIENTATION_PROBE","CLOSE_ORIENTATION_PROBE","RELEASE_ORIENTATION_PROBE"];
const names=["launcherSha256","pixInsightSha256","r4ManifestSha256","frozenInputsSha256"];
const claimNames=["action","claimSha256","sessionNonce"];
const admissionNames=["operation","reservation","session","originalParentPid","activeSha256","originalSha256"];
const pin=/^[a-f0-9]{64}$/;
const uuid4=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const hash=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object') return '{' + Object.keys(value).sort()
        .map(k => JSON.stringify(k) + ':' + canonical(value[k])).join(',') + '}';
    return JSON.stringify(value);
}

function decode(raw) {
    if (!Buffer.isBuffer(raw) || !raw.length || raw.length > 65536) throw Error('MARS_AUTH_BYTES');
    const result = JSON.parse(raw.toString('utf8'));
    if (!Buffer.from(canonical(result)).equals(raw)) throw Error('MARS_AUTH_NONCANONICAL');
    return result;
}

function fields(body, keys) {
    if (!body || typeof body !== 'object' || Array.isArray(body) ||
        Object.keys(body).sort().join(',') !== [...keys].sort().join(',')) throw Error('MARS_AUTH_FIELDS');
}

function link(body, expected, reason) {
    if (Object.entries(expected).some(([k,v])=>body[k]!==v)) throw Error(reason);
}

function pub(encoded) {
    if (typeof encoded !== 'string') throw Error('MARS_AUTH_KEY');
    const key = crypto.createPublicKey({key:Buffer.from(encoded,'base64'),type:'spki',format:'der'});
    if (key.asymmetricKeyType!=='ed25519' ||
        key.export({type:'spki',format:'der'}).toString('base64')!==encoded) throw Error('MARS_AUTH_KEY');
    return key;
}

function signed(raw,key) {
    const envelope=decode(raw);
    fields(envelope,['body','signature']);
    const sig=Buffer.from(envelope.signature,'base64');
    if (sig.length!==64 || sig.toString('base64')!==envelope.signature ||
        !crypto.verify(null,Buffer.from(canonical(envelope.body)),key,sig)) throw Error('MARS_AUTH_SIGNATURE');
    return envelope.body;
}

function atTime(body, now, reason) {
    if (![body.notBeforeMs,body.expiresAtMs,now].every(Number.isSafeInteger) ||
        body.notBeforeMs<=0 || now<body.notBeforeMs || now>=body.expiresAtMs) throw Error(reason);
}

function openProbeAuthority({trustRaw,trustSha256,subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,
    ownerRaw,installed,claimStore,readLive,readPrepared,readCloseEvidence,readExitEvidence,signInsideVault}) {
    fields(installed,names);
    if(!names.every(name=>pin.test(installed[name]))||hash(trustRaw)!==trustSha256||
        hash(subjectRaw)!==subjectSha256||![readLive,readPrepared,readCloseEvidence,readExitEvidence,
        claimStore?.claim,claimStore?.bind,claimStore?.join].every(fn=>typeof fn==="function"))
        throw Error("ZTF_PROBE_AUTH_CONFIGURATION");
    const trust=decode(trustRaw),subject=decode(subjectRaw);
    fields(trust,["schema",...roles]);
    if(trust.schema!=="ZTF_ORIENTATION_ROLE_TRUST_V1"||new Set(roles.map(role=>trust[role])).size!==roles.length)
        throw Error("ZTF_PROBE_AUTH_TRUST");
    const keys=Object.fromEntries(roles.map(role=>[role,pub(trust[role])]));
    fields(subject,["schema","operation","host","qualification",...names]);
    link(subject,{schema:"ZTF_ORIENTATION_SUBJECT_V1",operation,host:"DSG-SHARED",
                  qualification:"READ_ONLY_ORIENTATION",...installed},"ZTF_PROBE_AUTH_SUBJECT");
    const arb=signed(arbRaw,keys.arb),rq=signed(rqRaw,keys.rq);
    const reviewFields=["schema","operation","subjectSha256","role","decision"];
    fields(arb,reviewFields);
    fields(rq,[...reviewFields,"arbSha256"]);
    const approval={schema:"ZTF_ORIENTATION_REVIEW_V1",operation,subjectSha256,decision:"APPROVED"};
    link(arb,{...approval,role:"ARB"},"ZTF_PROBE_AUTH_ARB");
    link(rq,{...approval,role:"RQ",arbSha256:hash(arbRaw)},"ZTF_PROBE_AUTH_RQ");
    const enrollment=signed(enrollmentRaw,keys.deployment);
    const common={operation,subjectSha256,arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),operatorPublic:trust.operator};
    fields(enrollment,["schema","sessionNonce","notBeforeMs","expiresAtMs",...Object.keys(common)]);
    link(enrollment,{schema:"ZTF_ORIENTATION_ENROLLMENT_V1",...common},"ZTF_PROBE_AUTH_ENROLLMENT");
    if(!/^[a-f0-9]{32}$/.test(enrollment.sessionNonce))throw Error("ZTF_PROBE_AUTH_ENROLLMENT");
    const owner=signed(ownerRaw,keys.operator);
    fields(owner,["schema","operation","sessionNonce","enrollmentSha256","maxStarts","actions","notBeforeMs","expiresAtMs"]);
    link(owner,{schema:"ZTF_ORIENTATION_OPERATOR_GRANT_V1",operation,sessionNonce:enrollment.sessionNonce,
        enrollmentSha256:hash(enrollmentRaw),maxStarts:1},"ZTF_PROBE_AUTH_GRANT");
    if(canonical(owner.actions)!==canonical(actions)||owner.notBeforeMs<enrollment.notBeforeMs||
        owner.expiresAtMs>enrollment.expiresAtMs)throw Error("ZTF_PROBE_AUTH_GRANT");

    let stage=0,failed=false,claim=null,baseline=null,prepared=null,closed=null,pending=null;
    const claimFields={operation,sessionNonce:enrollment.sessionNonce,enrollmentSha256:hash(enrollmentRaw),
        operatorGrantSha256:hash(ownerRaw),subjectSha256};
    function valid(){
        atTime(enrollment,Date.now(),"ZTF_PROBE_AUTH_ENROLLMENT_TIME");
        atTime(owner,Date.now(),"ZTF_PROBE_AUTH_GRANT_TIME");
    }
    function guard(call){
        if(failed)throw Error("ZTF_PROBE_AUTH_FENCED");
        try{valid();return call();}
        catch(e){failed=true;throw e;}
    }
    function atStage(n){
        if(stage!==n)throw Error("ZTF_PROBE_AUTH_ORDER");
    }
    function live(){
        const current=readLive();
        fields(current,admissionNames);
        if(current.operation!==operation||!uuid4.test(current.reservation)||
            !Number.isSafeInteger(current.originalParentPid)||current.originalParentPid<1||
            !Number.isSafeInteger(current.session)||current.session<1||
            !pin.test(current.activeSha256)||!pin.test(current.originalSha256))
            throw Error("ZTF_PROBE_AUTH_ADMISSION");
        if(baseline!==null&&canonical(current)!==baseline)throw Error("ZTF_PROBE_AUTH_DRIFT");
        baseline=canonical(current);
        return current;
    }
    function acquire(){return guard(()=>{
        atStage(0);
        const accepted=claimStore.claim(claimFields);
        if(!pin.test(accepted?.recordSha256)||accepted.sessionNonce!==enrollment.sessionNonce)
            throw Error("ZTF_PROBE_AUTH_CLAIM");
        claim=accepted;
        stage=1;
        return {action:"ACQUIRE",claimSha256:claim.recordSha256,sessionNonce:claim.sessionNonce};
    });}
    function bind(){return guard(()=>{
        atStage(1);
        claimStore.bind(claimFields,claim,live());
        stage=2;
        return true;
    });}
    function join(proof){return guard(()=>{
        atStage(0);
        fields(proof,claimNames);
        link(proof,{action:"ACQUIRE",sessionNonce:enrollment.sessionNonce},"ZTF_PROBE_AUTH_CLAIM");
        claim={sessionNonce:proof.sessionNonce,recordSha256:proof.claimSha256};
        claimStore.join(claimFields,claim,live());
        stage=2;
        return true;
    });}
    function checkProof(request,packet){
        const body=signed(packet,keys.operator);
        fields(body,["schema","request","claimSha256","sessionNonce","grantSha256","notBeforeMs","expiresAtMs"]);
        link(body,{schema:"ZTF_ORIENTATION_ACTION_PERMIT_V1",claimSha256:claim.recordSha256,
            sessionNonce:claim.sessionNonce,grantSha256:hash(ownerRaw)},"ZTF_PROBE_AUTH_PERMIT_SCOPE");
        if(canonical(body.request)!==canonical(request)||body.notBeforeMs<owner.notBeforeMs||
            body.expiresAtMs>owner.expiresAtMs||body.expiresAtMs-body.notBeforeMs>10000)
            throw Error("ZTF_PROBE_AUTH_PERMIT_SCOPE");
        atTime(body,Date.now(),"ZTF_PROBE_AUTH_PERMIT_TIME");
        return body.expiresAtMs;
    }
    function verifyStart(request){
        fields(request,["action",...admissionNames,"scriptSha256","argvSha256","profileSlot","claimSha256"]);
        link(request,{...live(),action:"START_ORIENTATION_PROBE",claimSha256:claim.recordSha256},"ZTF_PROBE_AUTH_START");
        if(!pin.test(request.scriptSha256)||!pin.test(request.argvSha256)||!Number.isInteger(request.profileSlot)||
            request.profileSlot<2||request.profileSlot>256||canonical(request)!==canonical(readPrepared()))
            throw Error("ZTF_PROBE_AUTH_START");
    }
    function verifyClose(request){
        fields(request,["action","operation","reservation","request","session","pid","hwnd","creationFiletime",
            "observationSha256","screenshotSha256","windowSha256","scriptSha256","claimSha256"]);
        const admission=live();
        link(request,{action:"CLOSE_ORIENTATION_PROBE",operation,reservation:admission.reservation,
            scriptSha256:prepared.scriptSha256,claimSha256:claim.recordSha256,session:admission.session},"ZTF_PROBE_AUTH_CLOSE");
        if(![request.pid,request.hwnd].every(v=>Number.isSafeInteger(v)&&v>0)||request.pid===admission.originalParentPid||
            !/^[1-9][0-9]{0,19}$/.test(request.creationFiletime)||!/^[A-Za-z0-9_-]{1,128}$/.test(request.request)||
            !pin.test(request.observationSha256)||!pin.test(request.screenshotSha256)||!pin.test(request.windowSha256)||
            canonical(request)!==canonical(readCloseEvidence()))
            throw Error("ZTF_PROBE_AUTH_CLOSE");
    }
    function register(request,packet,phase,verify){
        atStage(phase);
        verify(request);
        pending={request:canonical(request),expires:checkProof(request,packet)};
        stage++;
        return {...pending};
    }
    function consume(received,request,phase,verify){
        atStage(phase);
        if(canonical(received)!==canonical(pending)||canonical(request)!==pending.request||Date.now()>=pending.expires)
            throw Error("ZTF_PROBE_AUTH_CONSUME");
        verify(request);
        if(Date.now()>=pending.expires)throw Error("ZTF_PROBE_AUTH_CONSUME");
        pending=null;
        stage++;
        return true;
    }
    function verifyRelease(proof){
        atStage(6);
        const {observationSha256,reservation}=closed;
        fields(proof,[...Object.keys(closed),"exitCode","windowGone","originalHandleVerified"]);
        link(proof,{...closed,exitCode:0,windowGone:true,originalHandleVerified:true},"ZTF_PROBE_AUTH_RELEASE");
        if(canonical(proof)!==canonical(readExitEvidence()))throw Error("ZTF_PROBE_AUTH_EXIT");
        live();
        return {action:"RELEASE_ORIENTATION_PROBE",reservation,observationSha256,
            claimSha256:claim.recordSha256,proofSha256:hash(canonical(proof))};
    }
    function release(proof,packet){
        const request=verifyRelease(proof);
        checkProof(request,packet);
        stage=7;
        const {proofSha256,...result}=request;
        return result;
    }
    function issue(request){return guard(()=>{
        if(typeof signInsideVault!=="function")throw Error("ZTF_PROBE_AUTH_VAULT");
        const action=request.action;
        let verifier,phase,proof;
        if(action===actions[1]){
            verifier=verifyStart;phase=2;
        }else if(action===actions[2]){
            verifier=verifyClose;phase=4;
        }else if(action===actions[3]){
            proof=readExitEvidence();
            if(canonical(verifyRelease(proof))!==canonical(request))throw Error("ZTF_PROBE_AUTH_RELEASE");
        }else{
            throw Error("ZTF_PROBE_AUTH_ACTION");
        }
        if(verifier){atStage(phase);verifier(request);}
        const now=Date.now();
        const body={schema:"ZTF_ORIENTATION_ACTION_PERMIT_V1",request,claimSha256:claim.recordSha256,
            sessionNonce:claim.sessionNonce,grantSha256:hash(ownerRaw),notBeforeMs:now,
            expiresAtMs:Math.min(now+10000,owner.expiresAtMs)};
        atTime(body,Date.now(),"ZTF_PROBE_AUTH_PERMIT_TIME");
        const signature=signInsideVault(Buffer.from(canonical(body)));
        if(!Buffer.isBuffer(signature)||signature.length!==64)throw Error("ZTF_PROBE_AUTH_VAULT");
        const packet=Buffer.from(canonical({body,signature:signature.toString("base64")}));
        if(verifier){
            const ticket=register(request,packet,phase,verifier);
            consume(ticket,request,phase+1,verifier);
            if(action===actions[1])prepared={...request};
            else closed={...request};
        }else{
            release(proof,packet);
        }
        return packet;
    });}
    valid();
    return Object.freeze({acquire,bind,join,issue,
        start:(request,packet)=>guard(()=>register(request,packet,2,verifyStart)),
        consumeStart:(proof,request)=>guard(()=>{
            const accepted=consume(proof,request,3,verifyStart);
            prepared={...request};
            return accepted;
        }),
        close:(request,packet)=>guard(()=>register(request,packet,4,verifyClose)),
        consumeClose:(proof,request)=>guard(()=>{
            const accepted=consume(proof,request,5,verifyClose);
            closed={...request};
            return accepted;
        }),
        release:(proof,packet)=>guard(()=>release(proof,packet))
    });
}

module.exports={openProbeAuthority};
