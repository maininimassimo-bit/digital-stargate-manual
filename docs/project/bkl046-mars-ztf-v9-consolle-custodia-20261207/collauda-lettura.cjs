"use strict";
const vm=require("node:vm");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const assert=require("node:assert/strict");
let active=true,mode="ordinary",opened=0,closed=0,reads=0;
const raw=Buffer.from("PIN fixture");
class File {
    openForReading(name){assert(name.endsWith("/stage-1-identity.xisf"));opened++;this.isOpen=true;}
    get size(){return mode==="grow" && reads>0 ? raw.length+1 : raw.length;}
    read(_,size){reads++;assert.equal(size,raw.length);
        if(mode==="revoked")active=false;
        return mode==="short" ? raw.subarray(0,-1):raw;
    }
    close(){this.isOpen=false;closed++;}
}
class Hash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const env=vm.createContext({File,CryptographicHash:Hash,DataType_ByteArray:1});
vm.runInContext(fs.readFileSync(path.join(__dirname,"lettura_pjsr.js"),"utf8"),env);
const scope={reservation:"4b243fb0-d21e-4e31-bd70-cefb4bc075cd"},root="O:/fixture/"+scope.reservation;
const io=env.bindZtfReadOnlyArtifacts(root,scope,()=>active);
const leaf=root+"/stage-1-identity.xisf";
const got=io.readPin(leaf,80*1024*1024);
assert.equal(got.sha256,crypto.createHash("sha256").update(raw).digest("hex"));
assert.equal(got.byteLength,raw.length);
assert.throws(()=>io.readPin(root+"/../stage-1-identity.xisf",300),/ZTF_NATIVE_ARTIFACT_PATH/);
assert.throws(()=>io.readPin(root+"/stage-1-console.txt",300),/ZTF_NATIVE_ARTIFACT_PATH/);
assert.throws(()=>io.readPin(leaf,4),/ZTF_NATIVE_ARTIFACT_SIZE/);
mode="short";
assert.throws(()=>io.readPin(leaf,300),/ZTF_NATIVE_ARTIFACT_READ/);
mode="grow";
reads=0;
assert.throws(()=>io.readPin(leaf,300),/ZTF_NATIVE_ARTIFACT_READ/);
mode="revoked";
assert.throws(()=>io.readPin(leaf,300),/ZTF_NATIVE_ARTIFACT_ADMISSION/);
const count=opened;
assert.throws(()=>io.readPin(leaf,300),/ZTF_NATIVE_ARTIFACT_ADMISSION/);
assert.equal(opened,count);
assert.equal(opened,closed);
console.log(JSON.stringify({pinMatched:true,negativeControls:7,opened,closed,simulatedPjsrFile:true}));