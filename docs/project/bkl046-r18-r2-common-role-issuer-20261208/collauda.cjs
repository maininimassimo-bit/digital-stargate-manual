'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {prepareIssuer} = require('./emittente.cjs');

const baseline = 'O:\\BKL046-R18-R2-Preflight-Firme-Operative-20261208';
const old = 'O:\\BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208';
const dossier = 'O:\\BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208';
const reviews = 'O:\\BKL046-API-probe-R4-Revisioni-Comune-R18-R2-20261208';
const read = (root, leaf) => fs.readFileSync(path.join(root,leaf));
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const encode = item => Buffer.from(JSON.stringify(item,Object.keys(item).sort()));
const draft = read(baseline,'arb-body-to-sign.json');
assert.equal(sha(draft),'8f0519b390a77a0d3e5c8a4c71644836aea0700d2a3f119050b62be6bce875c9');
const {scope,subjectSha256,manifestSha256} = JSON.parse(draft);
const pairs = {ARB:crypto.generateKeyPairSync('ed25519'), RQ:crypto.generateKeyPairSync('ed25519')};
const publicKey = pair => pair.publicKey.export({format:'der',type:'spki'}).toString('base64');
const policyRaw = encode({protocol:'DSG_R4_COMMON_REVIEW_TRUST_V1',scope,
                          arbPublic:publicKey(pairs.ARB),rqPublic:publicKey(pairs.RQ)});
const trustedPolicySha256 = sha(policyRaw);
const at = Date.parse('2026-12-08T20:00:00.000Z');
const root = fs.mkdtempSync(path.join(__dirname,'replica-'));
const cases = [];
try {
    for (const role of ['arb','rq']) fs.mkdirSync(path.join(root,role));
    const batch = sha(encode({scope,subjectSha256,manifestSha256,trustSha256:trustedPolicySha256}));
    const arbPath = path.join(root,'arb',batch+'.json');
    const rqPath = path.join(root,'rq',batch+'.json');
    let calls = 0;
    const body = role => ({protocol:'DSG_R4_COMMON_ISSUE_AUTHORITY_V1',scope,role,decision:'APPROVED',
        subjectSha256,manifestSha256,trustSha256:trustedPolicySha256,
        technicalReviewSha256:sha(read(reviews,role+'-tecnica-r2.json')),
        validFromUtc:'2026-12-08T19:00:00.000Z',validUntilUtc:'2026-12-08T21:00:00.000Z'});
    function issuer(role, decision, options = {}) {
        return prepareIssuer({role, policyRaw, trustedPolicySha256, trustedDecisionSha256:sha(decision),
            protectedOutputRoot:root, clock:() => at, signWithRoleKey(content) {
                calls++;
                if (role === 'ARB') assert(content.equals(draft));
                return crypto.sign(null,content,pairs[role].privateKey);
            }, ...options});
    }
    function rejects(label, run, error, expectedCalls = 0) {
        const previous = calls;
        assert.throws(run,error);
        assert.equal(calls-previous,expectedCalls,label);
        cases.push(label);
    }
    const arb = encode(body('ARB'));
    rejects('absentPolicyAnchor',() => issuer('ARB',arb,{trustedPolicySha256:null}),/ISSUER_TRUST_ANCHOR/);
    rejects('wrongPolicyPin',() => issuer('ARB',arb,{trustedPolicySha256:'0'.repeat(64)}),/ISSUER_POLICY_PIN/);
    rejects('alteredDecision',() => issuer('ARB',arb)(Buffer.concat([arb,Buffer.from('\n')])),/ISSUER_DECISION_PIN/);
    const foreign = encode({...body('ARB'),scope:'DSG_MARS_V12'});
    rejects('otherScope',() => issuer('ARB',foreign)(foreign),/ISSUER_DECISION_SCOPE/);
    const otherSubject = encode({...body('ARB'),subjectSha256:'0'.repeat(64)});
    rejects('otherSubject',() => issuer('ARB',otherSubject)(otherSubject),/ISSUER_DECISION_SCOPE/);
    rejects('wrongRole',() => issuer('RQ',arb)(arb),/F06_AUTHORITY_FIELDS/);
    rejects('expiredDecision',() => issuer('ARB',arb,{clock:() => at+3600000})(arb),/ISSUER_DECISION_WINDOW/);
    const earlyRq = encode({...body('RQ'),signedArbSha256:'1'.repeat(64)});
    rejects('rqBeforeArb',() => issuer('RQ',earlyRq)(earlyRq),error => error.code==='ENOENT');
    let ticks = 0;
    rejects('expiryDuringSignature',() => issuer('ARB',arb,{clock:() => ticks++ ? at+3600000 : at})(arb),
            /ISSUER_DECISION_WINDOW/,1);
    assert(!fs.existsSync(arbPath));
    rejects('wrongRoleKey',() => issuer('ARB',arb,{
        signWithRoleKey:content => {calls++;return crypto.sign(null,content,pairs.RQ.privateKey);}
    })(arb),/ISSUER_SIGNER_PUBLIC_KEY/,1);
    assert(!fs.existsSync(arbPath));

    const forgedBody = { ...JSON.parse(draft), subjectSha256:'0'.repeat(64) };
    const forgedSignature = crypto.sign(null,encode(forgedBody),pairs.ARB.privateKey).toString('base64');
    const mismatchedArb = Buffer.concat([Buffer.from('{"body":'),encode(forgedBody),
        Buffer.from(',"signature":"'+forgedSignature+'"}')]);
    fs.writeFileSync(arbPath,mismatchedArb,{flag:'wx'});
    const wrongAncestor = encode({...body('RQ'),signedArbSha256:sha(mismatchedArb)});
    rejects('signedArbForAnotherSubject',() => issuer('RQ',wrongAncestor)(wrongAncestor),/ISSUER_ARB_RECEIPT_SCOPE/);
    rejects('existingReceiptDifferentBody',() => issuer('ARB',arb)(arb),/ISSUER_EXISTING_RECEIPT_CONFLICT/);
    assert(fs.readFileSync(arbPath).equals(mismatchedArb));
    fs.unlinkSync(arbPath);

    const arbResult = issuer('ARB',arb)(arb);
    assert.equal(arbResult.status,'PUBLISHED');
    assert.equal(arbResult.batchSha256,batch);
    assert.equal(sha(fs.readFileSync(arbPath)),arbResult.receiptSha256);
    const beforeRetry = calls;
    assert.equal(issuer('ARB',arb)(arb).status,'EXISTING');
    assert.equal(calls,beforeRetry);
    rejects('rqOtherArbPin',() => issuer('RQ',earlyRq)(earlyRq),/ISSUER_ARB_RECEIPT_PIN/);
    const rq = encode({...body('RQ'),signedArbSha256:arbResult.receiptSha256});
    const rqResult = issuer('RQ',rq)(rq);
    assert.equal(rqResult.status,'PUBLISHED');
    assert.equal(rqResult.batchSha256,batch);
    assert.equal(sha(fs.readFileSync(rqPath)),rqResult.receiptSha256);
    const signedCount = calls;
    assert.equal(issuer('RQ',rq)(rq).status,'EXISTING');
    assert.equal(calls,signedCount);

    const source = read(old,'common_review.cjs');
    assert.equal(sha(source),'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6');
    const common = {exports:{}};
    vm.runInNewContext(source.toString('utf8'),{module:common,Buffer,require(id) {
        assert.equal(id,'node:crypto');
        return crypto;
    }});
    const assemble = common.exports.createCommonReviewAssembler(policyRaw,trustedPolicySha256);
    const assembly = assemble({
        subjectRaw:read(dossier,'soggetto.json'),
        manifestRaw:read(dossier,'MANIFEST-R4.proposto.json'),
        currentDraftRaw:read(dossier,'CURRENT.proposto.json'),
        technicalArbRaw:read(reviews,'ARB-tecnica-r2.json'),
        technicalRqRaw:read(reviews,'RQ-tecnica-r2.json'),
        signedArbRaw:fs.readFileSync(arbPath),signedRqRaw:fs.readFileSync(rqPath),
        binaries:Object.fromEntries(['coordinator.py','original-parent-adapter.cjs','handoff.cjs']
            .map(name => [name,read(dossier,name)]))
    });
    assert.equal(Object.keys(assembly.files).length,7);
    assert.deepEqual(fs.readdirSync(path.join(root,'arb')),[batch+'.json']);
    assert.deepEqual(fs.readdirSync(path.join(root,'rq')),[batch+'.json']);
    process.stdout.write(JSON.stringify({
        schema:'BKL046_R18_R2_SCOPED_ROLE_ISSUER_FIXTURE_V1', subjectSha256,
        exactArbDraftSignedByFixture:true, rqVerifiedExactArb:true, idempotentWithoutSigning:true,
        acceptedByPinnedAssembler:true, assembledFilesInMemory:7, rejectionCases:cases,
        ephemeralKeysOnly:true, productionTrustEstablished:false, scmTouched:false,
        canonicalRegistryAccessed:false, admissionRequested:false, pixInsightStarted:false
    },null,2)+'\n');
} finally {
    for (const role of ['arb','rq']) {
        const dir=path.join(root,role);
        if (!fs.existsSync(dir)) continue;
        for (const name of fs.readdirSync(dir)) {
            assert(/^[0-9a-f]{64}\.json$/.test(name),'UNEXPECTED_FIXTURE_LEAF');
            fs.unlinkSync(path.join(dir,name));
        }
        fs.rmdirSync(dir);
    }
    fs.rmdirSync(root);
}