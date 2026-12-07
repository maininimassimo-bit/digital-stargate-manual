"use strict";
const fs=require("node:fs");
const crypto=require("node:crypto");
const {createContext,runInContext}=require("node:vm");
const path=require("node:path");
const {pin,scope,proof,mode}=JSON.parse(fs.readFileSync(0,"utf8"));
let reply;
class CryptographicHash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const context=createContext({CryptographicHash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
runInContext(fs.readFileSync(path.join(__dirname,"conferma.js"),"utf8"),context);
const lib={openLocalPipe(address){
    const fd=fs.openSync(address,"r+");
    return {send(raw){fs.writeSync(fd,Buffer.from(raw,"ascii"));},
        receiveAcceptance(){
            function read(size){
                const data=Buffer.alloc(size);
                const count=fs.readSync(fd,data,0,size,null);
                if(count!==size)throw Error("ZTF_FIXTURE_PIPE_CLOSED");
                return data.toString("ascii");
            }
            reply=read(parseInt(read(4),16));
            return mode==="substitutedReceipt"?reply.replace(/.$/," "):reply;
        },close(){fs.closeSync(fd);}};
}};
const bound=context.bindHandoffConfirmation(pin,lib);
try {
    const ok=bound(scope,proof);
    let replay=false;
    try{bound(scope,proof);}catch(error){replay=error.message==="ZTF_HANDOFF_CONFIRMATION_REPLAY";}
    process.stdout.write(JSON.stringify({ok,replay}));
} catch(error) {
    process.stdout.write(JSON.stringify({error:error.message}));
}
