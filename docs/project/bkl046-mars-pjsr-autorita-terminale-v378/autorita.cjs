'use strict';

const crypto = require('node:crypto');
const operation = 'BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001';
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

const plan='bbc407edd5284d4b74b8ed7347ff87e9f0876b585218f4cfce19a7fba65b0a84';
const image='76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943';
const manifest='61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150';
const host='DSG-SHARED';
const hex32=/^[a-f0-9]{32}$/;
const exact=(actual,expected,reason)=>{
    if(canonical(actual)!==canonical(expected)) throw Error(reason);
};

function verifyTerminalReceipt(raw, request) {
    const row=decode(raw);
    const {operation,reservation,request:requestId,nonce,frameSha256,terminalEvidenceSha256,window}=request;
    const windowIdentity=Object.fromEntries(['pid','hwnd','session','creationFiletime','windowClass']
        .map(key=>[key,window[key]]));
    const marker=['DSG_BKL046_PJSR_TERMINAL_V2',operation,reservation,requestId,nonce,frameSha256,
                  'OPEN_IMAGES=0'].join(' ');
    if(!pin.test(terminalEvidenceSha256)||!pin.test(row.transcriptSha256)||hash(raw)!==terminalEvidenceSha256)
        throw Error('PJSR_AUTH_TERMINAL_READBACK');
    exact(row,{schema:'BKL046_MARS_PJSR_TERMINAL_EVIDENCE_V2',reservation,request:requestId,frameSha256,
               marker,transcriptSha256:row.transcriptSha256,imageWindowCount:0,window:windowIdentity},
          'PJSR_AUTH_TERMINAL_SCOPE');
    return true;
}

function openAuthority({trustRaw,trustSha256,subjectRaw,subjectSha256,launcherSha256,profileSha256,
                        arbRaw,rqRaw,enrollmentRaw,claimStore,readLease,readTerminal,verifyExit}) {
    if(![trustSha256,subjectSha256,launcherSha256,profileSha256].every(x=>typeof x==='string'&&pin.test(x))||
       typeof claimStore?.claim!=='function'||typeof readLease!=='function'||typeof readTerminal!=='function'||typeof verifyExit!=='function')
        throw Error('PJSR_AUTH_CONFIGURATION');
    if(hash(trustRaw)!==trustSha256||hash(subjectRaw)!==subjectSha256) throw Error('PJSR_AUTH_PIN');
    const trust=decode(trustRaw);
    fields(trust,['schema',...roles]);
    if(trust.schema!=='MARS_PJSR_ROLE_TRUST_V1'||new Set(roles.map(role=>trust[role])).size!==roles.length)
        throw Error('PJSR_AUTH_ROLE_INDEPENDENCE');
    const keys=Object.fromEntries(roles.map(role=>[role,pub(trust[role])]));

    const common={operation,host,launcherSha256,profileSha256,planSha256:plan,pixInsightSha256:image,r4ManifestSha256:manifest};
    exact(decode(subjectRaw),{schema:'MARS_PJSR_NATIVE_SUBJECT_V2',...common},'PJSR_AUTH_SUBJECT_SCOPE');
    const review={schema:'MARS_PJSR_REVIEW_V1',operation,decision:'APPROVED',subjectSha256};
    exact(signed(arbRaw,keys.arb),{...review,role:'ARB'},'PJSR_AUTH_ARB_SCOPE');
    exact(signed(rqRaw,keys.rq),{...review,role:'RQ',arbSha256:hash(arbRaw)},'PJSR_AUTH_RQ_SCOPE');

    const enrollment=signed(enrollmentRaw,keys.deployment);
    const enrollmentScope={schema:'MARS_PJSR_ENROLLMENT_V2',...common,trustSha256,subjectSha256,
                           arbSha256:hash(arbRaw),rqSha256:hash(rqRaw),operator:trust.operator};
    fields(enrollment,[...Object.keys(enrollmentScope),'request','nonce','notBeforeMs','expiresAtMs']);
    link(enrollment,enrollmentScope,'PJSR_AUTH_ENROLLMENT_SCOPE');
    if(!hex32.test(enrollment.request)||!hex32.test(enrollment.nonce)) throw Error('PJSR_AUTH_REQUEST');
    const enrollmentSha256=hash(enrollmentRaw);
    atTime(enrollment,Date.now(),'PJSR_AUTH_ENROLLMENT_EXPIRED');

    let next=0, fenced=false, lease=null, witness=null, startProof=null, closeProof=null;
    function consume(request,permitRaw) {
        if(fenced) throw Error('PJSR_AUTH_FENCED');
        try {
            const action=actions[next];
            if(!action||request?.action!==action||request.operation!==operation||
               request.request!==enrollment.request||request.nonce!==enrollment.nonce||
               request.descriptorSha256!==plan)
                throw Error('PJSR_AUTH_ACTION_SCOPE');
            const permit=signed(permitRaw,keys.operator);
            const binding={schema:'MARS_PJSR_ACTION_V1',enrollmentSha256,
                           requestSha256:hash(Buffer.from(canonical(request)))};
            fields(permit,[...Object.keys(binding),'notBeforeMs','expiresAtMs']);
            link(permit,binding,'PJSR_AUTH_ACTION_SIGNATURE_SCOPE');
            const now=Date.now();
            atTime(enrollment,now,'PJSR_AUTH_ENROLLMENT_EXPIRED');
            atTime(permit,now,'PJSR_AUTH_ACTION_EXPIRED');
            if(permit.notBeforeMs<enrollment.notBeforeMs||permit.expiresAtMs>enrollment.expiresAtMs||
               permit.expiresAtMs-now>60000) throw Error('PJSR_AUTH_ACTION_TIME');

            const shared=['action','operation','reservation','request','nonce','descriptorSha256'];
            if(action==='ACQUIRE') {
                fields(request,shared);
                if(request.reservation!==null||readLease()!==null) throw Error('PJSR_AUTH_ACTIVE_RESERVATION');
                const consumed=claimStore.claim({operation,sessionNonce:enrollment.nonce,enrollmentSha256,
                                                operatorGrantSha256:hash(permitRaw),subjectSha256});
                if(consumed?.sessionNonce!==enrollment.nonce||!pin.test(consumed.recordSha256))
                    throw Error('PJSR_AUTH_CLAIM_UNCONFIRMED');
            } else {
                const current=readLease();
                if(!uuid4.test(request.reservation)||!Number.isSafeInteger(request.session)||request.session<=0||
                   current?.reservation!==request.reservation||current?.operation!==operation||
                   current.session!==request.session||!pin.test(current.activeSha256)||
                   !pin.test(current.originalSha256))
                    throw Error('PJSR_AUTH_LEASE');
                if(lease===null) lease={...current};
                exact(current,lease,'PJSR_AUTH_LEASE_DRIFT');
                shared.push('session','originalSha256');
                if(request.originalSha256!==lease.originalSha256) throw Error('PJSR_AUTH_ORIGINAL');
                if(action==='START_NATIVE') {
                    fields(request,[...shared,'sourceSha256','activeSha256','profileSha256','argv']);
                    if(request.activeSha256!==lease.activeSha256||request.profileSha256!==profileSha256||!pin.test(request.sourceSha256)||
                       !Array.isArray(request.argv)||request.argv.length!==6||
                       request.argv.some(value=>typeof value!=='string')||
                       request.argv[0].toLowerCase()!=='c:\\program files\\pixinsight\\bin\\pixinsight.exe'||
                       request.argv.slice(1,5).join(' ')!=='-n --automation-mode --no-startup-scripts --no-startup-check-updates'||
                       request.argv[5].toLowerCase()!=='-r=o:\\bkl046-mars-pjsr-ingresso-nativo-v354\\runs\\'+request.reservation+'\\witness.js')
                        throw Error('PJSR_AUTH_START_BOUNDARY');
                    startProof=JSON.parse(canonical(request));
                } else if(action==='CLOSE_NATURAL') {
                    fields(request,[...shared,'frameSha256','window','startIntentSha256','terminalEvidenceSha256']);
                    const window=request.window;
                    if(!startProof||!pin.test(request.frameSha256)||!pin.test(request.startIntentSha256)||
                       request.startIntentSha256!==hash(Buffer.from(canonical(startProof)))||
                       !Number.isSafeInteger(window?.pid)||window.pid<=0||window.session!==lease.session||
                       !/^[1-9][0-9]{0,19}$/.test(window.creationFiletime)||window.title!=='PixInsight'||
                       !Number.isSafeInteger(window.hwnd)||window.hwnd<=0||!window.windowClass||
                       window.exe?.toLowerCase()!==startProof.argv[0].toLowerCase())
                        throw Error('PJSR_AUTH_CLOSE_WINDOW');
                    witness={pid:window.pid,creationFiletime:window.creationFiletime};
                    closeProof=JSON.parse(canonical(request));
                } else {
                    fields(request,[...shared,'frameSha256','nativeExitSha256','closeRequestSha256']);
                    if(!closeProof||request.frameSha256!==closeProof.frameSha256||
                       request.closeRequestSha256!==hash(Buffer.from(canonical(closeProof)))||
                       !pin.test(request.nativeExitSha256)||
                       verifyExit(Object.freeze({...request}),Object.freeze({...witness}))!==true)
                        throw Error('PJSR_AUTH_RELEASE_PROOF');
                }
                if(action==='CLOSE_NATURAL')verifyTerminalReceipt(readTerminal(lease.reservation),closeProof);
                exact(readLease(),lease,'PJSR_AUTH_LEASE_DRIFT');
            }
            atTime(permit,Date.now(),'PJSR_AUTH_ACTION_EXPIRED');
            next++;
            return Object.freeze({request:JSON.parse(canonical(request)),expiresUtcMs:permit.expiresAtMs});
        } catch(error) {
            fenced=true;
            throw error;
        }
    }

    return Object.freeze({consume});
}

module.exports={openAuthority,operation,plan,image,manifest,canonical,verifyTerminalReceipt};
