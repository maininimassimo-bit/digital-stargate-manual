"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
let contacts=0,closed=0,pulses=[];
class FakeHash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
class FakeFile {
    static readFile(name){return fs.readFileSync(name);}
    openForReadWrite(address){
        assert(address===input.endpoint || address===input.live);
        this.isLive=address===input.live;
        contacts++;
    }
    write(raw){
        const sent=raw.toString("ascii");
        let body;
        if(this.isLive){
            const request=JSON.parse(sent);
            assert.equal(request.seq,pulses.length+1);
            pulses.push(request.action);
            const hash=crypto.createHash("sha256").update(sent).digest("hex");
            body=JSON.stringify({requestSha256:hash,schema:request.schema,seq:request.seq,
                token:(input.liveInvalid?"c":"b").repeat(64)});
        }else{
            assert.equal(sent,input.request);
            body=input.reply;
        }
        const packed=Buffer.from(body,"ascii");
        this.message=Buffer.concat([Buffer.from(packed.length.toString(16).padStart(4,"0")),packed]);
        this.cursor=0;
    }
    read(_,size){
        const out=this.message.subarray(this.cursor,this.cursor+size);
        this.cursor+=size;
        return out;
    }
    flush(){}
    close(){closed++;}
}

const env=vm.createContext({
    File:FakeFile,FileInfo:class {constructor(name){this.size=fs.statSync(name).size;}},
    CryptographicHash:FakeHash,ByteArray:{stringToUTF8:str=>Buffer.from(str,"utf8")},DataType_ByteArray:1,
    fixtureInputs:input.pinned===true,fixtureRuntimeChecks:0,fixtureAdmission:input.admission,fixtureReservation:input.reservation,fixtureInputChecks:0,fixtureAdmissionChecks:0
});
const body=fs.readFileSync(input.script,"utf8");
assert(body.startsWith("#engine ECMA6\n"));
let error;
try{vm.runInContext(body.slice(body.indexOf("\n")+1),env);}
catch(e){error=e.message;}

console.log(JSON.stringify({error,contacts,closed,pulses,runtimeChecks:env.fixtureRuntimeChecks,inputChecks:env.fixtureInputChecks,admissionChecks:env.fixtureAdmissionChecks}));
