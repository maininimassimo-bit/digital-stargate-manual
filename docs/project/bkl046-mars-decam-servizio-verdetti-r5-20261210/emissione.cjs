'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const ROOT=path.dirname(__dirname);
const INSTALL='C:/ProgramData/DSG-DECam-V4/receipt-r5';
const FOLDER='BKL046-MARS-DECam-Dispatch-Ricevute-R5-20261210';
const HASH=/^[a-f0-9]{64}$/;
const MAX=393216;
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const hash=raw=>createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}
function exact(value,fields){return value&&typeof value==='object'&&!Array.isArray(value)&&
    Object.keys(value).length===fields.length&&fields.every(key=>Object.hasOwn(value,key));}
function load(relative,pin){
    const file=path.join(ROOT,relative);
    need(fs.realpathSync.native(file).toLowerCase()===file.toLowerCase()&&hash(fs.readFileSync(file))===pin,
         'DECAM_RECEIPT_WORKER_PIN');
    return require(file);
}
const {
    prepareCandidate,issueReviews,issueEnrollment,issueOperatorGrant,issueBindings,
}=load('BKL046-MARS-DECam-Emissione-Ricevute-R5-20261210/ricevute.cjs',
    'f6a7e9ed8b74420ec3f9550fc9247493b294b85ba7c38ad6d1b210f70dd03236');
const {bindRegister,stable}=load(FOLDER+'/registro.cjs',
    'e2d0d045613d2de38e65b501d6468aba82c28a5c29c61f9c300b5b49fef7d220');

function decode(text,limit){
    need(typeof text==='string'&&text.length<=Math.ceil(limit/3)*4,'DECAM_RECEIPT_WORKER_BLOB');
    const raw=Buffer.from(text,'base64');
    need(raw.length>0&&raw.length<=limit&&raw.toString('base64')===text,'DECAM_RECEIPT_WORKER_BLOB');
    return raw;
}
function allEncoded(row){return Object.fromEntries(Object.entries(row)
    .map(([key,value])=>[key,Buffer.isBuffer(value)?value.toString('base64'):value]));}
function reviews(row){
    need(exact(row,['science','composition','release']),'DECAM_RECEIPT_WORKER_REVIEWS');
    return Object.fromEntries(Object.entries(row).map(([key,value])=>[key,decode(value,16384)]));
}
function handle(request,prepared,signer){
    const {role,operation,inputs}=request;
    if(role==='arb'&&operation==='review'){
        need(exact(inputs,[]),'DECAM_RECEIPT_WORKER_REQUEST');
        return {receipts:allEncoded(issueReviews(prepared,{role,authority:signer}))};
    }
    if(role==='rq'&&operation==='review'){
        need(exact(inputs,['arb']),'DECAM_RECEIPT_WORKER_REQUEST');
        return {receipts:allEncoded(issueReviews(prepared,{role,arb:reviews(inputs.arb),authority:signer}))};
    }
    if(role==='deployment'&&operation==='enrollment'){
        need(exact(inputs,['arb','rq','window']),'DECAM_RECEIPT_WORKER_REQUEST');
        return {receipt:issueEnrollment(prepared,{arb:reviews(inputs.arb),rq:reviews(inputs.rq),
            window:inputs.window,authority:signer}).toString('base64')};
    }
    if(role==='operator'&&operation==='grant'){
        need(exact(inputs,['arb','rq','window','enrollmentRaw']),'DECAM_RECEIPT_WORKER_REQUEST');
        return {receipt:issueOperatorGrant(prepared,{arb:reviews(inputs.arb),rq:reviews(inputs.rq),
            window:inputs.window,enrollmentRaw:decode(inputs.enrollmentRaw,16384),authority:signer}).toString('base64')};
    }
    if(role==='deployment'&&operation==='bindings'){
        need(exact(inputs,['arb','rq','enrollmentRaw','ownerRaw']),'DECAM_RECEIPT_WORKER_REQUEST');
        const completed=issueBindings(prepared,{arb:reviews(inputs.arb),rq:reviews(inputs.rq),
            enrollmentRaw:decode(inputs.enrollmentRaw,16384),ownerRaw:decode(inputs.ownerRaw,16384),authority:signer});
        return Object.fromEntries(Object.entries(completed).map(([key,value])=>[key,allEncoded(value)]));
    }
    throw Error('DECAM_RECEIPT_WORKER_OPERATION');
}

function main(raw){
    need(raw.length>0&&raw.length<=MAX,'DECAM_RECEIPT_WORKER_LENGTH');
    const state=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(exact(state,['servicePid','requestSha256','request','approval','approvalSha256','reviewPolicySha256'])&&
        HASH.test(state.requestSha256)&&HASH.test(state.approvalSha256)&&
        path.normalize(__dirname).toLowerCase()===path.join(INSTALL,FOLDER).toLowerCase(),
        'DECAM_RECEIPT_WORKER_CONTEXT');
    const requestRaw=decode(state.request,MAX),review=decode(state.approval,8192);
    need(hash(requestRaw)===state.requestSha256&&hash(review)===state.approvalSha256,'DECAM_RECEIPT_WORKER_PIN');
    const request=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(requestRaw));
    need(exact(request,['schema','role','operation','trustRaw','compositionRaw','releaseRaw','inputs'])&&
        request.schema==='BKL046_DECAM_RECEIPT_REQUEST_R5_V1'&&
        ['arb','rq','operator','deployment'].includes(request.role),'DECAM_RECEIPT_WORKER_REQUEST');
    const trustRaw=decode(request.trustRaw,8192);
    need(hash(trustRaw)===TRUST,'DECAM_RECEIPT_WORKER_TRUST');
    const {installedPins}=load('BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210/avvia.cjs',
        'd98fb9f26a9a5292dc9b097f891a76e248879db40e1b514cbe63a40905b7b8e4');
    const prepared=prepareCandidate({trustRaw,pins:installedPins(),compositionRaw:decode(request.compositionRaw,65536),
        releaseRaw:decode(request.releaseRaw,65536)});
    const roleRoot=path.join(INSTALL,'roles',request.role);
    const approved=path.join(roleRoot,'approved');
    const record=path.join(approved,state.requestSha256);
    const readApproval=()=>stable(record+'.json');
    let authority;
    if(request.role==='arb'||request.role==='rq'){
        need(typeof state.reviewPolicySha256==='string'&&HASH.test(state.reviewPolicySha256),
             'DECAM_REVIEW_GATE_POLICY_UNATTESTED');
        const {bind}=load('BKL046-MARS-DECam-Guardia-Verdetti-R5-20261210/guardia.cjs',
            'db0eb195feb7e0f60cdabd566e21309710567feb543b3a1d57599c68f8a9e13d');
        authority=bind({roleRoot,requestRaw,requestSha256:state.requestSha256,review,prepared,
            policyRaw:stable(path.join(INSTALL,'review-policy.json')),policySha256:state.reviewPolicySha256,
            readApproval,readVerdict:()=>stable(record+'.verdict.json'),readReport:()=>stable(record+'.report.txt')});
    }else{
        authority=bindRegister({root:path.join(roleRoot,'consumed'),role:request.role,operation:request.operation,
            requestSha256:state.requestSha256,review,readReview:readApproval});
    }
    const {bindInstalled}=load('BKL046-MARS-DECam-Custodia-Firme-R5-20261210/firma.cjs',
        'd1f06ab0c5b1d1f779303a41e3c0eb55c29f346d113c0b61563a02a72cb8f203');
    const sign=bindInstalled({role:request.role,servicePid:state.servicePid,requestSha256:state.requestSha256,
        trustRaw,authorizedAndConsumed:authority.authorizedAndConsumed});
    return {schema:'BKL046_DECAM_RECEIPT_RESPONSE_R5_V1',role:request.role,operation:request.operation,
        requestSha256:state.requestSha256,approvalSha256:state.approvalSha256,result:handle(request,prepared,{...authority,sign})};
}

if(require.main===module){
    try{console.log(JSON.stringify(main(fs.readFileSync(0))));}
    catch(error){
        console.error(/^(?:DECAM_|MARS_AUTH_)[A-Z0-9_]+$/.test(error.message)?error.message:'DECAM_RECEIPT_WORKER_FAILED');
        process.exitCode=13;
    }
}
module.exports={handle};
