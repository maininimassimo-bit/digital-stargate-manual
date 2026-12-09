'use strict';

const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const timeoutMs = Object.freeze({STATUS:10000,PREPARE:180000,START:30000,TICK:300000,
    CHECK_RETURN:180000,AUDIT_HISTORY:180000,RETAIN:180000,CLOSE_OWNED:30000,
    CLOSE_NATURAL:30000,RELEASE_FILES:180000,EXIT:30000});
const clock=()=>process.hrtime.bigint();

const DEFAULT_MAX_JOURNAL_BYTES=64*1024*1024;
const EXIT_RESERVE_BYTES=512;
const JOURNAL_FILES=['commands.jsonl','parent-stdout.bin','parent-stderr.bin','parent-exit.json'];

function assertFreshJournal(directory) {
    for(const name of JOURNAL_FILES) {
        try {
            fs.lstatSync(path.join(directory,name));
        } catch(error) {
            if(error.code==='ENOENT') continue;
            throw error;
        }
        throw Error('TRANSPORT_JOURNAL_ALREADY_EXISTS:'+name);
    }
}

const identity=stat=>[stat.dev,stat.ino,stat.birthtimeNs].map(String).join(":");
const options={bigint:true};

function inspectDirectory(directory) {
    const stat=fs.lstatSync(directory,options);
    if(!stat.isDirectory()||stat.isSymbolicLink())throw Error("F06_JOURNAL_DIRECTORY_IDENTITY");
    return identity(stat);
}

function write(fd,data) {
    return new Promise((resolve,reject)=>{
        fs.write(fd,data,0,data.length,null,(error,written)=>{
            if(error) reject(error);
            else if(written!==data.length) reject(Error("F06_JOURNAL_SHORT_WRITE"));
            else resolve();
        });
    });
}

function claimJournals(directory) {
    if(!path.isAbsolute(directory))throw Error("F06_JOURNAL_DIRECTORY_IDENTITY");
    const directoryId=inspectDirectory(directory);
    const entries=new Map();
    let closed=false;
    const requireDirectory=()=>{
        if(inspectDirectory(directory)!==directoryId)throw Error("F06_JOURNAL_DIRECTORY_IDENTITY");
    };
    function verify(entry) {
        requireDirectory();
        const opened=fs.fstatSync(entry.fd,options);
        const named=fs.lstatSync(entry.path,options);
        if(!opened.isFile()||!named.isFile()||named.isSymbolicLink()||opened.nlink!==1n||
           named.nlink!==1n||identity(opened)!==entry.identity||identity(named)!==entry.identity||opened.size!==entry.bytes||named.size!==entry.bytes)
            throw Error("F06_JOURNAL_FILE_IDENTITY:"+entry.name);
    }
    try {
        for(const name of JOURNAL_FILES) {
            requireDirectory();
            const file=path.join(directory,name);
            const fd=fs.openSync(file,"wx+");
            try {
                const stat=fs.fstatSync(fd,options);
                const entry={name,fd,path:file,identity:identity(stat),queue:Promise.resolve(),bytes:0n,digest:crypto.createHash("sha256"),sha256:null};
                verify(entry);
                entries.set(name,entry);
            } catch(error) {
                fs.closeSync(fd);
                throw error;
            }
        }
        // Verify the complete claim before it becomes visible to the caller.
        for(const entry of entries.values()) verify(entry);
    } catch(error) {
        for(const entry of entries.values()) fs.closeSync(entry.fd);
        // Keep any exclusively created leaves as evidence of the failed attempt.
        throw error;
    }
    let sealed=false;
    const filesMatch=()=>{
        for(const entry of entries.values()) {
            verify(entry);
            if(!entry.sha256)throw Error("F06_JOURNAL_NOT_SEALED");
            const digest=crypto.createHash("sha256");
            const buffer=Buffer.allocUnsafe(262144);
            const length=Number(entry.bytes);
            for(let offset=0;offset<length;) {
                const expected=Math.min(buffer.length,length-offset);
                const count=fs.readSync(entry.fd,buffer,0,expected,offset);
                if(count!==expected)throw Error("F06_JOURNAL_READBACK_LENGTH");
                digest.update(buffer.subarray(0,count));
                offset+=count;
            }
            if(digest.digest("hex")!==entry.sha256)throw Error("F06_JOURNAL_READBACK_HASH");
            verify(entry);
        }
    };
    return Object.freeze({
        append(name,data) {
            if(closed||sealed||!entries.has(name)||!Buffer.isBuffer(data))throw Error("F06_JOURNAL_SCOPE");
            const entry=entries.get(name);
            const payload=Buffer.from(data);
            entry.queue=entry.queue.then(async()=>{
                verify(entry);
                await write(entry.fd,payload);
                entry.bytes+=BigInt(payload.length);
                entry.digest.update(payload);
                verify(entry);
            });
            return entry.queue;
        },
        verify() {
            if(closed)throw Error("F06_JOURNAL_CLOSED");
            for(const entry of entries.values()) verify(entry);
        },
        async seal() {
            if(closed||sealed)throw Error("F06_JOURNAL_SEAL_SCOPE");
            sealed=true;
            await Promise.all([...entries.values()].map(entry=>entry.queue));
            for(const entry of entries.values()) {
                verify(entry);
                fs.fsyncSync(entry.fd);
                entry.sha256=entry.digest.digest("hex");
            }
            filesMatch();
        },
        assertSealed() {
            if(closed||!sealed)throw Error("F06_JOURNAL_NOT_SEALED");
            filesMatch();
        },
        snapshot() {
            if(closed||!sealed)throw Error("F06_JOURNAL_NOT_SEALED");
            filesMatch();
            const files=Object.fromEntries([...entries].map(([name,entry])=>[name,Object.freeze({
                byteLength:Number(entry.bytes),sha256:entry.sha256,identity:Object.freeze(entry.identity.split(":")),
            })]));
            return Object.freeze({directoryIdentity:Object.freeze(directoryId.split(":")),files:Object.freeze(files)});
        },
        async close() {
            if(closed)throw Error("F06_JOURNAL_CLOSED");
            closed=true;
            const pending=await Promise.allSettled([...entries.values()].map(entry=>entry.queue));
            let closeFailure;
            for(const entry of entries.values()) {
                try { fs.closeSync(entry.fd); }
                catch(error) { closeFailure??=error; }
            }
            const rejected=pending.find(value=>value.status==="rejected");
            if(rejected)throw rejected.reason;
            if(closeFailure)throw closeFailure;
        },
    });
}

function attachTransport(child,journals,{maxWaitMs=300000,maxJournalBytes=DEFAULT_MAX_JOURNAL_BYTES}={}) {
    if(!Number.isSafeInteger(maxWaitMs)||maxWaitMs<1||maxWaitMs>300000)
        throw Error('TRANSPORT_TIMEOUT_CONFIGURATION');
    if(!Number.isSafeInteger(maxJournalBytes)||maxJournalBytes<=EXIT_RESERVE_BYTES||maxJournalBytes>DEFAULT_MAX_JOURNAL_BYTES)
        throw Error('TRANSPORT_JOURNAL_CONFIGURATION');
    if(!['append','verify','seal','assertSealed','snapshot','close'].every(name=>typeof journals?.[name]==='function'))
        throw Error('TRANSPORT_JOURNAL_CUSTODY');
    const state={child,journalBytesReserved:0,journalLimitReached:false,buffer:Buffer.alloc(0),responses:[],pending:null,exit:null,exitJournal:null,transportError:null,last:null};
    const append=(name,data)=>journals.append(name,Buffer.from(data));
    let exitReceipt=null, closeObserved=false, disposeRequested=false, journalSettled=false, disposal=null;
    const dispose=()=>disposal??=journals.close().catch(fence);
    state.dispose=()=>{disposeRequested=true; if(journalSettled) return dispose();};
    state.assertJournalFinalized=()=>{
        if(!closeObserved||state.transportError||state.pending)throw Error('TRANSPORT_JOURNAL_INCOMPLETE');
        journals.assertSealed();
    };
    let handedOff=false;
    state.handoffJournal=async()=>{
        if(handedOff)throw Error('TRANSPORT_JOURNAL_HANDOFF_REPLAY');
        state.assertJournalFinalized();
        handedOff=true;
        const manifest=journals.snapshot();
        await dispose();
        if(state.transportError)throw state.transportError;
        return manifest;
    };
    function settle() {
        const pending=state.pending;
        state.pending=null;
        if(pending) clearTimeout(pending.timer);
        return pending;
    }
    function fence(error) {
        if(!state.transportError) state.transportError=error;
        settle()?.reject(state.transportError);
    }
    function book(data) {
        if(state.journalLimitReached) return false;
        const size=Buffer.byteLength(data);
        if(size>maxJournalBytes-EXIT_RESERVE_BYTES-state.journalBytesReserved) {
            state.journalLimitReached=true;
            fence(Error('TRANSPORT_JOURNAL_LIMIT'));
            return false;
        }
        state.journalBytesReserved+=size;
        return true;
    }

    function expired(pending){
        if(clock()<pending.deadline) return false;
        fence(Error('ORIGINAL_PARENT_RESPONSE_TIMEOUT:'+pending.command));
        return true;
    }
    let stdout=Promise.resolve(), stderr=Promise.resolve(), commands=Promise.resolve();
    child.stdout.on('data',data=>{
        if(closeObserved||!book(data)) return;
        const observed=state.pending;
        const wasSent=observed?.sent===true;
        stdout=stdout.then(async()=>{
            await append('parent-stdout.bin',data);
            // Retain late output for diagnosis without letting it advance the original protocol.
            if(state.transportError) return;
            if(!wasSent||observed!==state.pending) throw Error('UNSOLICITED_RESPONSE');
            if(expired(observed)) return;
            state.buffer=Buffer.concat([state.buffer,data]);
            const i=state.buffer.indexOf(10);
            if(i<0){
                if(state.buffer.length>16384) throw Error('RESPONSE_TOO_LARGE');
                return;
            }
            if(i+1>16384) throw Error('RESPONSE_TOO_LARGE');
            if(state.buffer.length!==i+1) throw Error('UNSOLICITED_RESPONSE');
            const value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(state.buffer.subarray(0,i)));
            if(expired(observed)) return;
            state.buffer=Buffer.alloc(0);
            const pending=settle();
            state.last=value;
            state.responses.push(value);
            pending.resolve(value);
        }).catch(fence);
    });
    child.stderr.on('data',data=>{
        if(!closeObserved&&book(data)) stderr=stderr.then(()=>append('parent-stderr.bin',data)).catch(fence);
    });
    child.stdin.on('error',fence);
    child.on('error',fence);
    child.once('exit',(code,signal)=>{
        state.exit={code,signal,observedUTC:new Date().toISOString()};
        const line=JSON.stringify(state.exit);
        if(Buffer.byteLength(line)>EXIT_RESERVE_BYTES) {
            fence(Error('TRANSPORT_EXIT_JOURNAL_LIMIT'));
            return;
        }
        exitReceipt=append('parent-exit.json',line);
        exitReceipt.catch(fence);
    });
    child.once('close',()=>{
        closeObserved=true;
        state.exitJournal=(async()=>{
            await Promise.all([stdout,stderr,commands]);
            if(state.pending) fence(Error('ORIGINAL_PARENT_EXIT'));
            if(!exitReceipt)throw Error('TRANSPORT_EXIT_JOURNAL_MISSING');
            await exitReceipt;
            if(state.transportError)throw state.transportError;
            await journals.seal();
            if(state.transportError)throw state.transportError;
        })();
        const completed=error=>{
            journalSettled=true;
            if(error) fence(error);
            if(disposeRequested) return dispose();
        };
        state.exitJournal.then(()=>completed(),completed);
    });
    state.send=command=>{
        if(closeObserved||state.pending||state.exit||state.transportError||child.stdin.destroyed)
            throw Error('TRANSPORT_NOT_ACTIONABLE');
        if(!Object.hasOwn(timeoutMs,command.command)) throw Error('TRANSPORT_COMMAND');
        const value={protocol:'DSG_NATIVE_DARK_DRIVER_V1',...command};
        const line=JSON.stringify(value)+'\n';
        if(Buffer.byteLength(line)>4096) throw Error('COMMAND_TOO_LARGE');
        return new Promise((resolve,reject)=>{
            const wait=Math.min(timeoutMs[value.command],maxWaitMs);
            const pending={resolve,reject,deadline:clock()+BigInt(wait)*1000000n,command:value.command,sent:false};
            pending.timer=setTimeout(()=>fence(Error('ORIGINAL_PARENT_RESPONSE_TIMEOUT:'+value.command)),wait);
            state.pending=pending;
            commands=commands.then(async()=>{
                const receipt=JSON.stringify({sentUTC:new Date().toISOString(),value})+'\n';
                if(!book(receipt)) return;
                await append('commands.jsonl',receipt);
                if(state.pending!==pending||expired(pending)) return;
                pending.sent=true;
                child.stdin.write(line,error=>{if(error) fence(error);});
            }).catch(fence);
        });
    };
    return state;
}
module.exports={attachTransport,assertFreshJournal,claimJournals};
