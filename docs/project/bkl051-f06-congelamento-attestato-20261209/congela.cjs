'use strict';

const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const root=path.dirname(__dirname);
const acquisition=path.join(root,'BKL051-F06-Consegna-Fiducia-20261209','acquisisci.cjs');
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
    const builder=path.join(__dirname,'prepara.py');
    const nodeCheck=path.join(tools,'verifica.cjs');
    pin(process.execPath,'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484');
    pin(python,'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
    pin(builder,'73070f6d06cf0ae169d6353ece80ef2b293cf894ec19e43d989ad36393b532e3');
    pin(nodeCheck,'ac0443c6b62579585678380c7e77db29d30adbfec6bce5f07cda479b467b2752');
    fs.mkdirSync(local,{recursive:true});
    assert.equal(fs.realpathSync.native(local).toLowerCase(),local.toLowerCase(),'F06_STAGE_PARENT_ALIAS');
    const attempt=fs.mkdtempSync(path.join(local,'F06-'));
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
    fs.writeFileSync(path.join(attempt,'attestation.json'),input.attestation,{flag:'wx'});
    const result={protocol:'DSG_BKL051_F06_STAGED_FOR_REVIEW_V1', target, fixtureOnly,
        attestationReceipt:input.receipt, report, node, admissionRequested:false,pixInsightStarted:false};
    fs.writeFileSync(path.join(attempt,'STAGED-FOR-REVIEW.json'),JSON.stringify(result)+'\n',{flag:'wx'});
    return result;
}

function main() {
    const [comment,...extra]=process.argv.slice(2);
    assert(/^[1-9][0-9]{0,15}$/.test(comment) && extra.length===0,'F06_STAGE_COMMENT_ID');
    assert.equal(process.env.COMPUTERNAME?.toUpperCase(),'DSG-SHARED','F06_STAGE_HOST');
    pin(acquisition,'7b1ab40001ed9585c4bc0d35b2ad7029751865a69dd6c9ebb34fb560b509b5a8');
    const handoff=JSON.parse(cp.execFileSync(process.execPath,[acquisition,comment,
        'O:/BKL051-M51-F06-candidata-revisione-20261204',material,verifier],{encoding:'utf8',timeout:130000}));
    console.log(JSON.stringify(stage(handoff,physical)));
}

module.exports={stageFixture:(handoff,parent)=>stage(handoff,parent,true)};
if(require.main===module) {
    try {main();} catch (error) {console.error(error.message);process.exitCode=1;}
}
