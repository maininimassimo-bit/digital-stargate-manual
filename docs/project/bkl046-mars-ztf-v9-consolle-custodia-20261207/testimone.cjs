"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
let contacts=0,frames=0;
class FakeHash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const runtime=vm.createContext({CryptographicHash:FakeHash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
for(const source of ["trasporto_scientifico.js","mars_hooks.js"])
    vm.runInContext(fs.readFileSync(path.join(__dirname,source),"utf8"),runtime);
const io={openLocalPipe(address){
    contacts++;
    const fd=fs.openSync(address,"r+");
    return {send(raw){
        frames++;
        const value=input.mode==="changedChunk"&&frames===2?" "+raw.slice(1):raw;
        fs.writeSync(fd,Buffer.from(value,"ascii"));
    },receiveAcceptance(){
        function read(size){
            const data=Buffer.alloc(size);
            if(fs.readSync(fd,data,0,size,null)!==size)throw Error("MARS_PIPE_CLOSED");
            return data.toString("ascii");
        }
        const raw=read(parseInt(read(4),16));
        return input.mode==="fakeReceipt"?JSON.stringify({...JSON.parse(raw),token:"0".repeat(64)}):raw;
    },close(){fs.closeSync(fd);}};
}};
const supervisor=runtime.bindScientificSupervisorTransport(input.pin,input.nonce,input.scope.field,io,()=>true,"MARS");
const sha256=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const digest=bytes=>({sha256:sha256(bytes),byteLength:bytes.length});
const artifacts={
    readPin(file,limit){
        const bytes=fs.readFileSync(file);
        if(bytes.length>limit)throw Error("MARS_FIXTURE_FILE_LIMIT");
        return digest(bytes);
    }
};
const hooks=runtime.bindNativeMarsHooks(input.scope,input.scope.field,supervisor,artifacts);
let result=null,error=null;
try{
    if(input.mode==="badOrder")supervisor.request("mark",input.scope,{name:"MGC_START"});
    const baseline=input.mode==="foreignBaseline"?{...input.baseline,sha256:"0".repeat(64)}:input.baseline;
    const plan=hooks.modelDescriptor(baseline);
    hooks.assertAdmittedInput(plan,plan.inputXisf);
    if(input.mode==="wrongAtlas")
        supervisor.request("atlas",input.scope,{path:plan.atlasPath,sha256:"0".repeat(64)});
    if(!hooks.assertAtlasIdentity(plan,plan.atlasPath))throw Error("ATLAS");
    hooks.assertConsoleExclusive(plan);
    hooks.assertFreshOutput(plan,plan.outputXisf);
    hooks.assertAdmittedInput(plan,plan.inputXisf);
    const start=hooks.mark("MGC_START");
    const end=hooks.mark("MGC_END");
    const text=Buffer.from("MGC fixture diagnostic. Risultato da verificare: àλ.\r\n","utf8");
    const log=input.mode==="ordinary" && input.scope.field==="Orion"?
        Buffer.alloc(1024*1024,text):text;
    log.toBase64=function(offset,size){return this.subarray(offset,offset+size).toString("base64");};
    if(input.mode==="consoleHuge"){
        supervisor.request("consoleBegin",input.scope,{file:{sha256:"a".repeat(64),byteLength:1024*1024+1}});
    }
    if(["consoleDigest","consoleOffset","consoleBase64"].includes(input.mode)){
        const file={sha256:"0".repeat(64),byteLength:log.length};
        supervisor.request("consoleBegin",input.scope,{file});
        const base64=input.mode==="consoleBase64" ? "!"+log.toBase64(0,log.length).slice(1) : log.toBase64(0,log.length);
        supervisor.request("consoleChunk",input.scope,{offset:input.mode==="consoleOffset"?1:0,base64});
        supervisor.request("consoleCommit",input.scope,{});
    }
    if(input.mode==="consoleCollision")
        fs.writeFileSync(plan.outputXisf.replace(/-model\.xisf$/,"-console.txt"),"preexisting",{flag:"wx"});
    const console=hooks.retainConsole(plan,log);
    if(input.mode==="consoleReplay")supervisor.request("consoleBegin",input.scope,{file:console});
    if(input.mode==="consoleClaimChanged")console.sha256="0".repeat(64);
    if(!hooks.assertAtlasIdentity(plan,plan.atlasPath))throw Error("ATLAS");
    hooks.assertAdmittedInput(plan,plan.inputXisf);
    const good=input.scope.field==="Orion";
    let model=null;
    if(good || input.mode==="unexpectedModel")fs.copyFileSync(input.model,plan.outputXisf,fs.constants.COPYFILE_EXCL);
    if(good){
        const held=hooks.holdSavedModel(plan,plan.outputXisf);
        const ordinal=hooks.mark("MGC_MODEL_READBACK");
        model=hooks.retainModelEvidence(plan,held,{
            readWithoutNormalization:true,image:input.statistics,endOrdinal:input.mode==="badOrdinal"?ordinal+1:ordinal
        });
        held.close();
    }
    result=hooks.publishMgcEvidence(plan,{scope:input.scope,startOrdinal:start,endOrdinal:end,
        nativeStatus:{executeGlobal:good,isValid:good},outcome:good?"MODEL_READ_BACK":"NATIVE_CAUSE_UNPROVEN",console,model});
}catch(failed){error=failed.message;}
finally{supervisor.close();}
console.log(JSON.stringify({contacts,frames,result,error}));
