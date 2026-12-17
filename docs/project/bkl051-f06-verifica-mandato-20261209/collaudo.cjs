'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {stageFixture}=require('../BKL051-F06-Congelamento-Attestato-20261209/congela.cjs');
const {planFixture}=require('../BKL051-F06-Piano-per-Mandato-20261209/prepara.cjs');
const {verifyFixture}=require('./verifica.cjs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const canon=value=>Array.isArray(value)?'['+value.map(canon).join(',')+']':value!==null&&typeof value==='object'?
    '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+canon(value[key])).join(',')+'}':JSON.stringify(value);
const encode=value=>Buffer.from(canon(value));
const roles=['arb','rq','owner','supervisor'];
const keys=Object.fromEntries(roles.map(role=>[role,crypto.generateKeyPairSync('ed25519')]));
const trust=encode({protocol:'DSG_BKL051_F06_TRUST_V2',...Object.fromEntries(roles.map(role=>[role+'Public',
    keys[role].publicKey.export({format:'der',type:'spki'}).toString('base64')]))});
const attestation=Buffer.from('isolated scope compilation fixture');
const operation='05664aa9514d4debb235d72284e00693';
const trustSha256=sha(trust);
const handoff={protocol:'DSG_BKL051_F06_FREEZE_INPUT_V1',receipt:{status:'VERIFIED_INPUT_FOR_NEW_FREEZE',
    verificationOnly:true,reviewOrGrantIssued:false,admissionRequested:false,gateWritten:false,
    operationRef:operation,trustSha256,attestationSha256:sha(attestation),expiresAtMs:Date.now()+60000},
    publicInputs:{attestationBase64:attestation.toString('base64'),trustBase64:trust.toString('base64')}};
const staged=stageFixture(handoff,path.join(__dirname,'collaudo-locale'));
const stage=staged.target, working=path.dirname(stage), subjectSha256=staged.report.f06;
const body={protocol:'DSG_BKL051_F06_REVIEW_V1',scope:'DSG_BKL051_F06_COMPLETE_VM_LAUNCHER',
    operation,subjectSha256,decision:'APPROVED'};
const sign=(content,role)=>encode({body:content,signature:crypto.sign(null,encode(content),keys[role].privateKey).toString('base64')});
const write=(name,raw)=>{const file=path.join(working,name);fs.writeFileSync(file,raw,{flag:'wx'});return file;};
const arb=write('ARB-fixture.json',sign({...body,role:'ARB'},'arb'));
const arbSha256=sha(fs.readFileSync(arb));
const rq=write('RQ-fixture.json',sign({...body,role:'RQ',arbSha256},'rq'));
const wrongRq=write('RQ-wrong-link.json',sign({...body,role:'RQ',arbSha256:'0'.repeat(64)},'rq'));
const wrongArb=write('ARB-wrong-subject.json',sign({...body,role:'ARB',subjectSha256:'0'.repeat(64)},'arb'));
const output=path.join(working,'plan-fixture.json');
const inputs={stage,subjectSha256,trustSha256,arb,rq,output};
assert.throws(()=>planFixture({...inputs,rq:wrongRq}),/F06_PLAN_REVIEW_SCOPE:RQ/);
assert.throws(()=>planFixture({...inputs,arb:wrongArb}),/F06_PLAN_REVIEW_SCOPE:ARB/);
assert.throws(()=>planFixture({...inputs,trustSha256:'0'.repeat(64)}),/F06_PLAN_INPUT_PIN/);
assert(!fs.existsSync(output));
const prepared=planFixture(inputs);
const raw=fs.readFileSync(output);
assert.equal(prepared.planSha256,sha(raw));
assert.equal(prepared.ownerGrantIssued,false);
assert.equal(prepared.admissionRequested,false);
const repeat=planFixture({...inputs,output:path.join(working,'plan-replay.json')});
assert.equal(repeat.planSha256,prepared.planSha256);
assert.throws(()=>planFixture(inputs),{code:'EEXIST'});

const plan=JSON.parse(raw);
const now=Date.now();
const utc=ms=>new Date(ms).toISOString().replace(/\.\d{3}Z$/,'Z');
const scopeDoc={protocol:'DSG_NATIVE_CALIBRATION_PAIR_HUMAN_SCOPE_V1',operationRef:operation,
    planSha256:sha(raw),proposalSha256:plan.proposalSha256,decisionRef:'a'.repeat(32),maxStarts:1,maxRuntimeSeconds:240,
    permission:'SINGLE_CALIBRATION_SERIES_PAIR_DIAGNOSTIC_PREPARATION_SINGLE_START_WITH_OWNED_POST_RETAINED_TERMINATION',
    authorizedUTC:utc(now-10000),expiresUTC:utc(now+600000),cloudAuthorized:false,
    closurePolicySha256:sha(encode(plan.closurePolicy))};
const grant={protocol:'DSG_BKL051_F06_OWNER_GRANT_V1',scope:body.scope,operation,subjectSha256,arbSha256,
    rqSha256:sha(fs.readFileSync(rq)),planSha256:sha(raw),approvalSha256:sha(encode(scopeDoc)),
    actions:['ACQUIRE','PREPARE','START','CLOSE_NATURAL','RELEASE'],notBeforeMs:now-10000,expiresAtMs:now+600000,maxStarts:1};
const approval=write('approval-fixture.json',encode(scopeDoc));
const owner=write('owner-fixture.json',sign(grant,'owner'));
const reviewInputs={stage,subjectSha256,trustSha256,arb,rq,owner,plan:output,approval};
const accepted=verifyFixture(reviewInputs);
assert.equal(accepted.compiled.budgetSeconds,240);
assert.equal(accepted.compiled.bootstrapEntrySha256,plan.bootstrapBinding.bootstrapEntrySha256);
assert.equal(accepted.admissionRequested,false);
const shortOwner=write('owner-short.json',sign({...grant,expiresAtMs:now+120000},'owner'));
const wrongOwner=write('owner-wrong-key.json',sign(grant,'rq'));
const expiredScopeData=encode({...scopeDoc,expiresUTC:utc(now+90000)});
const expiredScope=write('scope-short.json',expiredScopeData);
const boundExpired=write('owner-bound-short-scope.json',sign({...grant,approvalSha256:sha(expiredScopeData)},'owner'));
assert.throws(()=>verifyFixture({...reviewInputs,owner:shortOwner}),/F06_MANDATE_BUDGET_WINDOW/);
assert.throws(()=>verifyFixture({...reviewInputs,owner:wrongOwner}),/F06_AUTHORITY_SIGNATURE/);
assert.throws(()=>verifyFixture({...reviewInputs,plan:write('changed-plan.json',Buffer.concat([raw,Buffer.from('\n')]))}),
    /F06_AUTHORITY_OWNER_SCOPE/);
assert.throws(()=>verifyFixture({...reviewInputs,approval:expiredScope,owner:boundExpired}),/DARK_SCOPE_TIME/);
console.log(JSON.stringify({fixtureOnly:true,signatureAndScopeVerified:accepted.signatureAndScopeVerified,
    bootstrapEntrySha256:accepted.compiled.bootstrapEntrySha256, bootstrapEntryBytes:accepted.compiled.bootstrapEntryBytes,
    budget:accepted.compiled.budgetSeconds, invalidMandatesRejected:4,
    canonicalRegistryAccessed:false,admissionRequested:false,pixInsightStarted:false}));
