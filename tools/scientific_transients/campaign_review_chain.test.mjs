import test from 'node:test';
import assert from 'node:assert/strict';
import {generateKeyPairSync, sign, createHash} from 'node:crypto';
import {inspectReviews} from './campaign_review_chain.mjs';

const sha = x => createHash('sha256').update(x).digest('hex');
const bytes = x => Buffer.from(JSON.stringify(x, (_, v) =>
    v && typeof v === 'object' && !Array.isArray(v)
        ? Object.fromEntries(Object.entries(v).sort(([a],[b]) => a < b ? -1 : 1)) : v));
const keys = Array.from({length:4}, () => generateKeyPairSync('ed25519'));
const pub = keys.map(k => k.publicKey.export({format:'der',type:'spki'}).toString('base64'));
function packet(body, index) {
    return bytes({body, signature:sign(null, bytes(body), keys[index].privateKey).toString('base64')});
}

function fixture() {
    const [arb,rq,owner,supervisor] = pub;
    const trustRaw = bytes({protocol:'DSG_BKL051_S1_TRUST_V1',arb,rq,owner,supervisor});
    const subject = {protocol:'DSG_BKL051_TRIPLET_REVIEW_V1', milestone:'BKL-051',
        currentSha256:sha('current'), reservedOperationsSha256:sha('reserved'), selectionSha256:sha('selection'),
        proposalSha256:sha('proposal'), handoffSha256:sha('handoff'), intentSha256:sha('intent'),
        launchAuthorized:false, scientificValidation:'NOT_VALIDATED',
        frames:[0,1,2].map(ordinal => ({ordinal, operationRef:String(ordinal).repeat(32),
            reservationRef:String(ordinal+3).repeat(32), operatorPlanSha256:sha('plan'+ordinal),
            manifestSha256:sha('manifest'+ordinal),requestSelectionSha256:sha('job'+ordinal)}))};
    const subjectSha256 = sha(bytes(subject));
    const subjectRaw = bytes({...subject,subjectSha256});
    const trustSha256 = sha(trustRaw), reviewRef = 'a'.repeat(32);
    const common = {protocol:'DSG_BKL051_S1_REVIEW_V1',scope:'DSG_BKL051_S1_TRIPLET_REVIEW',
        subjectSha256,trustSha256,reviewRef};
    const arbRaw = packet({...common,role:'ARB',decision:'APPROVED'},0);
    const rqRaw = packet({...common,role:'RQ',decision:'APPROVED',arbSha256:sha(arbRaw)},1);
    const ownerRaw = packet({...common,role:'OWNER',decision:'SUBMIT_FOR_R4',
        arbSha256:sha(arbRaw),rqSha256:sha(rqRaw),issuedMs:1000,expiresMs:2000},2);
    return {subjectRaw,subjectSha256,trustRaw,trustSha256,reviewRef,arbRaw,rqRaw,ownerRaw,nowMs:1000};
}

test('inspection does not admit or start', () => {
    const f = fixture();
    const result = inspectReviews(f);
    assert.equal(result.ownerSha256,sha(f.ownerRaw));
    assert.equal(result.launchAuthorized,false);
    assert.equal(result.admissionRequested,false);
    assert.equal(result.scientificValidation,'NOT_VALIDATED');
    assert.deepEqual(inspectReviews(f),result);
});

test('rejects stale, foreign and noncanonical inputs', () => {
    const f = fixture();
    for (const change of [{nowMs:999},{nowMs:2000},{nowMs:NaN},{reviewRef:'b'.repeat(32)},
        {subjectSha256:sha('other')},{trustSha256:sha('other')},
        {arbRaw:Buffer.concat([f.arbRaw,Buffer.from(' ')])},
        {trustRaw:Buffer.from('{"arb":1,"arb":1}')}])
        assert.throws(() => inspectReviews({...f,...change}),/S1_REVIEW/);
});

test('rejects wrong signers, F06 scope, broken links and launch escalation', () => {
    const f = fixture();
    for (const [name,index,change] of [['arbRaw',1,{}],['rqRaw',0,{}],['ownerRaw',3,{}],
        ['arbRaw',0,{scope:'DSG_BKL051_F06_COMPLETE_VM_LAUNCHER'}],
        ['rqRaw',1,{arbSha256:sha('other')}],['ownerRaw',2,{rqSha256:sha('other')}],
        ['ownerRaw',2,{decision:'START'}]]) {
        const raw = packet({...JSON.parse(f[name]).body,...change},index);
        assert.throws(() => inspectReviews({...f,[name]:raw}),/S1_REVIEW_(SIGNATURE|SCOPE)/);
    }
});

test('rejects reused public keys and repeated operation IDs even if repinned', () => {
    const f = fixture();
    const trustRaw = bytes({...JSON.parse(f.trustRaw),supervisor:pub[0]});
    assert.throws(() => inspectReviews({...f,trustRaw,trustSha256:sha(trustRaw)}),/ROLES/);
    const {subjectSha256:old,...subject} = JSON.parse(f.subjectRaw);
    subject.frames[1].operationRef = subject.frames[0].reservationRef;
    const subjectSha256 = sha(bytes(subject));
    const subjectRaw = bytes({...subject,subjectSha256});
    assert.throws(() => inspectReviews({...f,subjectRaw,subjectSha256}),/IDENTITY/);
});
