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

vm.runInContext(fs.readFileSync(path.join(__dirname,"profilo_nativo.js"),"utf8"),env);
const core={instance:221,automationMode:true,versionMajor:1,versionMinor:9,versionRelease:6,
    configDirPath:input.profileDirectory,pid:String(process.pid),otherInstancesRunning:()=>false};
const profile=env.bindZtfNativeProfile(core,{slot:221,reservation:input.scope.reservation,
    configDirectory:input.profileDirectory},proof=>client.assertProfileCustody(
        input.mode==="wrongSlot"?{...proof,slot:222}:proof));
const checks=[client.assertCurrentAdmission(input.scope),profile(221,input.scope.reservation)];

client.close();
checks.push(client.assertCurrentAdmission(input.scope));
console.log(JSON.stringify({connections,checks,foreignScope}));