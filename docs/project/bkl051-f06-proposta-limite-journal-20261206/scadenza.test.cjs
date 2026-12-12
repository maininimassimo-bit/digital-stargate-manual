'use strict';
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const {test}=require('node:test');
const {EventEmitter}=require('node:events');
const raw=fs.readFileSync(path.join(__dirname,'original-parent-transport.cjs'),'utf8');
const stall=ms=>{
    const limit=process.hrtime.bigint()+BigInt(ms)*1000000n;
    while(process.hrtime.bigint()<limit){}
};
function fixture(journal,respond){
    const module={exports:{}};
    const simulatedFs={promises:{appendFile:journal},lstatSync(){const e=new Error('absent');e.code='ENOENT';throw e;}};
    vm.compileFunction(raw,['module','exports','require'])(module,module.exports,id=>{
        if(id==='node:fs')return simulatedFs;
        assert.equal(id,'node:path');
        return path;
    });
    const child=new EventEmitter();
    child.stdin=new EventEmitter();
    child.stdout=new EventEmitter();
    child.stderr=new EventEmitter();
    child.exitCode=null;
    let sends=0;
    child.stdin.write=(_line,callback)=>{
        sends++;
        callback(null);
        respond(child);
    };
    return {tx:module.exports.attachTransport(child,'O:/fixture',{maxWaitMs:40}),child,sends:()=>sends};
}
const emit=child=>child.stdout.emit('data',Buffer.from('{}\n'));
const pass=()=>Promise.resolve();

test('monotonic check rejects a frame delivered after a loop stall',async()=>{
    const f=fixture(pass,child=>setImmediate(()=>{stall(100);emit(child);}));
    await assert.rejects(f.tx.send({command:'RETAIN'}),/RESPONSE_TIMEOUT:RETAIN/);
    assert.equal(f.sends(),1);
    assert.equal(f.tx.last,null);
    assert.equal(f.child.exitCode,null);
    assert.throws(()=>f.tx.send({command:'RELEASE_FILES'}),/TRANSPORT_NOT_ACTIONABLE/);
});
test('monotonic check rejects an early frame if journaling stalls beyond the deadline',async()=>{
    const f=fixture(name=>{
        if(name.endsWith('parent-stdout.bin'))stall(100);
        return pass();
    },child=>setImmediate(()=>emit(child)));
    await assert.rejects(f.tx.send({command:'RETAIN'}),/RESPONSE_TIMEOUT:RETAIN/);
    assert.equal(f.sends(),1);
    assert.equal(f.tx.last,null);
    assert.equal(f.child.exitCode,null);
});
test('a pending pre-send journal does not block the deadline or send a late command',async()=>{
    let resume;
    const journal=new Promise(resolve=>{resume=resolve;});
    const f=fixture(()=>journal,()=>assert.fail('late command'));
    await assert.rejects(f.tx.send({command:'START'}),/RESPONSE_TIMEOUT:START/);
    resume();
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal(f.sends(),0);
    assert.equal(f.tx.last,null);
    assert.equal(f.child.exitCode,null);
});
test('an unfinished response journal never advances the parent',async()=>{
    let resume;
    const journal=new Promise(resolve=>{resume=resolve;});
    const f=fixture(name=>name.endsWith('parent-stdout.bin')?journal:pass(),child=>setImmediate(()=>emit(child)));
    await assert.rejects(f.tx.send({command:'RETAIN'}),/RESPONSE_TIMEOUT:RETAIN/);
    resume();
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal(f.tx.last,null);
    assert.equal(f.sends(),1);
});
