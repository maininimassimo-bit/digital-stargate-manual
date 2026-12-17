'use strict';

const crypto = require('node:crypto');
const operation = 'BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC';
const descriptorPin = '3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7';
const roles = ['arb','rq','deployment','operator'];
const actions = ['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'];
const pin = /^[a-f0-9]{64}$/;
const uuid4 = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');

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

function openCheckedAuthority({trustRaw,trustSha256,subjectRaw,subjectSha256,arbRaw,rqRaw,enrollmentRaw,ownerRaw,
                       readReservation,claimStore,readOriginal,readTerminal,verifyExit,installedLauncherSha256,installedPixInsightSha256,installedR4ManifestSha256,installedEvidenceSha256,installedDescriptorRaw,validatedLaunchBindingSha256,readPreparedStart,signInsideVault,signPlanInsideVault}, claimOnly) {
    const requiredPins=[trustSha256,subjectSha256,installedLauncherSha256,installedPixInsightSha256,
        installedR4ManifestSha256,installedEvidenceSha256];
    const requiredReaders=[readReservation,claimStore?.claim];
    if(claimOnly) requiredReaders.push(claimStore?.bind);
    else {
        requiredPins.push(validatedLaunchBindingSha256);
        requiredReaders.push(readOriginal,readTerminal,verifyExit,readPreparedStart);
    }
    if (!requiredPins.every(value=>typeof value==='string' && pin.test(value)) ||
        requiredReaders.some(fn=>typeof fn!=='function'))
        throw Error('MARS_AUTH_CONFIG');
    if(signInsideVault!==undefined && typeof signInsideVault!=='function') throw Error('MARS_AUTH_VAULT_CONFIG');
    const trust=decode(trustRaw);
    if (hash(trustRaw)!==trustSha256) throw Error('MARS_AUTH_TRUST_PIN');
    fields(trust,['schema',...roles]);
    if (trust.schema!=='ZTF_SCIENCE_ROLE_TRUST_V1'||new Set(roles.map(role=>trust[role])).size!==roles.length)
        throw Error('MARS_AUTH_INDEPENDENT_ROLES');
    const keys=Object.fromEntries(roles.map(role=>[role,pub(trust[role])]));

    const subject=decode(subjectRaw);
    if (hash(subjectRaw)!==subjectSha256) throw Error('MARS_AUTH_SUBJECT_PIN');
    fields(subject,['schema','operation','host','launcherComplete','launcherSha256','pixInsightSha256','r4ManifestSha256','descriptorSha256','slot','evidenceSha256']);
    if (!Buffer.isBuffer(installedDescriptorRaw) || hash(installedDescriptorRaw)!==descriptorPin)
        throw Error('MARS_AUTH_V9_DESCRIPTOR_PIN');
    const descriptor=decode(installedDescriptorRaw);
    fields(descriptor,['schema','operation','host','slot','staticPlanSha256','dossierSha256','scienceSubjectSha256',
        'evidenceSha256','pixInsightSha256','pjsrSha256','r4ManifestSha256']);
    link(descriptor,{schema:'BKL046_MARS_ZTF_V9_OPERATION_DESCRIPTOR_V1',operation,host:'DSG-SHARED',
        pixInsightSha256:installedPixInsightSha256,r4ManifestSha256:installedR4ManifestSha256,
        evidenceSha256:installedEvidenceSha256,slot:1},'MARS_AUTH_V9_DESCRIPTOR_SCOPE');
    const program={launcherSha256:installedLauncherSha256,pixInsightSha256:installedPixInsightSha256,
        r4ManifestSha256:installedR4ManifestSha256,evidenceSha256:installedEvidenceSha256,
        descriptorSha256:descriptorPin,slot:descriptor.slot};
    link(subject,{schema:'ZTF_SCIENCE_NATIVE_LAUNCHER_SUBJECT_V1',operation,host:'DSG-SHARED',launcherComplete:true,
        ...program},'MARS_AUTH_SUBJECT_SCOPE');
    const reviewFields=['schema','operation','decision','role','subjectSha256'];
    const arb=signed(arbRaw,keys.arb),rq=signed(rqRaw,keys.rq);
    fields(arb,reviewFields);
    fields(rq,[...reviewFields,'arbSha256']);
    const review={schema:'ZTF_SCIENCE_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
    const arbSha256=hash(arbRaw),rqSha256=hash(rqRaw);
    link(arb,{...review,role:'ARB'},'MARS_AUTH_ARB_SCOPE');
    link(rq,{...review,role:'RQ',arbSha256},'MARS_AUTH_RQ_SCOPE');

    const enrollment=signed(enrollmentRaw,keys.deployment);
    const common={operation,host:'DSG-SHARED',subjectSha256,arbSha256,rqSha256,...program};
    fields(enrollment,['schema',...Object.keys(common),'notBeforeMs','expiresAtMs','sessionNonce','operatorPublic']);
    link(enrollment,{schema:'ZTF_SCIENCE_NATIVE_ENROLLMENT_V1',operatorPublic:trust.operator,...common},
        'MARS_AUTH_ENROLLMENT_SCOPE');
    if (typeof enrollment.sessionNonce!=='string'||!/^[a-f0-9]{32}$/.test(enrollment.sessionNonce))
        throw Error('MARS_AUTH_ENROLLMENT_NONCE');
    const owner=signed(ownerRaw,keys.operator);
    fields(owner,['schema','enrollmentSha256','operation','sessionNonce','actions','notBeforeMs','expiresAtMs','maxStarts']);
    link(owner,{schema:'ZTF_SCIENCE_OPERATOR_GRANT_V1',enrollmentSha256:hash(enrollmentRaw),operation,
        sessionNonce:enrollment.sessionNonce,maxStarts:1},'MARS_AUTH_OWNER_SCOPE');
    if (canonical(owner.actions)!==canonical(actions)||!(owner.notBeforeMs>=enrollment.notBeforeMs)||
        !(owner.expiresAtMs<=enrollment.expiresAtMs)) throw Error('MARS_AUTH_OWNER_ACTIONS');

    let next=0, failed=false, usage=null, startProof=null, closeProof=null, binding=null, terminalBinding=null, baseline=null;
    function validTime(){
        const now=Date.now();
        atTime(enrollment,now,'MARS_AUTH_ENROLLMENT_TIME');
        atTime(owner,now,'MARS_AUTH_OWNER_TIME');
    }
    function live(expected){
        const row=readReservation();
        if(!uuid4.test(expected)||row?.reservation!==expected||row?.operation!==operation||
           !Number.isSafeInteger(row?.session)||row.session<1||!Number.isSafeInteger(row?.originalParentPid)||
           row.originalParentPid<1||![row.activeSha256,row.originalSha256].every(x=>pin.test(x)))
            throw Error('MARS_AUTH_RESERVATION');
        const state=canonical(Object.fromEntries(['reservation','operation','session','originalParentPid','activeSha256','originalSha256']
            .map(key=>[key,row[key]])));
        if(baseline!==null && state!==baseline)throw Error('MARS_AUTH_RESERVATION_DRIFT');
        baseline=state;
        return row;
    }
    function guarded(action){
        if(failed)throw Error('MARS_AUTH_FENCED');
        try{validTime();return action();}catch(e){failed=true;throw e;}
    }
    function permit(packet,request){
        const body=signed(packet,keys.operator);
        fields(body,['schema',...Object.keys(request),'sessionNonce','operatorGrantSha256','notBeforeMs','expiresAtMs']);
        link(body,{schema:'ZTF_SCIENCE_ACTION_PERMIT_V1',...request,sessionNonce:enrollment.sessionNonce,
                   operatorGrantSha256:hash(ownerRaw)},'MARS_AUTH_ACTION_PACKET_SCOPE');
        if(body.notBeforeMs<owner.notBeforeMs||body.expiresAtMs>owner.expiresAtMs)
            throw Error('MARS_AUTH_ACTION_PACKET_TIME');
        atTime(body,Date.now(),'MARS_AUTH_ACTION_PACKET_TIME');
        live(request.reservation);
        return body.expiresAtMs;
    }
    validTime();
    const claimFields=Object.freeze({operation,sessionNonce:enrollment.sessionNonce,
        enrollmentSha256:hash(enrollmentRaw),operatorGrantSha256:hash(ownerRaw),subjectSha256});
    let ownedClaim=null, joinedReservation=null, planIssued=false;
    function acquire(){return guarded(()=>{
        if(next!==0)throw Error('MARS_AUTH_ORDER');
        const claim=claimStore.claim(claimFields);
        if(claim?.sessionNonce!==enrollment.sessionNonce||!pin.test(claim?.recordSha256))
            throw Error('MARS_AUTH_CLAIM_UNCONFIRMED');
        validTime();
        ownedClaim=claim;usage=claim.recordSha256;next=1;
        return Object.freeze({action:'ACQUIRE',claimSha256:usage,sessionNonce:enrollment.sessionNonce});
    });}
    function bindClaim(reservation){return guarded(()=>{
        if(next!==1 || ownedClaim===null || joinedReservation!==null || typeof claimStore.bind!=="function")
            throw Error("MARS_AUTH_CLAIM_BIND_ORDER");
        claimStore.bind(claimFields,ownedClaim,live(reservation));
        live(reservation);
        joinedReservation=reservation;
        return true;
    });}
    if(claimOnly) return Object.freeze({acquire,bindClaim});

    function joinClaim(reservation,proof){return guarded(()=>{
        if(next!==0 || typeof claimStore.join!=="function")throw Error("MARS_AUTH_CLAIM_JOIN_ORDER");
        fields(proof,["action","claimSha256","sessionNonce"]);
        link(proof,{action:"ACQUIRE",sessionNonce:enrollment.sessionNonce},"MARS_AUTH_CLAIM_JOIN_SCOPE");
        const claim={sessionNonce:proof.sessionNonce,recordSha256:proof.claimSha256};
        claimStore.join(claimFields,claim,live(reservation));
        live(reservation);
        usage=claim.recordSha256;joinedReservation=reservation;next=1;
        return true;
    });}
    function equals(left,right){return canonical(left)===canonical(right);}
    function awaiting(phase){if(next!==phase) throw Error('MARS_AUTH_ORDER');}
    function current(proof){
        if(Date.now()>=proof.expiresMs) throw Error('MARS_AUTH_PERMIT_EXPIRED');
        live(proof.reservation);
    }

    function checkStart(request){
        awaiting(1);
        if(joinedReservation!==null && request.reservation!==joinedReservation)
            throw Error("MARS_AUTH_CLAIM_RESERVATION");
        fields(request,['action','operation','reservation','session','slot','bindingSha256','entrySha256','profileSlot','startupScriptSha256','argvSha256']);
        link(request,{action:'START_NATIVE',operation,slot:program.slot,entrySha256:descriptor.pjsrSha256,
            bindingSha256:validatedLaunchBindingSha256},'MARS_AUTH_START_SCOPE');
        if(![request.bindingSha256,request.entrySha256,request.startupScriptSha256,request.argvSha256].every(x=>pin.test(x)) ||
           !Number.isInteger(request.profileSlot) || request.profileSlot<2 || request.profileSlot>256 ||
           live(request.reservation).session!==request.session || !equals(readPreparedStart(),request))
            throw Error('MARS_AUTH_START_SCOPE');
    }
    function start(request,packet){return guarded(()=>{
        checkStart(request);
        const expiresMs=permit(packet,request);
        startProof=Object.freeze({...request,expiresMs});
        next=2;
        return startProof;
    });}
    function consumeStart(seen,request){return guarded(()=>{
        awaiting(2);
        if(!equals(seen,startProof)||!equals({...request,expiresMs:startProof.expiresMs},startProof)||
           Object.hasOwn(request,'expiresMs')) throw Error('MARS_AUTH_START_CONSUMPTION');
        current(startProof);
        if(!equals(readPreparedStart(),request)) throw Error('MARS_AUTH_START_CUSTODY_DRIFT');
        current(startProof);
        next=3;
        return true;
    });}
    function assertRunning(expected){return guarded(()=>{
        awaiting(3);
        if(expected!==startProof.reservation) throw Error('MARS_AUTH_START_LOST');
        live(startProof.reservation);
        return true;
    });}

    function observeClose(request){
        const original=readOriginal();
        const terminal=readTerminal();
        link(original,{pid:request.pid,hwnd:request.hwnd,session:request.session,
            creationFiletime:request.creationFiletime,originalHandleVerified:true},
            'MARS_AUTH_CLOSE_ORIGINAL');
        link(terminal,{receiptSha256:request.terminalSha256,descriptorSha256:request.descriptorSha256,
            bindingSha256:request.bindingSha256,operation,reservation:request.reservation,
            request:request.request,nonce:request.nonce,slot:request.slot,session:request.session},
            'MARS_AUTH_CLOSE_TERMINAL');
        if (terminal.readbackVerified!==true || !pin.test(terminal.receiptReadSha256) ||
            !pin.test(terminal.continuationStartSha256) ||
            terminal.outcome!=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW")
            throw Error("MARS_AUTH_CLOSE_TERMINAL_READBACK");
        live(request.reservation);
        return canonical({receiptReadSha256:terminal.receiptReadSha256,
            continuationStartSha256:terminal.continuationStartSha256,outcome:terminal.outcome});
    }
    function checkClose(request){
        awaiting(3);
        // START_NATIVE has already been consumed. The grant and the held reservation now govern this run.
        live(startProof.reservation);
        fields(request,['action','operation','reservation','request','nonce','bindingSha256','descriptorSha256',
                        'slot','terminalSha256','frameSha256','pid','hwnd','session','creationFiletime']);
        link(request,{action:'CLOSE_NATURAL',operation,reservation:startProof.reservation,slot:program.slot,
            session:startProof.session,bindingSha256:startProof.bindingSha256,
            descriptorSha256:program.descriptorSha256},'MARS_AUTH_CLOSE_SCOPE');
        if(![request.terminalSha256,request.frameSha256].every(x=>pin.test(x))||
           !/^[A-Za-z0-9_-]{1,128}$/.test(request.request)||!/^[a-f0-9]{32}$/.test(request.nonce)||
           !/^[1-9][0-9]{0,19}$/.test(request.creationFiletime)||
           ![request.pid,request.hwnd].every(x=>Number.isSafeInteger(x)&&x>0)) throw Error('MARS_AUTH_CLOSE_SCOPE');
        return observeClose(request);
    }
    function close(request,packet){return guarded(()=>{
        terminalBinding=checkClose(request);
        const expiresMs=permit(packet,request);
        binding=Object.freeze({...request});
        closeProof=Object.freeze({...binding,expiresMs});
        next=4;
        return closeProof;
    });}
    function consumeClose(seen,request){return guarded(()=>{
        awaiting(4);
        if(!equals(seen,closeProof)||!equals(request,binding)) throw Error('MARS_AUTH_CLOSE_CONSUMPTION');
        current(closeProof);
        if (observeClose(binding)!==terminalBinding)
            throw Error("MARS_AUTH_CLOSE_TERMINAL_READBACK_DRIFT");
        current(closeProof);
        next=5;
        return true;
    });}
    function release(proof){return guarded(()=>{
        awaiting(5);
        fields(proof,['reservation','terminalSha256','frameSha256','pid','creationFiletime',
                     'exitCode','windowGone','originalHandleVerified']);
        link(proof,{reservation:closeProof.reservation,terminalSha256:closeProof.terminalSha256,
            frameSha256:closeProof.frameSha256,pid:closeProof.pid,creationFiletime:closeProof.creationFiletime,
            exitCode:0,windowGone:true,originalHandleVerified:true},'MARS_AUTH_RELEASE_EXIT');
        if(verifyExit(Object.freeze({...proof}))!==true) throw Error('MARS_AUTH_EXIT_UNVERIFIED');
        live(proof.reservation);
        next=6;
        return Object.freeze({action:'RELEASE',reservation:proof.reservation,claimSha256:usage});
    });}
    function issuePlan(binding){return guarded(()=>{
        awaiting(1);
        if(planIssued||joinedReservation===null||typeof signPlanInsideVault!=="function")
            throw Error("MARS_AUTH_PLAN_ORDER");
        fields(binding,["operation","reservation","session","originalParentPid","activeSha256","originalSha256",
            "subjectSha256","entrySha256","descriptorSha256","nonce","workRoot","xspdEndpoint","endpoint",
            "request","invocations","orientation","profileSlot"]);
        const admission=live(joinedReservation);
        link(binding,{...admission,subjectSha256:descriptor.scienceSubjectSha256,entrySha256:descriptor.pjsrSha256,
                      descriptorSha256:program.descriptorSha256},"MARS_AUTH_PLAN_SCOPE");
        const frozen=canonical(binding);
        if(hash(frozen)!==validatedLaunchBindingSha256)throw Error("MARS_AUTH_PLAN_PIN");
        const body={schema:"BKL046_ZTF_SIGNED_R4_PLAN_V1",claimSha256:usage,sessionNonce:enrollment.sessionNonce,binding};
        const raw=Buffer.from(canonical(body),"utf8");
        const signature=signPlanInsideVault(raw);
        if(!Buffer.isBuffer(signature)||signature.length!==64||canonical(binding)!==frozen)
            throw Error("MARS_AUTH_PLAN_SIGNATURE");
        live(joinedReservation);
        validTime();
        planIssued=true;
        return Buffer.from(canonical({body,signature:signature.toString("base64")}),"utf8");
    });}
    const verifier={acquire,bindClaim,joinClaim,start,consumeStart,assertRunning,close,consumeClose,release};
    if(signInsideVault===undefined) return Object.freeze(verifier);

    function signPermit(request){
        validTime();
        const now=Date.now();
        const body={schema:'ZTF_SCIENCE_ACTION_PERMIT_V1',...request,
            sessionNonce:enrollment.sessionNonce,operatorGrantSha256:hash(ownerRaw),
            notBeforeMs:now,expiresAtMs:Math.min(now+10000,owner.expiresAtMs)};
        atTime(body,Date.now(),'MARS_AUTH_ACTION_PACKET_TIME');
        const signature=signInsideVault(Buffer.from(canonical(body),'utf8'));
        if(!Buffer.isBuffer(signature)||signature.length!==64)throw Error('MARS_AUTH_VAULT_SIGNATURE');
        return Buffer.from(canonical({body,signature:signature.toString('base64')}),'utf8');
    }
    function issueStart(request){return guarded(()=>{
        checkStart(request);
        const packet=signPermit(request);
        const proof=start(request,packet);
        return Object.freeze({packet,proof});
    });}
    function issueClose(request){return guarded(()=>{
        const seen=checkClose(request);
        const packet=signPermit(request);
        if(checkClose(request)!==seen)throw Error('MARS_AUTH_ISSUER_TERMINAL_DRIFT');
        const proof=close(request,packet);
        return Object.freeze({packet,proof});
    });}
    return Object.freeze({...verifier,issueStart,issueClose,issuePlan});
}

function openAuthority(options) {
    return openCheckedAuthority(options,false);
}

function openClaimAuthority(options) {
    const excluded=["validatedLaunchBindingSha256","signInsideVault","signPlanInsideVault"];
    if(excluded.some(name=>Object.hasOwn(options,name))) throw Error("MARS_AUTH_CLAIM_ONLY_CONFIG");
    return openCheckedAuthority(options,true);
}

module.exports={openAuthority,openClaimAuthority};