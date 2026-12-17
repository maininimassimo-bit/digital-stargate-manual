'use strict';

const fs = require('node:fs');
const path = require('node:path');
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

function attachTransport(child,directory,{maxWaitMs=300000,maxJournalBytes=DEFAULT_MAX_JOURNAL_BYTES}={}) {
    if(!Number.isSafeInteger(maxWaitMs)||maxWaitMs<1||maxWaitMs>300000)
        throw Error('TRANSPORT_TIMEOUT_CONFIGURATION');
    if(!Number.isSafeInteger(maxJournalBytes)||maxJournalBytes<=EXIT_RESERVE_BYTES||maxJournalBytes>DEFAULT_MAX_JOURNAL_BYTES)
        throw Error('TRANSPORT_JOURNAL_CONFIGURATION');
    assertFreshJournal(directory);
    const state={child,journalBytesReserved:0,journalLimitReached:false,buffer:Buffer.alloc(0),responses:[],pending:null,exit:null,exitJournal:null,transportError:null,last:null};
    const append=(name,data)=>fs.promises.appendFile(path.join(directory,name),data);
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
    let stdout=Promise.resolve(), stderr=Promise.resolve();
    child.stdout.on('data',data=>{
        if(!book(data)) return;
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
        if(book(data)) stderr=stderr.then(()=>append('parent-stderr.bin',data)).catch(fence);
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
        state.exitJournal=append('parent-exit.json',line);
        state.exitJournal.catch(fence);
    });
    child.on('close',()=>{
        // A final stdout chunk may still be queued for disk when the OS reports closure.
        stdout.then(()=>{if(state.pending) fence(Error('ORIGINAL_PARENT_EXIT'));},fence);
    });
    state.send=command=>{
        if(state.pending||state.exit||state.transportError||child.stdin.destroyed)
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
            Promise.resolve().then(async()=>{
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
module.exports={attachTransport,assertFreshJournal};
