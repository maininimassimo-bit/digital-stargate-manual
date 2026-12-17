'use strict';

const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const root=path.dirname(__dirname);
const acquisition=path.join(root,'BKL051-F06-Consegna-Fiducia-20261209','acquisisci.cjs');
const discovery=path.join(root,'BKL051-F06-Scoperta-Attestazione-20261209','individua.cjs');
const builder=path.join(root,'BKL051-F06-Congelamento-Attestato-20261209','prepara.py');
const tools=path.join(root,'BKL051-F06-Ricongelamento-Replica-Fisica-20261209');
const delta=path.join(root,'BKL051-F06-PREPARE-Durata-Intera-20261209');
const physical='O:/BKL051-F06-Pacchetti-Candidati';
const python='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe';
const verifier='O:/BKL051-M51-F06-attestazione-trust-20261204/verifica.cjs';
const material='O:/BKL051-M51-F06-materiale-20261204/material.json';
const sentinel='O:/BKL051-M51-F06-candidata-ingresso-operativo-20261204/review-only.invalid.json';
const sha = bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const isPin = value=>typeof value==='string' && /^[a-f0-9]{64}$/.test(value);
const pin=(file,expected)=>assert.equal(sha(fs.readFileSync(file)),expected,'F06_STAGE_FILE_PIN');

class StageOccupied extends Error {
    constructor() {
        super('F06_STAGE_ATTESTATION_OCCUPIED');
    }
}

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

function stage(handoff, parent, fixtureOnly=false) {
    const input=verifiedInputs(handoff,Date.now());
    const local=path.resolve(parent);
    assert(fixtureOnly ? /^C:\\/i.test(local) : local===path.resolve(physical),'F06_STAGE_PARENT');
    const nodeCheck=path.join(tools,'verifica.cjs');
    pin(process.execPath,'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484');
    pin(python,'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
    pin(builder,'73070f6d06cf0ae169d6353ece80ef2b293cf894ec19e43d989ad36393b532e3');
    pin(nodeCheck,'ac0443c6b62579585678380c7e77db29d30adbfec6bce5f07cda479b467b2752');
    fs.mkdirSync(local,{recursive:true});
    assert.equal(fs.realpathSync.native(local).toLowerCase(),local.toLowerCase(),'F06_STAGE_PARENT_ALIAS');
    // The target path is part of the frozen subject. Reserve it before preparing any component.
    const attempt=path.join(local,'F06-'+input.receipt.attestationSha256);
    try { fs.mkdirSync(attempt); }
    catch(error) {
        if(error.code==='EEXIST') throw new StageOccupied();
        throw error;
    }
    const target=path.join(attempt,'pacchetto');
    const report=JSON.parse(cp.execFileSync(python,['-I','-S','-B',builder,
        'O:/BKL051-F06-Padre-Custodia-Fisica-20261209',path.join(root,'BKL046-051-Common-F06-Custody-Rebind-20261209'),
        path.join(tools,'ricongela.py'),target,delta,input.receipt.trustSha256],
    {input:input.trust, encoding:'utf8', timeout:30000}));
    assert.equal(report.trust,input.receipt.trustSha256);
    assert.equal(report.f06,report.pythonSubject);
    assert.equal(report.productionApproved,false);
    const node=JSON.parse(cp.execFileSync(process.execPath,[nodeCheck,target,path.join(target,'TRUST.json'),
        report.f06,sentinel,report.ledger],{encoding:'utf8',timeout:15000}));
    assert.equal(node.nodeSubject,report.f06);
    assert.equal(node.admitted,false);
    assert(Date.now()<input.receipt.expiresAtMs,'F06_STAGE_EXPIRED_DURING_BUILD');
    fs.writeFileSync(path.join(attempt,'attestation.json'),input.attestation,{flag:'wx',flush:true});
    const result={protocol:'DSG_BKL051_F06_STAGED_FOR_REVIEW_V1', target, fixtureOnly,
        attestationReceipt:input.receipt, report, node, admissionRequested:false,pixInsightStarted:false};
    const pending=path.join(attempt,'.staged-for-review.pending');
    fs.writeFileSync(pending,JSON.stringify(result)+'\n',{flag:'wx',flush:true});
    fs.renameSync(pending,path.join(attempt,'STAGED-FOR-REVIEW.json'));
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
    let existing = reuse(input);
    let prepared = existing;
    if (!prepared) {
        try { prepared = create(handoff); }
        catch (error) {
            if (!(error instanceof StageOccupied)) throw error;
            existing = reuse(input);
            if (!existing) return { ...noAction, status: 'ATTESTATION_STAGE_OCCUPIED', staged: false };
            prepared = existing;
        }
    }
    return { ...noAction, status: existing ? 'EXISTING_STAGE_REVERIFIED' : 'STAGED_FOR_REVIEW',
        target: prepared.target, f06SubjectSha256: prepared.report.f06,
        commonSubjectSha256: prepared.report.common, staged: !existing };
}

function existingStage(input, parent = physical, fixtureOnly = false) {
    if (!fs.existsSync(parent)) return null;
    const local = path.resolve(parent);
    assert(fixtureOnly ? /^C:\\/i.test(local) : local === path.resolve(physical), 'F06_STAGE_PARENT');
    assert.equal(fs.realpathSync.native(local).toLowerCase(), local.toLowerCase(), 'F06_STAGE_PARENT_ALIAS');
    const candidates = [];
    for (const entry of fs.readdirSync(local, { withFileTypes: true })) {
        if (!entry.isDirectory() || !/^F06-[a-zA-Z0-9]+$/.test(entry.name)) continue;
        const attempt = path.join(local, entry.name);
        const marker = path.join(attempt, 'STAGED-FOR-REVIEW.json');
        if (!fs.existsSync(marker)) continue;
        const receipt = JSON.parse(fs.readFileSync(marker, 'utf8'));
        if (receipt.attestationReceipt?.attestationSha256 !== input.receipt.attestationSha256) continue;
        assert.equal(fs.realpathSync.native(attempt).toLowerCase(), attempt.toLowerCase(), 'F06_STAGE_ATTEMPT_ALIAS');
        assert.equal(receipt.protocol, 'DSG_BKL051_F06_STAGED_FOR_REVIEW_V1', 'F06_STAGE_RECEIPT_PROTOCOL');
        assert.equal(receipt.fixtureOnly, fixtureOnly, 'F06_STAGE_FIXTURE_RECEIPT');
        assert.equal(receipt.target, path.join(attempt, 'pacchetto'), 'F06_STAGE_RECEIPT_TARGET');
        assert.equal(fs.realpathSync.native(receipt.target).toLowerCase(), receipt.target.toLowerCase(), 'F06_STAGE_TARGET_ALIAS');
        assert.equal(receipt.report.trust, input.receipt.trustSha256, 'F06_STAGE_RECEIPT_TRUST');
        assert.equal(receipt.attestationReceipt.commit, input.receipt.commit, 'F06_STAGE_RECEIPT_COMMIT');
        pin(path.join(attempt, 'attestation.json'), input.receipt.attestationSha256);
        pin(path.join(receipt.target, 'TRUST.json'), input.receipt.trustSha256);
        candidates.push(receipt);
    }
    if (candidates.length === 0) return null;
    assert.equal(candidates.length, 1, 'F06_STAGE_MULTIPLE_MATCHING_RECEIPTS');
    const [receipt] = candidates;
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
