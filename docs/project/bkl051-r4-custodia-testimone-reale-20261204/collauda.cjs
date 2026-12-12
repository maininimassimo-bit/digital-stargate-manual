'use strict';

const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const events = require('node:events');
const fs = require('node:fs');
const vm = require('node:vm');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const descriptorPath = 'O:/dsg-shared-runtime-v3/BKL051-scientific-descriptor-a70f42a6b3039e1912efc59646b9dc41.json';
const descriptorBytes = fs.readFileSync(descriptorPath);
const descriptorSha256 = 'd9e1ebaf520a473a0e1773aac63609f09746857ac33072a2f43e50f1bc91345a';
assert.equal(sha(descriptorBytes),descriptorSha256);
const descriptor = JSON.parse(descriptorBytes);
const modulePath = descriptor.modules.common;
const rows = descriptor.rows.filter(row => row.path === modulePath);
assert.equal(rows.length,1);
const bytes = fs.readFileSync(modulePath);
const commonSourceSha256 = '582b2ee102342daff70b32f2dcc082be2fbe8f71324d8fe3f3cd5cff0c1f66f1';
assert.equal(rows[0].sha256,commonSourceSha256);
assert.equal(bytes.length,rows[0].byteLength);
assert.equal(sha(bytes),commonSourceSha256);
const common = {exports:{}};
vm.compileFunction(bytes.toString('utf8'),['require','module','exports'],{filename:modulePath})(
    name => {assert.equal(name,'node:vm');return vm;},common,common.exports);

const witness = "process.stdin.once('data',()=>{process.exitCode=Number(process.argv[1]);process.stdin.pause();clearTimeout(timer);});"
    + "const timer=setTimeout(()=>process.exit(91),2500);process.stdin.resume();";
const {OwnedCommonAdmission} = common.exports;
let internalSpawns = 0;
const host = {fs,crypto,cp:{spawn(){internalSpawns++;throw Error('UNEXPECTED_PROBE_SPAWN');}},require};
const cases = ['valid','missing-pid','throwing-pid','missing-stream','partial-close-listener'];

function restoreAfter(child, field, descriptor) {
    const saved = Object.getOwnPropertyDescriptor(child,field);
    Object.defineProperty(child,field,{configurable:true,...descriptor});
    return () => {
        if (saved) Object.defineProperty(child,field,saved);
        else delete child[field];
    };
}

async function scenario(role, name) {
    const expectedCode = name==='valid' ? 0 : 37;
    const child = cp.spawn(process.execPath,['-e',witness,String(expectedCode)],
        {stdio:['pipe','pipe','pipe'],windowsHide:true,env:Object.fromEntries(
            Object.entries(process.env).filter(([key]) => !['NODE_OPTIONS','NODE_PATH'].includes(key.toUpperCase())))});
    const closed = events.once(child,'close');
    closed.catch(()=>{});
    let restore=()=>{};
    const owner = new OwnedCommonAdmission(host,'1'.repeat(32));
    let checked;
    let caught;
    let expectedError;
    try {
        await events.once(child,'spawn');
        const originalPid = child.pid;
        assert.ok(Number.isInteger(originalPid) && originalPid!==process.pid);
        if (name==='missing-pid') restore=restoreAfter(child,'pid',{value:undefined});
        if (name==='throwing-pid') {
            expectedError=Error('WITNESS_PID_UNAVAILABLE');
            restore=restoreAfter(child,'pid',{get(){throw expectedError;}});
        }
        if (name==='missing-stream') restore=restoreAfter(child,'stdout',{value:null});
        if (name==='partial-close-listener') {
            expectedError=Error('WITNESS_CLOSE_LISTENER_UNAVAILABLE');
            const real=child.once;
            restore=restoreAfter(child,'once',{value(event,listener){
                if (event==='close') throw expectedError;
                return real.call(this,event,listener);
            }});
        }
        try { checked=owner.capture(role,child); } catch(error) { caught=error; }
        assert.equal(owner[role].child,child);
        if (name==='valid') {
            assert.equal(checked,child);
            assert.equal(owner[role].pid,originalPid);
            owner.custody();
            owner.original(owner[role]);
            if (role==='guardian') owner.guardianReleaseStarted=true;
        } else {
            assert.ok(caught instanceof Error);
            if (expectedError) assert.equal(caught,expectedError);
            else assert.equal(caught.message,'API_PROBE_COMMON_ORIGINAL_CHILD');
            assert.equal(owner[role].captureError,caught);
            assert.equal(owner.firstError,caught);
            assert.throws(()=>owner.custody(),/ORIGINAL_ACTOR_OR_FAILED/);
            if (role==='guardian') assert.throws(()=>owner.requireLiveGuardian(),error=>error===caught);
        }
    } finally {
        restore();
        if (!child.stdin.destroyed) child.stdin.end('exit\n');
        const [code,signal] = await closed;
        assert.equal(code,expectedCode);
        assert.equal(signal,null);
    }
    const recorded=owner[role].close;
    assert.equal(recorded===null,name==='partial-close-listener');
    if (recorded) assert.deepEqual(recorded,{code:expectedCode,signal:null});
    if (name==='valid') owner.original(owner[role],{closed:true});
    else assert.equal(owner.firstError,caught);
    return {role,scenario:name,originalRetained:true,firstFailurePreserved:name==='valid'?null:true,
        moduleObservedClose:recorded!==null,witnessExitCode:expectedCode,custodyRefused:name!=='valid'};
}

(async () => {
    const result=[];
    for (const role of ['guardian','parent']) {
        for (const name of cases) result.push(await scenario(role,name));
    }
    assert.equal(internalSpawns,0);
    const out={schema:'BKL051_R4_EARLY_CHILD_REAL_NODE_WITNESS_V1',finding:'ARB-APIOP-R4-001',
        descriptorSha256,commonSourceSha256,cases:result,internalSpawns,r4AdmissionRequested:false,pixInsightStarted:false};
    fs.writeFileSync(process.argv[2],JSON.stringify(out,null,2)+'\n',{flag:'wx'});
})().catch(error=>{console.error(error);process.exitCode=1;});
