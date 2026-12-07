"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
let cursor=0,sent="",contacts=0,closed=0;
class FakeHash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const packed=Buffer.from(input.reply,"ascii");
class FakeFile {
    static readFile(name){return fs.readFileSync(name);}
    openForReadWrite(address){assert.equal(address,input.endpoint);contacts++;}
    read(_,size){
        const body=Buffer.concat([Buffer.from(packed.length.toString(16).padStart(4,"0")),packed]);
        const out=body.subarray(cursor,cursor+size);
        cursor+=size;
        return out;
    }
    write(raw){sent=raw.toString("ascii");}
    flush(){}
    close(){closed++;}
}
const env=vm.createContext({
    File:FakeFile,FileInfo:class {constructor(name){this.size=fs.statSync(name).size;}},
    CryptographicHash:FakeHash,ByteArray:{stringToUTF8:str=>Buffer.from(str,"utf8")},DataType_ByteArray:1,
    fixtureAdmission:input.admission,fixtureReservation:input.reservation,fixtureInputChecks:0,fixtureAdmissionChecks:0
});
const body=fs.readFileSync(input.script,"utf8");
assert(body.startsWith("#engine ECMA6\n"));
let error;
try{vm.runInContext(body.slice(body.indexOf("\n")+1),env);}
catch(e){error=e.message;}
if(sent)assert.equal(sent,input.request);
console.log(JSON.stringify({error,contacts,closed,inputChecks:env.fixtureInputChecks,admissionChecks:env.fixtureAdmissionChecks}));
