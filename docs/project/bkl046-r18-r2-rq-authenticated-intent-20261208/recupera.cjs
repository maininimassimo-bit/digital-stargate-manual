'use strict';

const crypto=require('node:crypto');
const fs=require('node:fs');
const vm=require('node:vm');

const source='O:\\BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208\\common_review.cjs';
const SCOPE='DSG_PI_COMMON_COORDINATOR_R18_R2';
const SUBJECT='accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const MANIFEST='cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2';
const ARB='f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2';
const RQ='6395a7ccae4f30d2380b9f4b9bffb77b4fdaefd637f95af6495c72e710dfa0cf';
const PIN=/^[0-9a-f]{64}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function check(ok,label) {
    if (!ok) throw Error(label);
}

const origin=fs.readFileSync(source);
check(sha(origin)==='e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6','SOURCE_PIN');
const pinned={exports:{}};
vm.runInNewContext(origin.toString('utf8')+'\nmodule.exports={canonical,decode,fields,key,signed};',{
    module:pinned,Buffer,require(id) {
        check(id==='node:crypto','SOURCE_DEPENDENCY');
        return crypto;
    }
},{filename:source});
const api=pinned.exports;
const wire=value=>Buffer.from(api.canonical(value));

function review(role,predecessor) {
    const body={protocol:'DSG_R4_COMMON_SIGNED_REVIEW_V1',scope:SCOPE,role,decision:'APPROVED',
        subjectSha256:SUBJECT,manifestSha256:MANIFEST,technicalReviewSha256:role==='ARB'?ARB:RQ};
    if (role==='RQ') body.signedArbSha256=predecessor;
    return body;
}

function readTime(text) {
    const epoch=Date.parse(text);
    check(typeof text==='string' && Number.isFinite(epoch) && new Date(epoch).toISOString()===text,
          'TIME_ENCODING');
    return epoch;
}

function inspect({policyRaw,decisionRaw,witnessPublicRaw,arbRaw,intentRaw,receiptRaw,
                  policyPin,decisionPin,witnessPin}) {
    const fixed={hold:true,retryAllowed:false,releaseAllowed:false};
    let phase='TRUST';
    const result=(status,extra={})=>({...fixed,status,...extra});
    try {
        check([policyPin,decisionPin,witnessPin].every(pin=>typeof pin==='string'&&PIN.test(pin)),
              'ANCHOR_REQUIRED');
        check([policyRaw,decisionRaw,witnessPublicRaw].every(Buffer.isBuffer),'REQUIRED_BYTES');
        check(sha(policyRaw)===policyPin && sha(decisionRaw)===decisionPin && sha(witnessPublicRaw)===witnessPin,
              'ANCHOR_MISMATCH');
        const policy=api.decode(policyRaw);
        api.fields(policy,['protocol','scope','arbPublic','rqPublic']);
        check(policy.protocol==='DSG_R4_COMMON_REVIEW_TRUST_V1'&&policy.scope===SCOPE,'POLICY_SCOPE');
        const witness=witnessPublicRaw.toString('base64');
        check(new Set([policy.arbPublic,policy.rqPublic,witness]).size===3,'KEYS_NOT_DISTINCT');
        const keys={ARB:api.key(policy.arbPublic),RQ:api.key(policy.rqPublic),WITNESS:api.key(witness)};

        phase='PREDECESSOR';
        check(Buffer.isBuffer(arbRaw),'ARB_REQUIRED');
        check(wire(api.signed(arbRaw,keys.ARB)).equals(wire(review('ARB'))),'ARB_SCOPE');
        const arbPin=sha(arbRaw);

        phase='DECISION';
        const decision=api.decode(decisionRaw);
        api.fields(decision,['protocol','scope','role','decision','subjectSha256','manifestSha256',
                              'trustSha256','technicalReviewSha256','validFromUtc','validUntilUtc','signedArbSha256']);
        check(decision.protocol==='DSG_R4_COMMON_ISSUE_AUTHORITY_V1' && decision.scope===SCOPE &&
              decision.role==='RQ' && decision.decision==='APPROVED' && decision.subjectSha256===SUBJECT &&
              decision.manifestSha256===MANIFEST && decision.trustSha256===policyPin &&
              decision.technicalReviewSha256===RQ && decision.signedArbSha256===arbPin,'DECISION_SCOPE');
        const start=readTime(decision.validFromUtc),end=readTime(decision.validUntilUtc);
        check(start<end,'DECISION_WINDOW');

        phase='INTENT';
        if (intentRaw===null) return result('INTENT_ABSENT');
        const intent=api.signed(intentRaw,keys.WITNESS);
        api.fields(intent,['protocol','scope','role','phase','subjectSha256','manifestSha256','batchSha256',
                           'bodySha256','decisionSha256','arbReceiptSha256','trustSha256','recordedAtUtc']);
        const batch=sha(wire({scope:SCOPE,subjectSha256:SUBJECT,manifestSha256:MANIFEST,trustSha256:policyPin}));
        const body=wire(review('RQ',arbPin));
        check(intent.protocol==='DSG_R4_COMMON_SIGNED_INTENT_V1' && intent.scope===SCOPE && intent.role==='RQ' &&
              intent.phase==='BEFORE_SIGN' && intent.subjectSha256===SUBJECT && intent.manifestSha256===MANIFEST &&
              intent.batchSha256===batch && intent.bodySha256===sha(body) && intent.decisionSha256===decisionPin &&
              intent.arbReceiptSha256===arbPin && intent.trustSha256===policyPin,'INTENT_SCOPE');
        const recorded=readTime(intent.recordedAtUtc);
        check(recorded>=start && recorded<end,'INTENT_WINDOW');

        phase='RECEIPT';
        if (receiptRaw===null) return result('SIGNING_OUTCOME_UNCERTAIN',{authenticatedIntent:true});
        check(wire(api.signed(receiptRaw,keys.RQ)).equals(body),'RECEIPT_SCOPE');
        return result('RECEIPT_VERIFIED',{authenticatedIntent:true,receiptSha256:sha(receiptRaw)});
    } catch (error) {
        return result('EVIDENCE_REJECTED',{phase});
    }
}

module.exports={inspect};