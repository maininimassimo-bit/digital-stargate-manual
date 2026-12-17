"use strict";
const vm=require("node:vm");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const assert=require("node:assert/strict");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const sha=value=>crypto.createHash("sha256").update(value).digest("hex");
const env=vm.createContext({});
const bytes=fs.readFileSync(path.join(__dirname,"candidata-pjsr.js"));
assert.equal(sha(bytes),"ac33cabfbdb7ffa43f3b256c13a090fe80b63f48a4dba73bd438afb762dd7523");
vm.runInContext(bytes.toString("utf8"),env);
const library=vm.runInContext("MarsZtfComponents",env);
const opened=new Map();
function open(endpoint){
    const fd=fs.openSync(endpoint,"r+");
    opened.set(endpoint,fd);
    return {
        send(raw){fs.writeSync(fd,Buffer.from(raw,"ascii"));},
        receiveAcceptance(){
            function read(size){
                const bytes=Buffer.alloc(size);
                if(fs.readSync(fd,bytes,0,size,null)!==size)throw Error("ZTF_FIXTURE_PIPE_CLOSED");
                return bytes.toString("ascii");
            }
            return read(parseInt(read(4),16));
        },
        close(){opened.delete(endpoint);fs.closeSync(fd);}
    };
}
let verdict=null,error=null;
const terminal=open(input.endpoint);
try{
    const artefacts=input.orion;
    if(input.mode==="badOrion")artefacts.treatment={...artefacts.treatment,sha256:"0".repeat(64)};
    const reply=library.bindOrionPublication(input.binding,{send:terminal.send,sha256:sha})(artefacts);
    const proof=terminal.receiveAcceptance();
    terminal.send(reply(proof));
    const continuation=library.bindM20Continuation(input.binding,input.invocation,sha(proof),artefacts.treatment.sha256,sha);
    const ack=continuation.receiveGrant(terminal.receiveAcceptance());
    terminal.send(input.mode==="wrongAck" ? ack+" " : ack);
    const start=terminal.receiveAcceptance();
    assert(continuation.receiveStart(start));
    const progress=open(input.progress);
    try{
        progress.send("stage-m20-recorded");
        assert.equal(progress.receiveAcceptance(),"OK");
    }finally{progress.close();}
    const terminalBinding={...input.binding,field:"M20",invocation:input.invocation};
    const m20=env.bindM20Terminal(terminalBinding,sha(start),sha,terminal,()=>true);
    m20.submit(input.claim);
    if(input.mode==="lostReadback"){
        terminal.receiveAcceptance();
    }else{
        verdict=m20.accept(terminal.receiveAcceptance());
    }
}catch(failed){error=failed.message;}
finally{terminal.close();}
assert(opened.size===0);
console.log(JSON.stringify({verdict,error}));
if(input.mode==="ordinary"){
    const started=Date.now();
    const waiting=setInterval(()=>{
        if(fs.existsSync(input.finished) || Date.now()-started>6000)clearInterval(waiting);
    },20);
}