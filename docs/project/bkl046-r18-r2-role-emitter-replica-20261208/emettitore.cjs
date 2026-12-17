'use strict';

const crypto=require('node:crypto');
const {openRequests,encode,sha,SCOPE,SUBJECT,MANIFEST,TECHNICAL}=require('./richieste.cjs');
const AUTHOR='maininimassimo-bit';
const LINK='https://github.com/'+AUTHOR+'/digital-stargate-manual/pull/659#issuecomment-';
const actions=new Set(['ARB','RQ']);

function need(value,reason){
    if(!value) throw Error(reason);
}

function expectedComment(policyRaw){
    const policy=JSON.parse(policyRaw.toString('utf8'));
    return ['ATTESTO LA POLICY DEL COORDINATORE COMUNE R18 R2','host=DSG-SHARED',
        'scope='+SCOPE,'milestones=BKL-046,BKL-049,BKL-051','subjectSha256='+SUBJECT,
        'manifestSha256='+MANIFEST,'trustSha256='+sha(policyRaw),
        'arbSpkiSha256='+sha(Buffer.from(policy.arbPublic,'base64')),
        'rqSpkiSha256='+sha(Buffer.from(policy.rqPublic,'base64'))].join('\n');
}

function resolveDecision(snapshot,policyRaw){
    need(snapshot && Number.isSafeInteger(snapshot.id) && snapshot.id>0 &&
         snapshot.author===AUTHOR && snapshot.association==='OWNER' &&
         snapshot.url===LINK+snapshot.id,'R18_OWNER_ATTESTATION_SOURCE');
    need(typeof snapshot.body==='string' && snapshot.body.length<=4096 &&
         snapshot.body.replace(/\r\n/g,'\n').trim()===expectedComment(policyRaw),'R18_OWNER_ATTESTATION_SCOPE');
    return sha(encode({id:snapshot.id,url:snapshot.url,body:expectedComment(policyRaw)}));
}

function openRoleEmitter({role,policyRaw,attestedPolicySha256,readOwnerDecision,readRoleToken,
                          expectedRoleToken,readTechnical,signInsideVault}){
    need(actions.has(role) && Buffer.isBuffer(policyRaw) &&
         typeof readOwnerDecision==='function' && typeof readTechnical==='function' &&
         typeof readRoleToken==='function' && typeof signInsideVault==='function',
         'R18_EMITTER_CONFIG');
    const policy=Buffer.from(policyRaw);
    const requests=openRequests(policy,attestedPolicySha256);
    const expectedToken=encode(expectedRoleToken);
    const keyField=role==='ARB'?'arbPublic':'rqPublic';
    const publicKey=crypto.createPublicKey({key:Buffer.from(JSON.parse(policy)[keyField],'base64'),
        format:'der',type:'spki'});
    const attestation=resolveDecision(readOwnerDecision(),policy);
    let used=false;

    function verifyContext(){
        need(encode(readRoleToken()).equals(expectedToken),'R18_ROLE_TOKEN_DRIFT');
        need(resolveDecision(readOwnerDecision(),policy)===attestation,'R18_OWNER_ATTESTATION_DRIFT');
        const technical=readTechnical();
        need(Buffer.isBuffer(technical) && sha(technical)===TECHNICAL[role],'R18_TECHNICAL_PIN');
        const record=JSON.parse(technical);
        need(record.role===role && record.subjectSha256===SUBJECT &&
             record.decision==='APPROVED_TECHNICAL' && record.signedReceipt===false &&
             record.productionAuthorized===false,'R18_TECHNICAL_SCOPE');
    }

    return Object.freeze({issue({bodyRaw,signedArbRaw}){
        need(!used,'R18_ROLE_REQUEST_CONSUMED');
        used=true;
        verifyContext();
        const expected=role==='ARB'?requests.arbRequest():requests.rqRequest(signedArbRaw);
        need((role==='RQ'||signedArbRaw===undefined) && Buffer.isBuffer(bodyRaw) &&
             expected.equals(bodyRaw),'R18_ROLE_REQUEST_SCOPE');
        const signature=signInsideVault(Buffer.from(expected));
        need(Buffer.isBuffer(signature) && signature.length===64 &&
             crypto.verify(null,expected,publicKey,signature),'R18_ROLE_SIGNATURE');
        verifyContext();
        return encode({body:JSON.parse(expected),signature:signature.toString('base64')});
    }});
}

module.exports={openRoleEmitter,expectedComment};