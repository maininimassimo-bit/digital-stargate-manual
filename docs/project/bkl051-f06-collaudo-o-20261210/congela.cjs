'use strict';

const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const root=path.dirname(__dirname);
const acquisition=path.join(root,'BKL051-F06-Consegna-Fiducia-20261209','acquisisci.cjs');
const discovery=path.join(root,'BKL051-F06-Scoperta-Attestazione-20261209','individua.cjs');
const builder=path.join(__dirname,'prepara.py');
const tools=path.join(root,'BKL051-F06-Ricongelamento-Replica-Fisica-20261209');
const baseline='e40556b696ef2297413902544d9bb075e8a429459fc1e714dee1ab16808061e9';
const common=path.join(root,'BKL046-051-R4-Descrittori-Generazioni-20261209','finali');
const frozenCommon=path.join(root,'BKL046-051-F06-Durata-Generazioni-20261209','finali','COMMON-SUBJECT.riallineato.json');
const physical='O:/BKL051-F06-Pacchetti-Candidati-Generazione-R4';
const python='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe';
const verifier='O:/BKL051-M51-F06-attestazione-trust-20261204/verifica.cjs';
const material='O:/BKL051-M51-F06-materiale-20261204/material.json';
const sentinel='O:/BKL051-M51-F06-candidata-ingresso-operativo-20261204/review-only.invalid.json';
const sha = bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const isPin = value=>typeof value==='string' && /^[a-f0-9]{64}$/.test(value);
const pin=(file,expected)=>assert.equal(sha(fs.readFileSync(file)),expected,'F06_STAGE_FILE_PIN');

function verifiedInputs(handoff, now) {
    const {protocol,receipt,publicInputs}=handoff;
    assert.equal(protocol,'DSG_BKL051_F06_FREEZE_INPUT_V1');
    assert(receipt.status==='VERIFIED_INPUT_FOR_NEW_FREEZE' && receipt.verificationOnly===true &&
        receipt.reviewOrGrantIssued===false && receipt.admissionRequested===false && receipt.gateWritten===false &&
        receipt.operationRef==='05664aa9514d4debb235d72284e00693' &&
        isPin(receipt.trustSha256) && isPin(receipt.attestationSha256) &&
        Number.isSafeInteger(receipt.expiresAtMs) && now<receipt.expiresAtMs,'F06_STAGE_RECEIPT');
    const decode=(encoded,digest)=>{
        assert(typeof encoded==='string' && encoded.length<=87384,'F06_STAGE_INPUT_SIZE');
        const bytes=Buffer.from(encoded,'base64');
        assert(bytes.length>0&&bytes.length<=65536&&bytes.toString('base64')===encoded&&sha(bytes)===digest,'F06_STAGE_INPUT_HASH');
        return bytes;
    };
    return {receipt, trust:decode(publicInputs.trustBase64,receipt.trustSha256),
        attestation:decode(publicInputs.attestationBase64,receipt.attestationSha256)};
}

function compilePackage(input, target, mode) {
    pin(python,'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
    pin(builder,'2b1e918675f3bded4b06751904bc314f5d84a22d3e0e4c05096f59d8853203c5');
    const report=JSON.parse(cp.execFileSync(python,['-I','-S','-B',builder,
        'O:/BKL051-F06-Durata-Generazioni-R4-20261209',common,frozenCommon,
        path.join(tools,'ricongela.py'),target,input.receipt.trustSha256,mode],
    {input:input.trust, encoding:'utf8', timeout:30000, stdio:['pipe','pipe','pipe']}));
    assert.equal(report.trust,input.receipt.trustSha256);
    assert.equal(report.f06,report.pythonSubject);
    assert.equal(report.productionApproved,false);
    assert.equal(report.baseline,baseline,'F06_STAGE_BASELINE');
    assert.equal(report.m51Budget,240,'F06_STAGE_M51_BUDGET');
    return report;
}

function stage(handoff, parent, fixtureOnly=false) {
    const input=verifiedInputs(handoff,Date.now());
    const local=path.resolve(parent);
    assert(fixtureOnly ? path.dirname(local).toLowerCase()===path.resolve('O:/BKL051-F06-Collaudo-20261210').toLowerCase() : local===path.resolve(physical),'F06_STAGE_PARENT');
    const nodeCheck=path.join(tools,'verifica.cjs');
    pin(process.execPath,'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484');
    pin(nodeCheck,'ac0443c6b62579585678380c7e77db29d30adbfec6bce5f07cda479b467b2752');
    fs.mkdirSync(local,{recursive:true});
    assert.equal(fs.realpathSync.native(local).toLowerCase(),local.toLowerCase(),'F06_STAGE_PARENT_ALIAS');
    const attempt=path.join(local,'F06-'+input.receipt.attestationSha256);
    fs.mkdirSync(attempt);
    const target=path.join(attempt,'pacchetto');
    const report=compilePackage(input,target,'write');
    const node=JSON.parse(cp.execFileSync(process.execPath,[nodeCheck,target,path.join(target,'TRUST.json'),
        report.f06,sentinel,report.ledger],{encoding:'utf8',timeout:15000}));
    assert.equal(node.nodeSubject,report.f06);
    assert.equal(node.admitted,false);
    assert(Date.now()<input.receipt.expiresAtMs,'F06_STAGE_EXPIRED_DURING_BUILD');
    fs.writeFileSync(path.join(attempt,'attestation.json'),input.attestation,{flag:'wx'});
    const result={protocol:'DSG_BKL051_F06_GENERATION_STAGED_FOR_REVIEW_V1', target, fixtureOnly,
        attestationReceipt:input.receipt, report, node, admissionRequested:false,pixInsightStarted:false};
    fs.writeFileSync(path.join(attempt,'STAGED-FOR-REVIEW.json'),JSON.stringify(result)+'\n',{flag:'wx'});
    return result;
}

function prepareNext({ findAttestation, acquire, reuse, create }) {
    const observed = findAttestation();
    assert.equal(observed.protocol, 'DSG_BKL051_F06_ATTESTATION_DISCOVERY_V1', 'F06_HANDOFF_DISCOVERY');
    const noAction = { discoveryStatus: observed.status, admissionRequested: false, pixInsightStarted: false };
    if (observed.status !== 'CANDIDATE_TO_VERIFY') return { ...noAction, status: 'WAITING_FOR_ATTESTATION', staged: false };
    const candidate = observed.candidate;
    assert(Number.isSafeInteger(candidate.commentId) && candidate.commentId > 0 &&
        /^[0-9a-f]{40}$/.test(candidate.commit) && isPin(candidate.attestationSha256), 'F06_HANDOFF_CANDIDATE');
    const handoff = acquire(candidate.commentId);
    const input = verifiedInputs(handoff, Date.now());
    assert.deepEqual([input.receipt.commentId, input.receipt.commit, input.receipt.attestationSha256],
        [candidate.commentId, candidate.commit, candidate.attestationSha256], 'F06_HANDOFF_CHANGED_AFTER_DISCOVERY');
    const existing = reuse(input);
    const prepared = existing || create(handoff);
    return { ...noAction, status: existing ? 'EXISTING_STAGE_REVERIFIED' : 'STAGED_FOR_REVIEW',
        target: prepared.target, f06SubjectSha256: prepared.report.f06,
        commonSubjectSha256: prepared.report.common, staged: !existing };
}

function existingStage(input, parent = physical, fixtureOnly = false) {
    if (!fs.existsSync(parent)) return null;
    const local = path.resolve(parent);
    assert(fixtureOnly ? path.dirname(local).toLowerCase()===path.resolve('O:/BKL051-F06-Collaudo-20261210').toLowerCase() : local === path.resolve(physical), 'F06_STAGE_PARENT');
    assert.equal(fs.realpathSync.native(local).toLowerCase(), local.toLowerCase(), 'F06_STAGE_PARENT_ALIAS');
    const attempt = path.join(local, 'F06-' + input.receipt.attestationSha256);
    if (!fs.existsSync(attempt)) return null;
    assert.equal(fs.realpathSync.native(attempt).toLowerCase(), attempt.toLowerCase(), 'F06_STAGE_ATTEMPT_ALIAS');
    const marker = path.join(attempt, 'STAGED-FOR-REVIEW.json');
    assert(fs.existsSync(marker), 'F06_STAGE_INCOMPLETE_OR_IN_PROGRESS');
    const receipt = JSON.parse(fs.readFileSync(marker, 'utf8'));
    assert.equal(receipt.protocol, 'DSG_BKL051_F06_GENERATION_STAGED_FOR_REVIEW_V1', 'F06_STAGE_RECEIPT_PROTOCOL');
    assert.equal(receipt.fixtureOnly, fixtureOnly, 'F06_STAGE_FIXTURE_RECEIPT');
    assert.equal(receipt.target, path.join(attempt, 'pacchetto'), 'F06_STAGE_RECEIPT_TARGET');
    assert.equal(fs.realpathSync.native(receipt.target).toLowerCase(), receipt.target.toLowerCase(), 'F06_STAGE_TARGET_ALIAS');
    assert.equal(receipt.report.trust, input.receipt.trustSha256, 'F06_STAGE_RECEIPT_TRUST');
    assert.deepEqual([receipt.attestationReceipt.commentId,receipt.attestationReceipt.commit,receipt.attestationReceipt.attestationSha256],
        [input.receipt.commentId,input.receipt.commit,input.receipt.attestationSha256], 'F06_STAGE_RECEIPT_ATTESTATION');
    pin(path.join(attempt, 'attestation.json'), input.receipt.attestationSha256);
    pin(path.join(receipt.target, 'TRUST.json'), input.receipt.trustSha256);
    assert.equal(receipt.report.baseline,baseline,'F06_STAGE_BASELINE');
    assert.equal(receipt.report.m51Budget,240,'F06_STAGE_M51_BUDGET');
    assert.deepEqual(compilePackage(input,receipt.target,'verify'),receipt.report,'F06_STAGE_REFREEZE_DRIFT');
    assert([receipt.report.f06, receipt.report.common].every(isPin), 'F06_STAGE_SUBJECT_PINS');
    const check = path.join(tools, 'verifica.cjs');
    pin(check, 'ac0443c6b62579585678380c7e77db29d30adbfec6bce5f07cda479b467b2752');
    const node = JSON.parse(cp.execFileSync(process.execPath, [check, receipt.target, path.join(receipt.target, 'TRUST.json'),
        receipt.report.f06, sentinel, receipt.report.ledger], { encoding: 'utf8', timeout: 15000 }));
    assert.equal(node.nodeSubject, receipt.report.f06, 'F06_STAGE_RECHECK_SUBJECT');
    assert.equal(node.admitted, false, 'F06_STAGE_RECHECK_ADMISSION');
    pin(path.join(receipt.target, 'COMMON-SUBJECT.review.json'), receipt.report.common);
    return receipt;
}

function main() {
    assert.equal(process.argv.length, 2, 'F06_HANDOFF_ARGUMENTS');
    assert.equal(require('node:os').hostname().toUpperCase(), 'DSG-SHARED', 'F06_STAGE_HOST');
    pin(discovery, '7fd355f1098c21249c6da5e81cc2d28465c7414e81c3e7e2677a0811fcc4b02b');
    pin(acquisition, '7b1ab40001ed9585c4bc0d35b2ad7029751865a69dd6c9ebb34fb560b509b5a8');
    const call = (file, args, timeout) => JSON.parse(cp.execFileSync(process.execPath, [file, ...args], { encoding: 'utf8', timeout }));
    const result = prepareNext({ findAttestation: () => call(discovery, [], 70000),
        acquire: comment => call(acquisition, [String(comment), 'O:/BKL051-M51-F06-candidata-revisione-20261204', material, verifier], 130000),
        reuse: existingStage, create: handoff => stage(handoff, physical) });
    console.log(JSON.stringify(result));
}

module.exports={prepareNext,stageFixture:(handoff,parent)=>stage(handoff,parent,true),
    reuseFixture:(input,parent)=>existingStage(input,parent,true)};
if(require.main===module) {
    try {main();} catch (error) {console.error(error.message);process.exitCode=1;}
}
