'use strict';

const crypto=require('node:crypto');
const {signed,key}=require('./authority.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const hex=/^[0-9a-f]{64}$/;
const decimal=/^[1-9][0-9]{0,19}$/;
const op=/^[a-f0-9]{32}$/;
const guid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const identityFields=['operation','reservation','planSha256','sessionNonce','parentPid','pid','creationFiletime',
                      'session','hwnd','entrySha256','imageSha256'];
const core=['protocol',...identityFields,'observedAtMs','requestSha256'];
const reviewKeys=[...core,'status','consoleSha256','frameSha256','bindingSha256','receiptSha256',
    'idle','imagesOpen','unsavedDocuments','dialogs'];
const closeKeys=[...core,'uiReviewSha256','action','beforeFrameSha256','actionSha256','afterStateSha256',
    'windowAbsent','exitCode'];
function fields(value,expected) {
    if(!value||Object.keys(value).sort().join(',')!==[...expected].sort().join(','))
        throw Error('F06_UI_FIELDS');
}
function bytes(raw,limit,code) {
    if(!Buffer.isBuffer(raw)||raw.length===0||raw.length>limit)throw Error(code);
    return sha(raw);
}
function natural(s) {return Number.isSafeInteger(s)&&s>0;}
function bindIdentity(scope) {
    fields(scope,identityFields);
    const v={...scope};
    if(!op.test(v.operation)||!guid.test(v.reservation)||!op.test(v.sessionNonce)||
       !['planSha256','entrySha256','imageSha256'].every(k=>hex.test(v[k]))||
       !['parentPid','pid','session'].every(k=>natural(v[k]))||v.pid===v.parentPid||
       !decimal.test(v.creationFiletime)||!decimal.test(v.hwnd))
        throw Error('F06_UI_SCOPE');
    return Object.freeze(v);
}

function makeGraphicalVerifier({scope, supervisorPublic, now=Date.now}) {
    const expected=bindIdentity(scope),publicIdentity=key(supervisorPublic);
    const requests={};
    let reviewed=null,closed=false;
    function issue(kind) {
        if(requests[kind]||closed||(kind==='CLOSE'&&!reviewed))throw Error('F06_UI_CHALLENGE_ORDER');
        const startedAtMs=now();
        if(!natural(startedAtMs))throw Error('F06_UI_CLOCK');
        const challenge=crypto.randomBytes(32).toString('hex');
        const body=Object.freeze({kind,...expected,challenge,startedAtMs,expiresAtMs:startedAtMs+60_000,
                                  uiReviewSha256:reviewed?.sha256??null});
        const raw=Buffer.from(JSON.stringify(body));
        requests[kind]={requestSha256:sha(raw),startedAtMs,expiresAtMs:body.expiresAtMs,used:false};
        return raw;
    }
    function check(raw,kind,protocol,shape) {
        const request=requests[kind];
        if(!request||request.used||closed)throw Error('F06_UI_CHALLENGE_USED');
        const body=signed(raw,publicIdentity);
        fields(body,shape);
        for(const k of identityFields)if(expected[k]!==body[k])throw Error('F06_UI_IDENTITY:'+k);
        if(body.protocol!==protocol||body.requestSha256!==request.requestSha256)
            throw Error('F06_UI_REQUEST');
        const current=now();
        if(!natural(current)||current>=request.expiresAtMs||!natural(body.observedAtMs)||
           body.observedAtMs<request.startedAtMs||body.observedAtMs>current||current-body.observedAtMs>20_000)
            throw Error('F06_UI_STALE');
        return [body,request];
    }
    function acceptReview({packet,console,frame,windowBinding,resultReceipt}) {
        const [body,request]=check(packet,'REVIEW','DSG_BKL051_F06_UI_REVIEW_V1',reviewKeys);
        if(body.status!=='ACCEPTED'||body.idle!==true||
           !['imagesOpen','unsavedDocuments','dialogs'].every(k=>body[k]===0))
            throw Error('F06_UI_NOT_IDLE');
        if(bytes(console,65536,'F06_UI_CONSOLE_BYTES')!==body.consoleSha256||
           bytes(frame,16777216,'F06_UI_FRAME_BYTES')!==body.frameSha256||
           bytes(windowBinding,65536,'F06_UI_BINDING_BYTES')!==body.bindingSha256||
           bytes(resultReceipt,1048576,'F06_UI_RESULT_RECEIPT')!==body.receiptSha256)
            throw Error('F06_UI_REVIEW_PAYLOAD');
        const observed=JSON.parse(windowBinding.toString('utf8'));
        for(const k of ['pid','creationFiletime','session','hwnd'])if(observed[k]!==expected[k])
            throw Error('F06_UI_WINDOW_BINDING:'+k);
        request.used=true;
        reviewed=Object.freeze({sha256:sha(packet),observedAtMs:body.observedAtMs,frameSha256:body.frameSha256});
        return Object.freeze({operation:expected.operation,reservation:expected.reservation,parentPid:expected.parentPid,
            accepted:true,nativePid:expected.pid,nativeCreationFiletime:expected.creationFiletime,consoleSha256:body.consoleSha256});
    }
    function acceptClose({packet,beforeFrame,action,afterState}) {
        const [body,request]=check(packet,'CLOSE','DSG_BKL051_F06_UI_CLOSE_V1',closeKeys);
        if(!reviewed||body.uiReviewSha256!==reviewed.sha256||body.observedAtMs<reviewed.observedAtMs||
           body.action!=='WINDOW_CLOSE'||body.windowAbsent!==true||body.exitCode!==0)
            throw Error('F06_UI_CLOSE_STATE');
        if(bytes(beforeFrame,16777216,'F06_UI_FRAME_BYTES')!==body.beforeFrameSha256||
           bytes(action,65536,'F06_UI_ACTION_BYTES')!==body.actionSha256||
           bytes(afterState,65536,'F06_UI_AFTER_BYTES')!==body.afterStateSha256)
            throw Error('F06_UI_CLOSE_PAYLOAD');
        const after=JSON.parse(afterState.toString('utf8'));
        if(body.beforeFrameSha256!==reviewed.frameSha256||after.pid!==expected.pid||
           after.creationFiletime!==expected.creationFiletime||after.session!==expected.session||
           after.hwnd!==expected.hwnd||after.windowAbsent!==true||after.originalHandleSignaled!==true||
           after.exitCode!==0||after.requestSha256!==request.requestSha256||after.reservation!==expected.reservation)
            throw Error('F06_UI_CLOSE_WINDOW');
        request.used=true;
        closed=true;
        return Object.freeze({operation:expected.operation,reservation:expected.reservation,
            parentPid:expected.parentPid,normalCloseObserved:true,closePacketSha256:sha(packet),nativePid:expected.pid,
            nativeCreationFiletime:expected.creationFiletime,requiresOriginalNativeHandleExitCheck:true});
    }
    return Object.freeze({issueReview:()=>issue('REVIEW'),issueClose:()=>issue('CLOSE'),acceptReview,acceptClose});
}

module.exports={makeGraphicalVerifier};
