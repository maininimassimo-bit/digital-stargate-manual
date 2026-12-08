'use strict';

const crypto=require('node:crypto');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

// Preserve canonical decoding, field checking and Ed25519 verification from the reviewed F06 module.
function canonical(value) {
    if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
    if(value!==null&&typeof value==='object')return '{'+Object.keys(value).sort()
        .map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
    return JSON.stringify(value);
}

function decode(raw) {
    if(!Buffer.isBuffer(raw)||raw.length===0||raw.length>65536)throw Error('F06_AUTHORITY_BYTES');
    const text=raw.toString('utf8');
    const record=JSON.parse(text);
    // Canonical input also rejects duplicate keys, invisible suffixes and
    // invalid UTF-8 before any field or signature is accepted.
    if(!Buffer.from(canonical(record),'utf8').equals(raw))throw Error('F06_AUTHORITY_CANONICAL');
    return record;
}

function fields(record,names) {
    if(!record||typeof record!=='object'||Array.isArray(record)||
       Object.keys(record).sort().join(',')!==[...names].sort().join(','))
        throw Error('F06_AUTHORITY_FIELDS');
}

function key(encoded) {
    const value=crypto.createPublicKey({key:Buffer.from(encoded,'base64'),type:'spki',format:'der'});
    if(value.asymmetricKeyType!=='ed25519'||
       value.export({type:'spki',format:'der'}).toString('base64')!==encoded)
        throw Error('F06_AUTHORITY_PUBLIC_KEY');
    return value;
}

function signed(raw,identity) {
    const packet=decode(raw);
    fields(packet,['body','signature']);
    const sig=Buffer.from(packet.signature,'base64');
    if(sig.length!==64||sig.toString('base64')!==packet.signature||
       !crypto.verify(null,Buffer.from(canonical(packet.body)),identity,sig))
        throw Error('F06_AUTHORITY_SIGNATURE');
    return packet.body;
}


const SUBJECT_PIN='accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const ARB_TECHNICAL_PIN='f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2';
const RQ_TECHNICAL_PIN='6395a7ccae4f30d2380b9f4b9bffb77b4fdaeFd637f95af6495c72e710dfa0cf'.toLowerCase();
const SCOPE='DSG_PI_COMMON_COORDINATOR_R18_R2';
const ROOT='K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1';
const SHA256=/^[a-f0-9]{64}$/;
const PARTICIPANTS=['BKL-046','BKL-049','BKL-051'];
const NAMES=['coordinator.py','original-parent-adapter.cjs','handoff.cjs'];
const INDEX_NAMES=['coordinator.py','original-parent-adapter.cjs'];

function need(ok,why) {
    if(!ok)throw Error('R4_COMMON_REVIEW_'+why);
}
function exact(raw,digest,why) {
    need(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=1048576&&sha(raw)===digest,why);
    return Buffer.from(raw);
}
function json(raw) {
    return JSON.parse(raw.toString('utf8'));
}
function emit(value) {
    return Buffer.from(JSON.stringify(value,null,2)+'\n');
}
function technical(raw,pin,role) {
    const record=json(exact(raw,pin,'TECHNICAL_PIN_'+role));
    need(record.schema==='BKL046_R18_COMMON_TECHNICAL_REVIEW_V1'&&record.role===role&&
         record.decision==='APPROVED_TECHNICAL'&&record.subjectSha256===SUBJECT_PIN&&
         record.scope==='COMMON_COORDINATOR_CANDIDATE'&&record.signedReceipt===false&&
         record.productionAuthorized===false,'TECHNICAL_SCOPE_'+role);
    if(role==='RQ')need(record.arbSha256===ARB_TECHNICAL_PIN,'TECHNICAL_RQ_ARB_LINK');
}
function receipt(raw,keyObject,role,reviewDigest,manifestDigest) {
    const body=signed(raw,keyObject);
    const expected=['protocol','scope','role','decision','subjectSha256','manifestSha256','technicalReviewSha256'];
    fields(body,role==='RQ'?[...expected,'signedArbSha256']:expected);
    need(body.protocol==='DSG_R4_COMMON_SIGNED_REVIEW_V1'&&body.scope===SCOPE&&body.role===role&&
         body.decision==='APPROVED'&&body.subjectSha256===SUBJECT_PIN&&body.manifestSha256===manifestDigest&&
         body.technicalReviewSha256===reviewDigest,'SIGNED_SCOPE_'+role);
    return body;
}
function reviewDocument(role,raw,technicalPin,arbPin) {
    const rows=['# Revisione operativa R4 R18 R2 — '+role,'',
                'Soggetto SHA-256 '+SUBJECT_PIN+'.',
                'Verbale tecnico SHA-256 '+technicalPin+'.',
                'Ricevuta operativa SHA-256 '+sha(raw)+'.'];
    if(arbPin!==undefined)rows.push('Ricevuta operativa ARB SHA-256 '+arbPin+'.');
    rows.push('','\x60\x60\x60json',raw.toString('utf8'),'\x60\x60\x60','');
    return Buffer.from(rows.join('\n'));
}

function createCommonReviewAssembler(policyRaw,compiledPolicyPin) {
    need(typeof compiledPolicyPin==='string'&&SHA256.test(compiledPolicyPin),'TRUST_ANCHOR_REQUIRED');
    const policy=decode(exact(policyRaw,compiledPolicyPin,'TRUST_POLICY_PIN'));
    fields(policy,['protocol','scope','arbPublic','rqPublic']);
    need(policy.protocol==='DSG_R4_COMMON_REVIEW_TRUST_V1'&&policy.scope===SCOPE&&
         typeof policy.arbPublic==='string'&&typeof policy.rqPublic==='string'&&
         policy.arbPublic!==policy.rqPublic,'INDEPENDENT_KEYS_AND_SCOPE');
    const arb=key(policy.arbPublic),rq=key(policy.rqPublic);

    return function assemble(input) {
        fields(input,['subjectRaw','manifestRaw','currentDraftRaw','binaries','technicalArbRaw','technicalRqRaw',
                      'signedArbRaw','signedRqRaw']);
        const subject=json(exact(input.subjectRaw,SUBJECT_PIN,'SUBJECT_PIN'));
        need(subject.schema==='BKL046_R4_R18_COMMON_REVIEW_SUBJECT_R2'&&
             canonical(subject.participants)===canonical(PARTICIPANTS)&&subject.deploymentAuthorized===false&&
             subject.signedReviewsProduced===false,'SUBJECT_SCOPE');
        fields(input.binaries,NAMES);
        const binaries=Object.fromEntries(NAMES.map(name=>[name,exact(input.binaries[name],
            subject.candidateSha256[name].toLowerCase(),'CANDIDATE_PIN:'+name)]));
        const manifestRaw=exact(input.manifestRaw,subject.proposedManifestSha256,'MANIFEST_PIN');
        const manifest=json(manifestRaw);
        need(Array.isArray(manifest)&&manifest.length===INDEX_NAMES.length,'MANIFEST_SCOPE');
        for(const name of INDEX_NAMES) {
            need(manifest.filter(row=>row.Path===ROOT+'\\'+name&&typeof row.Hash==='string'&&
                 row.Hash.toLowerCase()===sha(binaries[name])).length===1,'MANIFEST_SOURCE:'+name);
        }
        const current=json(exact(input.currentDraftRaw,subject.proposedCurrentSha256,'CURRENT_PIN'));
        need(current.state==='DRAFT_REQUIRES_COMMON_ARB_RQ'&&current.root===ROOT&&
             current.sharedState===ROOT+'\\state'&&current.manifest===ROOT+'\\MANIFEST-R4.json'&&
             current.manifestSha256===sha(manifestRaw)&&current.reviewedGuardianSha256===null&&
             Object.keys(current.reviews).length===0,'CURRENT_DRAFT_SCOPE');
        technical(input.technicalArbRaw,ARB_TECHNICAL_PIN,'ARB');
        technical(input.technicalRqRaw,RQ_TECHNICAL_PIN,'RQ');
        receipt(input.signedArbRaw,arb,'ARB',ARB_TECHNICAL_PIN,current.manifestSha256);
        const signedArbSha256=sha(input.signedArbRaw);
        const signedRq=receipt(input.signedRqRaw,rq,'RQ',RQ_TECHNICAL_PIN,current.manifestSha256);
        need(signedRq.signedArbSha256===signedArbSha256,'SIGNED_RQ_ARB_LINK');
        const docs={
            'ARB-R4.md':reviewDocument('ARB',input.signedArbRaw,ARB_TECHNICAL_PIN),
            'RQ-R4.md':reviewDocument('RQ',input.signedRqRaw,RQ_TECHNICAL_PIN,signedArbSha256)
        };
        current.state='COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS';
        current.reviewedGuardianSha256=sha(binaries['coordinator.py']);
        current.reviews=Object.fromEntries(Object.entries(docs).map(([name,raw])=>[name,
            {path:ROOT+'\\'+name,sha256:sha(raw),result:'APPROVED'}]));
        const currentRaw=emit(current);
        return Object.freeze({files:Object.freeze({...binaries,...docs,'CURRENT.json':currentRaw,'MANIFEST-R4.json':manifestRaw}),
            subjectSha256:SUBJECT_PIN,signedArbSha256,signedRqSha256:sha(input.signedRqRaw),
            commonTrustSha256:compiledPolicyPin,currentSha256:sha(currentRaw)});
    };
}

module.exports={createCommonReviewAssembler};
