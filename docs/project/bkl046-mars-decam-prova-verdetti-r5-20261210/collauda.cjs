'use strict';
const assert = require('node:assert/strict');
const {createHash, generateKeyPairSync, sign} = require('node:crypto');
const {verifier} = require('./verdetto.cjs');
const digest = value => createHash('sha256').update(value).digest('hex');
const bytes = value => Buffer.from(JSON.stringify(value));
const keyPair = () => generateKeyPairSync('ed25519');
const arb = keyPair(), rq = keyPair();
const subject = {science: '1'.repeat(64), composition: '2'.repeat(64), release: '3'.repeat(64)};
const fascicolo = '4'.repeat(64);
const now = 1780000000000;
const reportRaw = Buffer.from('Independent review fixture');
const roster = {
    arb: {identity: '/root/arb_fixture', spki: arb.publicKey.export({type: 'spki', format: 'der'}).toString('base64')},
    rq: {identity: '/root/rq_fixture', spki: rq.publicKey.export({type: 'spki', format: 'der'}).toString('base64')},
};
const makePolicy = reviewers => bytes({schema: 'BKL046_DECAM_REVIEW_KEY_POLICY_V1', fascicoloSha256: fascicolo, reviewers});
const policy = makePolicy(roster);
const review = verifier(policy, digest(policy));
const check = {role: 'arb', requestSha256: '5'.repeat(64), expectedSubjects: subject,
    priorArbSha256: null, reportRaw, now};
const item = {
    schema: 'BKL046_DECAM_INDEPENDENT_REVIEW_V1', role: 'arb', reviewer: roster.arb.identity,
    decision: 'APPROVED', fascicoloSha256: fascicolo, requestSha256: check.requestSha256, subjects: subject,
    priorArbSha256: null, reportSha256: digest(reportRaw), notBeforeMs: now - 1, expiresAtMs: now + 60,
};
function envelope(raw, privateKey) {
    return bytes({body: raw.toString('base64'), signature: sign(null, raw, privateKey).toString('base64')});
}
const signed = envelope(bytes(item), arb.privateKey);
const receivedArb = review(signed, check);
assert.equal(receivedArb.verdictSha256, digest(signed));
const rqCheck = {...check, role: 'rq', requestSha256: '6'.repeat(64), priorArbSha256: receivedArb.verdictSha256};
const signedRq = envelope(bytes({...item, role: 'rq', reviewer: roster.rq.identity,
    requestSha256: rqCheck.requestSha256, priorArbSha256: rqCheck.priorArbSha256}), rq.privateKey);
assert.equal(review(signedRq, rqCheck).identity, roster.rq.identity);

assert.throws(() => review(signed, {...check, requestSha256: '8'.repeat(64)}), /DECAM_REVIEW_SCOPE/);
assert.throws(() => review(signedRq, {...rqCheck, priorArbSha256: '9'.repeat(64)}), /DECAM_REVIEW_SCOPE/);
assert.throws(() => review(signed, {...check, reportRaw: Buffer.from('replacement')}), /DECAM_REVIEW_REPORT/);
assert.throws(() => review(signed, {...check, now: item.expiresAtMs}), /DECAM_REVIEW_TIME/);
assert.throws(() => review(envelope(bytes(item), rq.privateKey), check), /DECAM_REVIEW_SIGNATURE/);
assert.throws(() => review(envelope(bytes({...item, decision: 'REJECTED'}), arb.privateKey), check), /DECAM_REVIEW_SCOPE/);
const duplicate = Buffer.from('{"schema":"override",' + JSON.stringify(item).slice(1));
assert.throws(() => review(envelope(duplicate, arb.privateKey), check), /DECAM_REVIEW_FORMAT/);
const sameKey = makePolicy({...roster, rq: {...roster.rq, spki: roster.arb.spki}});
assert.throws(() => verifier(sameKey, digest(sameKey)), /DECAM_REVIEW_INDEPENDENCE/);
const sameIdentity = makePolicy({...roster, rq: {...roster.rq, identity: roster.arb.identity}});
assert.throws(() => verifier(sameIdentity, digest(sameIdentity)), /DECAM_REVIEW_INDEPENDENCE/);
assert.throws(() => verifier(policy, '0'.repeat(64)), /DECAM_REVIEW_POLICY/);
console.log(JSON.stringify({fixtureOnly: true, separateApprovals: 2, refusals: 10,
    commissionedKeysOpened: false, serviceStarted: false, admissionRequested: false}, null, 2));
