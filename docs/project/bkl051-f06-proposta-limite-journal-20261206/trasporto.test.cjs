'use strict';
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const cp=require('node:child_process');
const events=require('node:events');
const {test}=require('node:test');
const {attachTransport}=require('./original-parent-transport.cjs');

async function fixture(source,run){
    const dir=fs.mkdtempSync(path.join(__dirname,'test-run-'));
    const script=path.join(dir,'peer.cjs');
    fs.writeFileSync(script,source,{flag:'wx'});
    const child=cp.spawn(process.execPath,[script],{stdio:['pipe','pipe','pipe'],windowsHide:true});
    const closed=events.once(child,'close');
    try {
        await run(child,dir);
    } finally {
        child.stdin.end();
        assert.deepEqual(await closed,[0,null]);
        assert.equal(path.dirname(fs.realpathSync(dir)),fs.realpathSync(__dirname));
        for(const leaf of fs.readdirSync(dir)){const name=path.join(dir,leaf);assert(fs.lstatSync(name).isFile());fs.unlinkSync(name);}
        fs.rmdirSync(dir);
    }
}
const peer = [
    "process.stdin.setEncoding('utf8');",
    "process.stdin.once('data',()=>{process.stdout.write('{\\\"valid\\\":');",
    "setTimeout(()=>process.stdout.write('true}\\n'),600);});"
].join('');

test('partial response fences the command while leaving the exact child alive',()=>fixture(peer,async(child,dir)=>{
    const messages=attachTransport(child,dir,{maxWaitMs:400});
    await assert.rejects(messages.send({command:'TICK'}),/ORIGINAL_PARENT_RESPONSE_TIMEOUT:TICK/);
    assert.equal(child.exitCode,null);
    assert.equal(child.killed,false);
    assert.throws(()=>messages.send({command:'TICK'}),/TRANSPORT_NOT_ACTIONABLE/);
    assert.equal(messages.last,null);
    const output=path.join(dir,'parent-stdout.bin');
    let complete=false;
    for(let i=0;i<100&&!complete;i++){
        complete=fs.existsSync(output)&&fs.readFileSync(output,'utf8').endsWith('true}\n');
        if(!complete) await new Promise(resolve=>setTimeout(resolve,25));
    }
    assert.equal(complete,true);
    assert.deepEqual(messages.responses,[]);
    assert.equal(messages.pending,null);
    assert.equal(child.exitCode,null);
}));
test('reply split across writes before deadline is assembled once',()=>fixture(peer,async(child,dir)=>{
    const messages=attachTransport(child,dir,{maxWaitMs:4000});
    assert.deepEqual(await messages.send({command:'STATUS'}),{valid:true});
    assert.deepEqual(messages.responses,[{valid:true}]);
    assert.equal(messages.pending,null);
    assert.equal(messages.transportError,null);
}));
test('unsolicited extra frame in same chunk fences before response adoption',()=>fixture(
    "process.stdin.once('data',()=>process.stdout.write('{}\\n{}\\n'));",async(child,dir)=>{
        const messages=attachTransport(child,dir,{maxWaitMs:4000});
        await assert.rejects(messages.send({command:'STATUS'}),/UNSOLICITED_RESPONSE/);
        assert.equal(messages.last,null);
        assert.equal(child.exitCode,null);
    }));
