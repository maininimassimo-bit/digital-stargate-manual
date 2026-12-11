'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const ROOT=path.dirname(__dirname);
const INNER='BKL046-MARS-DECam-Composizione-R5-Annullabile-20261210';
const RELEASE='BKL046-MARS-DECam-Fascicolo-Operativo-R5-Custodia-20261210';
const TRUST='fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906';
const OPERATION='BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001';
const HOST='DSG-SHARED';
const ROLES=['arb','rq','deployment','operator','observer'];
const LEVELS=['science','composition','release'];
const ACTIONS=['ACQUIRE','START_NATIVE','CLOSE_NATURAL','RELEASE'];
const PIN=/^[a-f0-9]{64}$/;
const NONCE=/^[a-f0-9]{32}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function need(ok,label){if(!ok)throw Error(label);}
function pinned(relative,pin){
    const file=path.join(ROOT,relative);
    need(fs.realpathSync.native(file).toLowerCase()===file.toLowerCase()&&sha(fs.readFileSync(file))===pin,
         'DECAM_ISSUANCE_DEPENDENCY');
    return require(file);
}
const contract=pinned(INNER+'/verifica.cjs','dfc1d2a9c450126290a5019ce2c9e5709c4c0f0ddb20036debbf69f645332381');
const authority=pinned('BKL046-MARS-DECam-Fiducia-Osservatore-V4-20261210/autorita.cjs',
    '2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0');
const outer=pinned(RELEASE+'/verifica-rilascio.cjs','3177156a5310650f08caa6f4ce2045b82522df715fac90201ca2fbcfc88b0780');
const {encode}=contract;
const decode=raw=>{
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=65536,'DECAM_ISSUANCE_LENGTH');
    const row=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
    need(encode(row).equals(raw),'DECAM_ISSUANCE_CANONICAL');
    return row;
};
function keysFrom(trust){
    need(trust.schema==='DECAM_ORION_ROLE_TRUST_V2'&&Object.keys(trust).length===6&&
        new Set(ROLES.map(role=>trust[role])).size===ROLES.length,'DECAM_ISSUANCE_TRUST');
    return Object.fromEntries(ROLES.map(role=>{
        const der=Buffer.from(trust[role],'base64');
        const key=crypto.createPublicKey({type:'spki',format:'der',key:der});
        need(der.toString('base64')===trust[role]&&key.asymmetricKeyType==='ed25519','DECAM_ISSUANCE_TRUST_KEY');
        return [role,key];
    }));
}

function prepare({trustRaw,pins,compositionRaw,releaseRaw,trustedPin=TRUST}){
    need(sha(trustRaw)===trustedPin,'DECAM_ISSUANCE_TRUST');
    const trust=decode(trustRaw);
    const keys=keysFrom(trust);
    const composition=contract.measurement({root:ROOT,manifestRaw:compositionRaw,requiredIds:contract.REQUIRED});
    const release=contract.measurement({root:ROOT,manifestRaw:releaseRaw,requiredIds:Object.keys(outer.COMPONENTS)});
    need(release.files.innerComposition.sha256===composition.manifestSha256&&
        Object.entries(outer.COMPONENTS).every(([id,relative])=>release.files[id]?.path===relative),
        'DECAM_ISSUANCE_RELEASE_SCOPE');
    const program=Object.freeze({
        launcherSha256:composition.files.nativeParentManifest.sha256,pixInsightSha256:pins.installedPixInsightSha256,
        r4ManifestSha256:pins.installedR4ManifestSha256,currentSha256:pins.installedCurrentSha256,
        evidenceSha256:pins.installedEvidenceSha256,librarySha256:pins.installedLibrarySha256,
        profileFragmentSha256:pins.installedProfileFragmentSha256,profileContractSha256:pins.installedProfileContractSha256,
        timeBudgetSha256:composition.files.operatorNativeBudget.sha256,observerManifestSha256:pins.installedObserverManifestSha256,
        observerKeySha256:sha(keys.observer.export({type:'spki',format:'der'})),
        descriptorSha256:'44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a',slot:221,
    });
    need(pins.installedLauncherSha256===program.launcherSha256&&pins.installedTimeBudgetSha256===program.timeBudgetSha256&&
        Object.entries(program).every(([key,value])=>key==='slot'||PIN.test(value)), 'DECAM_ISSUANCE_PROGRAM');
    const science=encode({schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V4',operation:OPERATION,host:HOST,
        launcherComplete:true,...program});
    const reviewed={program,subjectSha256:sha(science)};
    const subjects=Object.freeze({science,composition:contract.scopeSubject(reviewed,composition,trustedPin),
        release:contract.scopeSubject(reviewed,release,trustedPin)});
    function recheck(){
        need(composition.recheck()===composition.manifestSha256&&release.recheck()===release.manifestSha256,
             'DECAM_ISSUANCE_MEASUREMENT_DRIFT');
    }
    return {trustedPin,trustRaw,trust,keys,program,subjects,composition,release,pins,recheck};
}

function signedReceipt(raw,body,key){
    const row=decode(raw);
    const signature=Buffer.from(row.signature??'','base64');
    need(Object.keys(row).length===2&&encode(row.body).equals(encode(body))&&signature.length===64&&
        signature.toString('base64')===row.signature&&crypto.verify(null,encode(body),key,signature),
        'DECAM_ISSUANCE_RECEIPT');
    return raw;
}

function reviewBody(prepared,kind,role,arb){
    const head={schema:kind==='science'?'DECAM_ORION_REVIEW_V1':'BKL046_DECAM_SCM_COMPLETE_REVIEW_V1',
        operation:OPERATION,decision:'APPROVED',role:role.toUpperCase(),subjectSha256:sha(prepared.subjects[kind])};
    if(kind!=='science')head.host=HOST;
    if(role==='rq')head.arbSha256=sha(arb);
    return head;
}

function reviews(prepared,arb,rq){
    need(arb&&rq,'DECAM_ISSUANCE_REVIEWS_MISSING');
    for(const kind of LEVELS){
        signedReceipt(arb[kind],reviewBody(prepared,kind,'arb'),prepared.keys.arb);
        signedReceipt(rq[kind],reviewBody(prepared,kind,'rq',arb[kind]),prepared.keys.rq);
    }
}

function emit(prepared,body,role,{guard,sign,consume},identifier){
    need([guard,sign,consume].every(fn=>typeof fn==='function'),'DECAM_ISSUANCE_AUTHORITY');
    prepared.recheck();
    const payload=encode(body);
    const subjects=Object.freeze(Object.fromEntries(LEVELS.map(kind=>[kind,sha(prepared.subjects[kind])])));
    const envelope=Object.freeze({role,identifier,bodySha256:sha(payload),subjects});
    need(guard(envelope)===true,'DECAM_ISSUANCE_NOT_AUTHORIZED');
    need(consume(envelope)===true,'DECAM_ISSUANCE_REPLAY');
    prepared.recheck();
    need(guard(envelope)===true,'DECAM_ISSUANCE_AUTHORITY_DRIFT');
    const sig=sign(payload,envelope);
    need(Buffer.isBuffer(sig)&&sig.length===64,'DECAM_ISSUANCE_SIGNATURE');
    prepared.recheck();
    need(guard(envelope)===true,'DECAM_ISSUANCE_AUTHORITY_DRIFT');
    return signedReceipt(encode({body,signature:sig.toString('base64')}),body,prepared.keys[role]);
}

function issueReviews(prepared,{role,arb,authority:signer}){
    need(role==='arb'||role==='rq','DECAM_ISSUANCE_REVIEW_ROLE');
    if(role==='rq'){
        need(arb,'DECAM_ISSUANCE_ARB_REQUIRED');
        for(const kind of LEVELS)signedReceipt(arb[kind],reviewBody(prepared,kind,'arb'),prepared.keys.arb);
    }
    return Object.fromEntries(LEVELS.map(kind=>{
        const body=reviewBody(prepared,kind,role,arb?.[kind]);
        return [kind,emit(prepared,body,role,signer,kind+'-review')];
    }));
}

function timeWindow(window,clock){
    const now=clock();
    need([window.notBeforeMs,window.expiresAtMs,now].every(Number.isSafeInteger)&&
        window.notBeforeMs<=now&&now<window.expiresAtMs&&window.expiresAtMs-window.notBeforeMs<=86400000&&
        NONCE.test(window.sessionNonce),'DECAM_ISSUANCE_WINDOW');
    return {notBeforeMs:window.notBeforeMs,expiresAtMs:window.expiresAtMs,sessionNonce:window.sessionNonce};
}
function enrollmentBody(prepared,arb,rq,window){
    return {schema:'DECAM_ORION_NATIVE_ENROLLMENT_V2',operation:OPERATION,host:HOST,
        subjectSha256:sha(prepared.subjects.science),arbSha256:sha(arb.science),rqSha256:sha(rq.science),
        ...prepared.program,...window,operatorPublic:prepared.trust.operator};
}

function issueEnrollment(prepared,{arb,rq,window,authority:signer,clock=Date.now}){
    reviews(prepared,arb,rq);
    const valid=timeWindow(window,clock);
    return emit(prepared,enrollmentBody(prepared,arb,rq,valid),'deployment',signer,'scientific-enrollment');
}

function issueOperatorGrant(prepared,{arb,rq,enrollmentRaw,window,authority:signer,clock=Date.now}){
    reviews(prepared,arb,rq);
    const valid=timeWindow(window,clock);
    signedReceipt(enrollmentRaw,enrollmentBody(prepared,arb,rq,valid),prepared.keys.deployment);
    return emit(prepared,{schema:'DECAM_ORION_OPERATOR_GRANT_V1',enrollmentSha256:sha(enrollmentRaw),
        operation:OPERATION,...valid,actions:ACTIONS,maxStarts:1},'operator',signer,'operator-grant');
}

function issueBindings(prepared,{arb,rq,enrollmentRaw,ownerRaw,authority:signer,clock=Date.now}){
    reviews(prepared,arb,rq);
    const chain={...prepared.pins,trustRaw:prepared.trustRaw,trustSha256:prepared.trustedPin,
        subjectRaw:prepared.subjects.science,subjectSha256:sha(prepared.subjects.science),
        arbRaw:arb.science,rqRaw:rq.science,enrollmentRaw,ownerRaw};
    const verified=authority.verifyChain(chain);
    const window=timeWindow({sessionNonce:verified.enrollment.sessionNonce,
        notBeforeMs:Math.max(verified.enrollment.notBeforeMs,verified.owner.notBeforeMs),
        expiresAtMs:Math.min(verified.enrollment.expiresAtMs,verified.owner.expiresAtMs)},clock);
    const proofs=Object.fromEntries(['composition','release'].map(kind=>{
        const body={schema:'BKL046_DECAM_SCM_COMPLETE_ENROLLMENT_V1',operation:OPERATION,host:HOST,
            subjectSha256:sha(prepared.subjects[kind]),arbSha256:sha(arb[kind]),rqSha256:sha(rq[kind]),
            enrollmentSha256:verified.enrollmentSha256,operatorGrantSha256:verified.operatorGrantSha256,...window};
        return [kind,{manifestRaw:kind==='composition'?prepared.compositionRaw:prepared.releaseRaw,
            subjectRaw:prepared.subjects[kind],arbRaw:arb[kind],rqRaw:rq[kind],
            enrollmentBindingRaw:emit(prepared,body,'deployment',signer,kind+'-enrollment')}];
    }));
    return {chain, ...proofs};
}

function prepareReplica(input){
    return {...prepare(input),compositionRaw:input.compositionRaw,releaseRaw:input.releaseRaw};
}

function prepareCandidate(input){
    return prepareReplica({...input,trustedPin:TRUST});
}

module.exports={prepareCandidate,prepareReplica,issueReviews,issueEnrollment,issueOperatorGrant,issueBindings};
