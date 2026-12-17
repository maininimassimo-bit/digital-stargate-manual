'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const python=process.argv[2];
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const current='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/CURRENT.json';
const active=path.join(path.dirname(current),'state','active.json');
const before=fs.readFileSync(current);
const runner=path.join(__dirname,'bootstrap.py');
const manifest=hash(fs.readFileSync(path.join(__dirname,'manifest-candidato.json')));
const holder=fs.mkdtempSync(path.join(os.tmpdir(),'decam-parent-v4-test-'));

function run(mode,overrides={},badPin){
    const body={schema:'DECAM_ORION_NATIVE_LAUNCHER_SUBJECT_V4',operation:'BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001',
        host:'DSG-SHARED',launcherComplete:true,slot:221,launcherSha256:manifest,
        observerKeySha256:'a'.repeat(64),observerManifestSha256:'b'.repeat(64),...overrides};
    const bytes=Buffer.from(JSON.stringify(Object.fromEntries(Object.entries(body).sort())));
    const input=path.join(holder,'subject.json');
    fs.writeFileSync(input,bytes);
    return spawnSync(python,['-I','-S','-B',runner,mode,input,badPin??hash(bytes)],
        {input:'',timeout:20000,maxBuffer:16384,windowsHide:true,stdio:['pipe','pipe','pipe']});
}

function refused(result,reason){
    assert.equal(result.status,1,result.stderr.toString());
    assert(result.stderr.toString().includes(reason));
    assert.equal(result.stdout.length,0);
    return reason;
}

try {
    assert(!fs.existsSync(active));
    const inspected=run('inspect');
    assert.equal(inspected.status,0,inspected.stderr.toString());
    const report=JSON.parse(inspected.stdout);
    assert(report.parentImported&&report.stagedFiles>=35);
    const rejected=[
        refused(run('run'),'DECAM_PARENT_FD3_REQUIRED'),
        refused(run('inspect',{launcherSha256:'0'.repeat(64)}),'DECAM_REVIEW_MANIFEST_PIN'),
        refused(run('inspect',{},'0'.repeat(64)),'DECAM_PARENT_SUBJECT_PIN'),
        refused(run('inspect',{slot:222}),'DECAM_PARENT_SUBJECT_SCOPE'),
    ];
    assert(fs.readFileSync(current).equals(before));
    assert(!fs.existsSync(active));
    console.log(JSON.stringify({...report,manifestSha256:manifest,rejected,canonicalCurrentUnchanged:true,
        fixtureSubjectOnly:true},null,2));
} finally {
    const file=path.join(holder,'subject.json');
    if(fs.existsSync(file))fs.unlinkSync(file);
    fs.rmdirSync(holder);
}
