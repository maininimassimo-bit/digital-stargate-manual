'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const SCOPE = 'DSG_PI_COMMON_COORDINATOR_R18_R2';
const SUBJECT = 'accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478';
const MANIFEST = 'cd021f71c4809c836b8c6f294f2784c67d31575b95a348d299202e91eb23fab2';
const REVIEWS = {
    ARB: 'f9c675d2b78f5b9fa3bb4c892d52d8f119235ea0983faa73b3f9548e7480dcc2',
    RQ: '6395a7ccae4f30d2380b9f4b9bffb77b4fdaefd637f95af6495c72e710dfa0cf'
};
const ASSEMBLER = 'O:\\BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208\\common_review.cjs';
const PUBLISHER = 'U:\\coordinatore-r4-bkl046\\BKL046-MARS-ZTF-V9-Adapter-Firma-R3-20261208\\pubblica-ricevuta.cjs';
const PIN = /^[0-9a-f]{64}$/;
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

function need(condition, reason) {
    if (!condition) throw Error('R18_ISSUER_' + reason);
}

function loadPinned(file, digest, suffix, allowed) {
    const bytes = fs.readFileSync(file);
    need(sha(bytes) === digest, 'DEPENDENCY_PIN');
    const module = {exports: {}};
    vm.runInNewContext(bytes.toString('utf8') + suffix, {
        module, Buffer, process,
        require(id) {
            need(Object.hasOwn(allowed, id), 'DEPENDENCY_MODULE');
            return allowed[id];
        }
    }, {filename: file});
    return module.exports;
}

function prepareIssuer({role, policyRaw, trustedPolicySha256, trustedDecisionSha256, protectedOutputRoot,
                         signWithRoleKey, clock = Date.now}) {
    need(Object.hasOwn(REVIEWS, role) && typeof signWithRoleKey === 'function', 'ROLE');
    need(typeof trustedPolicySha256 === 'string' && PIN.test(trustedPolicySha256) &&
         typeof trustedDecisionSha256 === 'string' && PIN.test(trustedDecisionSha256), 'TRUST_ANCHOR');
    need(Buffer.isBuffer(policyRaw) && sha(policyRaw) === trustedPolicySha256, 'POLICY_PIN');

    const api = loadPinned(ASSEMBLER, 'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6',
        '\nmodule.exports={canonical,decode,fields,key,signed};', {'node:crypto':crypto});
    const transport = loadPinned(PUBLISHER, '1f9deb38cc4bd4b5bf1d1aef33e97b254e085604128515facacd7445a450a72c',
        '', {'node:assert/strict':require('node:assert/strict'),'node:crypto':crypto,'node:fs':fs,'node:path':path});
    const encode = item => Buffer.from(api.canonical(item));
    const policy = api.decode(policyRaw);
    api.fields(policy, ['protocol','scope','arbPublic','rqPublic']);
    need(policy.protocol === 'DSG_R4_COMMON_REVIEW_TRUST_V1' && policy.scope === SCOPE &&
         policy.arbPublic !== policy.rqPublic, 'POLICY_SCOPE');
    const keys = {ARB: api.key(policy.arbPublic), RQ: api.key(policy.rqPublic)};
    const root = path.resolve(protectedOutputRoot);
    transport.ordinary(root,'directory');
    const output = path.join(root,role.toLowerCase());
    transport.ordinary(output,'directory');
    const batch = sha(encode({scope:SCOPE, subjectSha256:SUBJECT, manifestSha256:MANIFEST,
                              trustSha256:trustedPolicySha256}));

    function approvalBody(reviewRole, arbPin) {
        const result = {
            protocol:'DSG_R4_COMMON_SIGNED_REVIEW_V1', scope:SCOPE, role:reviewRole,
            decision:'APPROVED', subjectSha256:SUBJECT, manifestSha256:MANIFEST,
            technicalReviewSha256:REVIEWS[reviewRole]
        };
        if (reviewRole === 'RQ') result.signedArbSha256 = arbPin;
        return encode(result);
    }

    return function issue(decisionRaw) {
        need(Buffer.isBuffer(decisionRaw) && sha(decisionRaw) === trustedDecisionSha256, 'DECISION_PIN');
        const decision = api.decode(decisionRaw);
        const names = ['protocol','scope','role','decision','subjectSha256','manifestSha256',
                       'trustSha256','technicalReviewSha256','validFromUtc','validUntilUtc'];
        api.fields(decision, role === 'RQ' ? [...names,'signedArbSha256'] : names);
        need(decision.protocol === 'DSG_R4_COMMON_ISSUE_AUTHORITY_V1' && decision.scope === SCOPE &&
             decision.role === role && decision.decision === 'APPROVED' && decision.subjectSha256 === SUBJECT &&
             decision.manifestSha256 === MANIFEST && decision.trustSha256 === trustedPolicySha256 &&
             decision.technicalReviewSha256 === REVIEWS[role], 'DECISION_SCOPE');

        function utc(text) {
            const parsed = Date.parse(text);
            need(typeof text === 'string' && Number.isFinite(parsed) &&
                 new Date(parsed).toISOString() === text, 'DECISION_UTC');
            return parsed;
        }
        const start = utc(decision.validFromUtc);
        const end = utc(decision.validUntilUtc);
        function verifyTime() {
            const now = clock();
            need(start < end && now >= start && now < end, 'DECISION_WINDOW');
        }
        verifyTime();
        if (role === 'RQ') {
            const arbDirectory = path.join(root,'arb');
            transport.ordinary(arbDirectory,'directory');
            const prior = transport.readReceipt(path.join(arbDirectory,batch+'.json'));
            need(typeof decision.signedArbSha256 === 'string' && PIN.test(decision.signedArbSha256) &&
                 sha(prior) === decision.signedArbSha256,'ARB_RECEIPT_PIN');
            need(encode(api.signed(prior,keys.ARB)).equals(approvalBody('ARB')), 'ARB_RECEIPT_SCOPE');
        }

        const body = approvalBody(role,decision.signedArbSha256);
        try {
            const previous = transport.readReceipt(path.join(output,batch+'.json'));
            need(encode(api.signed(previous,keys[role])).equals(body), 'EXISTING_RECEIPT_CONFLICT');
            verifyTime();
            return {status:'EXISTING',receiptSha256:sha(previous),role,batchSha256:batch};
        } catch (error) {
            if (error.code !== 'ENOENT') throw error;
        }
        const sig = signWithRoleKey(Buffer.from(body));
        need(Buffer.isBuffer(sig) && sig.length === 64 && crypto.verify(null,body,keys[role],sig),
             'SIGNER_PUBLIC_KEY');
        verifyTime();
        const raw = encode({body:JSON.parse(body),signature:sig.toString('base64')});
        const receipt = transport.publishReceipt({protectedDirectory:output,role:role.toLowerCase(),
                                                   batchSha256:batch,receipt:raw});
        return {...receipt,role,batchSha256:batch};
    };
}

module.exports = {prepareIssuer};