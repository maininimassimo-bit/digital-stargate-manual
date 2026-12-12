'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {EventEmitter}=require('node:events');
const {test}=require('node:test');
const {attachTransport}=require('./original-parent-transport.cjs');

const turn=()=>new Promise(resolve=>setImmediate(resolve));

async function run(action) {
    const work=fs.mkdtempSync(path.join(__dirname,'journal-test-'));
    const child=new EventEmitter();
    child.stdin=new EventEmitter();
    child.stdout=new EventEmitter();
    child.stderr=new EventEmitter();
    child.killed=false;
    const commands=[];
    let sent;
    child.stdin.write=(line,cb)=>{commands.push(line);cb(null);sent?.();};
    try {
        await action({child,work,commands,onSend:fn=>{sent=fn;}});
    } finally {
        assert.equal(path.dirname(fs.realpathSync(work)),fs.realpathSync(__dirname));
        for(const leaf of fs.readdirSync(work)){
            const file=path.join(work,leaf);
            assert(fs.lstatSync(file).isFile());
            fs.unlinkSync(file);
        }
        fs.rmdirSync(work);
    }
}

async function waitFor(work,name,length) {
    const file=path.join(work,name);
    for(let i=0;i<200;i++){
        if(fs.existsSync(file)) {
            const bytes=fs.readFileSync(file);
            if(bytes.length===length) return bytes;
        }
        await new Promise(resolve=>setTimeout(resolve,5));
    }
    throw Error('Journal not written: '+name);
}

test('space is booked before queuing child streams and the exit receipt has a separate reserve',()=>run(async({child,work,commands})=>{
    const tx=attachTransport(child,work,{maxJournalBytes:672});
    child.stderr.emit('data',Buffer.alloc(100,65));
    child.stdout.emit('data',Buffer.alloc(61,66));
    child.stderr.emit('data',Buffer.alloc(50,67));
    assert.equal(tx.journalBytesReserved,100);
    assert.equal(tx.journalLimitReached,true);
    assert.match(tx.transportError.message,/TRANSPORT_JOURNAL_LIMIT/);
    assert.throws(()=>tx.send({command:'STATUS'}),/TRANSPORT_NOT_ACTIONABLE/);
    child.emit('exit',37,null);
    await tx.exitJournal;
    assert.equal((await waitFor(work,'parent-stderr.bin',100)).length,100);
    assert.equal(fs.existsSync(path.join(work,'parent-stdout.bin')),false);
    assert.equal(JSON.parse(fs.readFileSync(path.join(work,'parent-exit.json'),'utf8')).code,37);
    assert.equal(commands.length,0);
    assert.equal(child.killed,false);
}));

test('a command that does not fit is refused before delivery',()=>run(async({child,work,commands})=>{
    const tx=attachTransport(child,work,{maxJournalBytes:530});
    await assert.rejects(tx.send({command:'STATUS'}),/TRANSPORT_JOURNAL_LIMIT/);
    assert.equal(commands.length,0);
    assert.equal(tx.last,null);
    assert.deepEqual(fs.readdirSync(work),[]);
}));

test('a response crossing the remaining budget cannot update the protocol state',()=>run(async({child,work,commands,onSend})=>{
    const tx=attachTransport(child,work,{maxJournalBytes:722});
    const pending=tx.send({command:'STATUS'});
    const ready=new Promise(resolve=>onSend(resolve));
    await ready;
    const exact=tx.journalBytesReserved;
    assert(exact>0&&exact<210);
    child.stdout.emit('data',Buffer.from(JSON.stringify({reply:'x'.repeat(210-exact)})+'\n'));
    await assert.rejects(pending,/TRANSPORT_JOURNAL_LIMIT/);
    assert.equal(commands.length,1);
    assert.equal(tx.last,null);
    assert.deepEqual(fs.readdirSync(work),['commands.jsonl']);
}));

test('a journal at the exact limit is preserved and the next byte is refused',()=>run(async({child,work})=>{
    const tx=attachTransport(child,work,{maxJournalBytes:545});
    child.stderr.emit('data',Buffer.alloc(33,65));
    child.stderr.emit('data',Buffer.alloc(1,66));
    await turn();
    assert.equal(tx.journalBytesReserved,33);
    assert.equal(tx.journalLimitReached,true);
    assert.equal((await waitFor(work,'parent-stderr.bin',33)).length,33);
}));

test('an existing journal is refused with its bytes intact',()=>run(async({child,work})=>{
    const old=path.join(work,'parent-stderr.bin');
    fs.writeFileSync(old,'older attempt',{flag:'wx'});
    assert.throws(()=>attachTransport(child,work),/TRANSPORT_JOURNAL_ALREADY_EXISTS:parent-stderr.bin/);
    assert.equal(fs.readFileSync(old,'utf8'),'older attempt');
}));
