"use strict";
const net=require("node:net");
const crypto=require("node:crypto");
const {bindZtfOrionPublication}=require("./ricevuta.js");
const [address,input64,mode]=process.argv.slice(2);
const {binding,artifacts}=JSON.parse(Buffer.from(input64,"base64"));
const sha256=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const pipe=net.createConnection(address);
let bytes=Buffer.alloc(0), accept;
pipe.setTimeout(8000);
pipe.once("connect",()=>{
    accept=bindZtfOrionPublication(binding,{sha256,send:body=>pipe.write(body,"ascii")})(artifacts);
});
pipe.on("data",chunk=>{
    bytes=Buffer.concat([bytes,chunk]);
    if(bytes.length<4)return;
    const size=parseInt(bytes.subarray(0,4).toString("ascii"),16);
    if(bytes.length<4+size)return;
    try{
        const ack=accept(bytes.subarray(4).toString("ascii"));
        if(mode==="badAck") pipe.end(ack.replace(/"proofSha256":"[0-9a-f]{64}"/, '"proofSha256":"' + "0".repeat(64) + '"'));
        else if(mode==="noAck") pipe.end();
        else pipe.write(ack);
    }catch(error){
        console.error(error.message);
        pipe.end();
        process.exitCode=2;
    }
});
pipe.on("error",()=>{process.exitCode=3;});
pipe.on("timeout",()=>{pipe.destroy();process.exitCode=4;});