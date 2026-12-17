"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");

function confirmOriginal({pin,scope,proof,startupScriptSha256}) {
    class CryptographicHash {
        static SHA256=1;
        hash(raw){return {toHex:()=>crypto.createHash("sha256").update(raw).digest("hex")};}
    }
    const runtime=vm.createContext({CryptographicHash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
    vm.runInContext(fs.readFileSync(path.join(__dirname,"conferma.js"),"utf8"),runtime);
    for(const [name,digest] of [["candidata-pjsr.js",proof.entrySha256],
        ["piano-firmato.json",proof.bindingSha256],["piano-risolto.json",proof.resolvedPlanSha256],["avvio-native.js",startupScriptSha256]]){
        assert.equal(crypto.createHash("sha256").update(fs.readFileSync(path.join(proof.root,name))).digest("hex"),digest);
    }
    const io={openLocalPipe(address){
        const fd=fs.openSync(address,"r+");
        return {send(raw){fs.writeSync(fd,Buffer.from(raw,"ascii"));},
            receiveAcceptance(){
                function read(size){
                    const data=Buffer.alloc(size);
                    assert.equal(fs.readSync(fd,data,0,size,null),size);
                    return data.toString("ascii");
                }
                return read(parseInt(read(4),16));
            },close(){fs.closeSync(fd);}};
    }};
    assert.equal(runtime.bindHandoffConfirmation(pin,io)(scope,proof),true);
}
module.exports={confirmOriginal};
