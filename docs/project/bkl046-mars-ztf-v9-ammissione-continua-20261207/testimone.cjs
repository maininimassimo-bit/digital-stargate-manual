"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
let connections=0;
class Hash{
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const env=vm.createContext({CryptographicHash:Hash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
vm.runInContext(fs.readFileSync(path.join(__dirname,"ammissione.js"),"utf8"),env);
const client=env.bindZtfLiveAdmission(input.nonce,input.pin,input.scope,{openLocalPipe(endpoint){
    connections++;
    const fd=fs.openSync(endpoint,"r+");
    let first=null;
    return {
        send(raw){
            if(first===null)first=raw;
            else if(input.mode==="replayedFrame")raw=first;
            fs.writeSync(fd,Buffer.from(raw,"ascii"));
        },
        receiveAcceptance(){
            function read(size){
                const bytes=Buffer.alloc(size);
                if(fs.readSync(fd,bytes,0,size,null)!==size)throw Error("FIXTURE_PIPE_CLOSED");
                return bytes.toString("ascii");
            }
            return read(parseInt(read(4),16));
        },
        close(){fs.closeSync(fd);}
    };
}});
const foreignScope=client.assertCurrentAdmission({...input.scope,reservation:"wrong"});
const checks=[client.assertCurrentAdmission(input.scope),client.assertCurrentAdmission(input.scope)];
client.close();
checks.push(client.assertCurrentAdmission(input.scope));
console.log(JSON.stringify({connections,checks,foreignScope}));