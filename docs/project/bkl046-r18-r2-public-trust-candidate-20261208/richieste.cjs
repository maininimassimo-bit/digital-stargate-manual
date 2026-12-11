'use strict';

const crypto=require('node:crypto');

const SCOPE='DSG_PI_COMMON_COORDINATOR_R18_R2';
const SUBJECT='accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const MANIFEST='cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2';
const TECHNICAL={
    ARB:'f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2',
    RQ:'6395a7ccae4f30d2380b9f4b9bffb77b4fdaefd637f95af6495c72e710dfa0cf',
};
const HASH=/^[0-9a-f]{64}$/;
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
function canonical(x){
    if(Array.isArray(x)) return '['+x.map(canonical).join(',')+']';
    if(x!==null && typeof x==='object')
        return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}';
    return JSON.stringify(x);
}
const encode=x=>Buffer.from(canonical(x),'utf8');

function need(ok,reason){
    if(!ok) throw Error(reason);
}

function decode(bytes){
    need(Buffer.isBuffer(bytes)&&bytes.length>0&&bytes.length<=16384,'R18_PACKET_SIZE');
    const data=JSON.parse(bytes.toString('utf8'));
    need(encode(data).equals(bytes),'R18_PACKET_CANONICAL');
    return data;
}

function fields(data,names){
    need(data && typeof data==='object' && !Array.isArray(data) &&
         Object.keys(data).sort().join(',')===[...names].sort().join(','),'R18_PACKET_FIELDS');
}

function key(spki){
    need(typeof spki==='string' && spki.length<=256,'R18_PUBLIC_KEY');
    const publicKey=crypto.createPublicKey({key:Buffer.from(spki,'base64'),type:'spki',format:'der'});
    need(publicKey.asymmetricKeyType==='ed25519' &&
         publicKey.export({type:'spki',format:'der'}).toString('base64')===spki,'R18_PUBLIC_KEY');
    return publicKey;
}

function candidatePolicy(arbPublic,rqPublic){
    key(arbPublic);
    key(rqPublic);
    need(arbPublic!==rqPublic,'R18_INDEPENDENT_KEYS');
    return encode({protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope:SCOPE,arbPublic,rqPublic});
}

function review(role){
    return {protocol:'DSG_R4_COMMON_SIGNED_REVIEW_V1',scope:SCOPE,decision:'APPROVED',
        role,subjectSha256:SUBJECT,manifestSha256:MANIFEST,technicalReviewSha256:TECHNICAL[role]};
}

function openRequests(policyRaw,independentlyAttestedSha256){
    need(typeof independentlyAttestedSha256==='string' && HASH.test(independentlyAttestedSha256),
        'R18_ATTESTED_POLICY_REQUIRED');
    need(sha(policyRaw)===independentlyAttestedSha256,'R18_POLICY_PIN');
    const policy=decode(policyRaw);
    fields(policy,['protocol','scope','arbPublic','rqPublic']);
    need(policy.protocol==='DSG_R4_COMMON_REVIEW_TRUST_V1' && policy.scope===SCOPE,'R18_POLICY_SCOPE');
    const arb=key(policy.arbPublic);
    key(policy.rqPublic);
    need(policy.arbPublic!==policy.rqPublic,'R18_INDEPENDENT_KEYS');
    const expected=encode(review('ARB'));
    return Object.freeze({
        arbRequest:()=>Buffer.from(expected),
        rqRequest(signedArbRaw){
            const packet=decode(signedArbRaw);
            fields(packet,['body','signature']);
            const body=encode(packet.body);
            need(body.equals(expected),'R18_ARB_RECEIPT_SCOPE');
            need(typeof packet.signature==='string','R18_ARB_SIGNATURE');
            const sig=Buffer.from(packet.signature,'base64');
            need(sig.length===64 && sig.toString('base64')===packet.signature &&
                 crypto.verify(null,body,arb,sig),'R18_ARB_SIGNATURE');
            return encode({...review('RQ'),signedArbSha256:sha(signedArbRaw)});
        },
    });
}
module.exports={openRequests,candidatePolicy,encode,sha,SCOPE,SUBJECT,MANIFEST,TECHNICAL};