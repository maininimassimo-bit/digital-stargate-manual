'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const cp=require('node:child_process');
const {stageFixture}=require('../BKL051-F06-Congelamento-Attestato-20261209/congela.cjs');
const {planFixture}=require('./prepara.cjs');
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

const python='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe';
const source=String.raw`
import datetime as dt, json, runpy, sys
from hashlib import sha256
from pathlib import Path
builder, stage, plan_path = map(Path, sys.argv[1:])
raw=plan_path.read_bytes()
digest=lambda data:sha256(data).hexdigest()
plan=json.loads(raw)
compiled=runpy.run_path(str(builder))['compile_plan'](stage,Path('O:/BKL051-M51-F06-materiale-20261204/material.json'),request=json.load(sys.stdin))
assert raw==compiled
from tools.pixinsight.local_pilot.broker import encode
from tools.scientific_transients.native_dark_scope import verify_scope_records
from tools.scientific_transients.native_scoped_budget import LiveScopedNativeBudget
now=dt.datetime.now(dt.timezone.utc)
utc=lambda t:t.replace(microsecond=0).isoformat().replace('+00:00','Z')
approval=dict(protocol='DSG_NATIVE_CALIBRATION_PAIR_HUMAN_SCOPE_V1',operationRef=plan['operationRef'],planSha256=digest(raw),
 proposalSha256=plan['proposalSha256'],decisionRef='a'*32,maxStarts=1,maxRuntimeSeconds=240,
 permission='SINGLE_CALIBRATION_SERIES_PAIR_DIAGNOSTIC_PREPARATION_SINGLE_START_WITH_OWNED_POST_RETAINED_TERMINATION',
 authorizedUTC=utc(now-dt.timedelta(seconds=5)),expiresUTC=utc(now+dt.timedelta(seconds=260)),cloudAuthorized=False,
 closurePolicySha256=digest(encode(plan['closurePolicy'])))
scope=encode(approval)
result=verify_scope_records(raw,digest(raw),scope,digest(scope),LiveScopedNativeBudget(240))
assert result['state']=='RECORDS_CONSISTENT_NOT_AUTHENTICATED' and not result['nativeStartAuthorized']
print(json.dumps(result))
`;
const pythonCheck=JSON.parse(cp.execFileSync(python,['-I','-S','-B','-c',source,path.join(__dirname,'prepara.py'),stage,output],{
    input:JSON.stringify({subjectSha256,reviews:{ARB:{path:arb,sha256:arbSha256,byteLength:fs.statSync(arb).size},
        RQ:{path:rq,sha256:sha(fs.readFileSync(rq)),byteLength:fs.statSync(rq).size}}}),encoding:'utf8',timeout:20000,
}));
console.log(JSON.stringify({fixtureOnly:true,planSha256:prepared.planSha256,scopeCheckedByPinnedPython:pythonCheck.state,
    budget:pythonCheck.budgetSeconds,wrongTrustAndReviewsRejected:3,replayIdentical:true,existingPlanProtected:true,
    ownerGrantIssued:false,admissionRequested:false,pixInsightStarted:false}));
