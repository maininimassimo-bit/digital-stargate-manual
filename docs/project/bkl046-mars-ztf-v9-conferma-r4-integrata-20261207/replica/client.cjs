"use strict";
const assert=require("node:assert/strict");
const net=require("node:net");
const crypto=require("node:crypto");
const {bindZtfOrionPublication}=require("./ricevuta.js");
const {bindZtfM20Continuation}=require("./continua.js");
const sha256=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const [address,input64,mode]=process.argv.slice(2);
const {bindM20Terminal}=require("./terminale.js");
let terminal;
const {binding,invocation,artifacts,terminalPins,handoff}=JSON.parse(Buffer.from(input64,"base64"));
require("./client-confirm.cjs").confirmOriginal(handoff);
const pipe=net.createConnection(address);
let bytes=Buffer.alloc(0), acceptOrion, m20, count=0;
pipe.setTimeout(8000);
pipe.once("connect",()=>{
    acceptOrion=bindZtfOrionPublication(binding,{        sha256,send(body){
            if (mode==="oldOrion") body=body.replace("_CLAIM_V2","_CLAIM_V1");
            if (mode==="wrongGaia") body=body.replace(artifacts.gaia.sha256,"0".repeat(64));
            pipe.write(body,"ascii");
        }})(artifacts);
});
function frame(raw) {
    switch(++count) {
        case 1: {
            const ack=acceptOrion(raw);
            m20=bindZtfM20Continuation(binding,invocation,sha256(raw),artifacts.treatment.sha256,sha256);
            pipe.write(ack);
            break;
        }
        case 2: {
            const ack=m20.receiveGrant(raw);
            if(mode==="noGrantAck") return pipe.end();
            if(mode==="wrongGrantAck"){
                const foreign=JSON.parse(ack);
                foreign.invocation+="other";
                return pipe.end(JSON.stringify(foreign));
            }
            pipe.write(ack);
            break;
        }
        case 3:
            assert.equal(m20.receiveStart(raw),true);
            assert.throws(()=>m20.receiveStart(raw),/ZTF_M20_START_ORDER/);
            terminal=bindM20Terminal({...binding,field:"M20",invocation},
                mode==="foreignTerminal"?"0".repeat(64):sha256(raw),sha256,{send(value){
                    const parsed=JSON.parse(value);
                    const read=parsed.schema.endsWith("RECEIPT_READ_V2");
                    if(!read&&mode==="aliasOnWire") value=value.replace(terminalPins.after.objectId,terminalPins.before.objectId);
                    if(!read&&mode==="olderSchema") value=value.replace("TERMINAL_CLAIM_V2","TERMINAL_CLAIM_V1");
                    if(read&&mode==="lostTerminalRead")return;
                    pipe.write(value);
                }},()=>true);
            terminal.submit({attempted:true,modelValid:false,unexpectedModelFile:false,
                treatmentPublished:false,startOrdinal:8,endOrdinal:9,artifacts:terminalPins});
            break;
        case 4:
            terminal.accept(raw);
            break;
        default: throw new Error("UNEXPECTED_EXTRA_PIPE_FRAME");
    }
}
pipe.on("data",chunk=>{
    bytes=Buffer.concat([bytes,chunk]);
    while(bytes.length>=4){
        const text=bytes.subarray(0,4).toString("ascii");
        if(!/^[a-f0-9]{4}$/.test(text)) return pipe.destroy();
        const size=parseInt(text,16);
        if(size===0||size>2048) return pipe.destroy();
        if(bytes.length<4+size) break;
        const raw=bytes.subarray(4,4+size).toString("ascii");
        bytes=bytes.subarray(4+size);
        try{frame(raw);}
        catch(error){console.error(error.message);process.exitCode=2;return pipe.end();}
    }
});
pipe.on("error",()=>{process.exitCode=3;});
pipe.on("timeout",()=>{pipe.destroy();process.exitCode=4;});