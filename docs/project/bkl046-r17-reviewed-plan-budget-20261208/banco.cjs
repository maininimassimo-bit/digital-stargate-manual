'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const cp=require('node:child_process');
const {readReviewedSeconds}=require('./budget_plan.cjs');
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const original=fs.readFileSync(path.join(__dirname,'PIANO-CONGELATO.txt'));
const proposed=fs.readFileSync(path.join(__dirname,'PIANO-PROPOSTO.txt'));
const base=proposed.toString('utf8');
const marker='DSG_R4_JOB_BUDGET_V1 seconds=3600';
const replace=value=>Buffer.from(base.replace(marker,value));
const withBytes=(suffix)=>Buffer.concat([proposed,Buffer.from(suffix)]);
const pythonCode=[
    'import base64,json,runpy,sys',
    'read=runpy.run_path(sys.argv[1])["read_reviewed_seconds"]',
    'result={}',
    'for case in json.load(sys.stdin):',
    ' try:result[case["name"]]=read(base64.b64decode(case["raw"]),expected_sha256=case["pin"],expected_bytes=case["size"])',
    ' except ValueError as error:result[case["name"]]=str(error)',
    'print(json.dumps(result))'
].join('\n');

assert.equal(hash(original),'7d105ed5dd49c201b16b9109f8dd67a0bd5b56defe375f971cded1289ec158c5');
assert.equal((base.match(new RegExp(marker,'g'))||[]).length,1);
const programs=[
    ['proposed',proposed,3600],
    ['frozen_predecessor',original,'REVIEWED_PLAN_BUDGET_ROSTER'],
    ['altered_after_review',replace('DSG_R4_JOB_BUDGET_V1 seconds=3599'),'REVIEWED_PLAN_PIN',hash(proposed)],
    ['wrong_length',proposed,'REVIEWED_PLAN_PIN',hash(proposed),proposed.length+1],
    ['duplicate',withBytes('\n'+marker+'\n'),'REVIEWED_PLAN_BUDGET_ROSTER'],
    ['buried',replace('# '+marker),'REVIEWED_PLAN_BUDGET_VALUE'],
    ['zero',replace('DSG_R4_JOB_BUDGET_V1 seconds=0'),'REVIEWED_PLAN_BUDGET_VALUE'],
    ['overflow',replace('DSG_R4_JOB_BUDGET_V1 seconds=3601'),'REVIEWED_PLAN_BUDGET_VALUE'],
    ['leading_zero',replace('DSG_R4_JOB_BUDGET_V1 seconds=0360'),'REVIEWED_PLAN_BUDGET_VALUE'],
    ['fraction',replace('DSG_R4_JOB_BUDGET_V1 seconds=12.5'),'REVIEWED_PLAN_BUDGET_VALUE'],
    ['unicode_digit',replace('DSG_R4_JOB_BUDGET_V1 seconds=３６００'),'REVIEWED_PLAN_BUDGET_VALUE'],
    ['unicode_separator',withBytes('\u2028'),'REVIEWED_PLAN_TEXT'],
    ['invalid_utf8',withBytes(Buffer.from([0xff])),'REVIEWED_PLAN_TEXT'],
    ['utf8_bom',Buffer.concat([Buffer.from([0xef,0xbb,0xbf]),proposed]),'REVIEWED_PLAN_TEXT'],
    ['crlf',Buffer.from(base.replaceAll('\n','\r\n')),3600],
];
const input=[];
const node={};
const expected={};
for(const [name,raw,result,pin=hash(raw),size=raw.length] of programs){
    input.push({name,raw:raw.toString('base64'),pin,size});
    expected[name]=result;
    try{node[name]=readReviewedSeconds(raw,{expectedSha256:pin,expectedBytes:size});}
    catch(error){node[name]=error.message;}
}
assert.deepEqual(node,expected);
const py=JSON.parse(cp.execFileSync(python,['-I','-S','-B','-c',pythonCode,path.join(__dirname,'budget_plan.py')],
    {encoding:'utf8',input:JSON.stringify(input),windowsHide:true}));
assert.deepEqual(py,expected);
const evidence={schema:'BKL046_R17_REVIEWED_JOB_BUDGET_PLAN_V1',predecessorSha256:hash(original),
    proposedSha256:hash(proposed),proposedBytes:proposed.length,approved:false,launches:0,
    cases:node,pythonAndNodeAgree:true};
fs.writeFileSync(process.argv[2],JSON.stringify(evidence,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(evidence));
