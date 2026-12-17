"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
let opened=0;
class Hash{
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const env=vm.createContext({CryptographicHash:Hash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
vm.runInContext(fs.readFileSync(path.join(__dirname,"ammissione.js"),"utf8"),env);
function openLocalPipe(endpoint){
    const fd=fs.openSync(endpoint,"r+");
    opened++;
    return {
        send(raw){fs.writeSync(fd,Buffer.from(raw,"ascii"));},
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
}
vm.runInContext(fs.readFileSync(path.join(__dirname,"trasporto_scientifico.js"),"utf8"),env);
const live=env.bindZtfLiveAdmission(input.nonce,input.pin,input.scope,{openLocalPipe});
const first=live.assertCurrentAdmission(input.scope);
let evidence=null,error=null;
if(first && input.mode!=="missing"){
    try {
        const channel=env.bindScientificSupervisorTransport(input.stage,input.nonce,"Orion",
            {openLocalPipe},candidate=>candidate===input.slot,"ORION");
        try {
            channel.request("reserve",input.slot,{baseline:"baseline",model:"model",path:"output"});
            const saved=channel.request("hold",input.slot,{file:{sha256:"b".repeat(64),byteLength:4}});
            evidence=channel.request("readback",input.slot,saved).verified;
        }finally{
            channel.close();
        }
    }catch(e){error=e.message;}
}
const final=live.assertCurrentAdmission(input.scope);
try{live.close();}catch(e){error=e.message;}
console.log(JSON.stringify({first,final,opened,evidence,error}));