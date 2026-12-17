"use strict";
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
let contacts=0,queries=0,frames=0;
class Gaia {
    static DataRelease_3_SP=4;
    static sources_ra=0;
    static sources_dec=1;
    static sources_magG=2;
    static sources_flux=3;
    executeGlobal(){
        if(this.command==="get-info"){
            Object.assign(this,{isValid:true,databaseHasMeanSpectrumData:true,databaseFilePaths:input.catalog,
                databaseSpectrumStart:336,databaseSpectrumStep:2,databaseSpectrumCount:343,databaseSpectrumBits:8});
        } else {
            queries++;
            this.sources=[[this.centerRA,this.centerDec,10,Array(343).fill(1)]];
        }
        return true;
    }
}
class FakeHash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const runtime=vm.createContext({Gaia,CryptographicHash:FakeHash,ByteArray:{stringToUTF8:value=>Buffer.from(value,"utf8")}});
vm.runInContext(fs.readFileSync(input.bundle,"utf8"),runtime);
vm.runInContext(fs.readFileSync(path.join(__dirname,"gaia_hooks.js"),"utf8"),runtime);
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
            if(fs.readSync(fd,data,0,size,null)!==size)throw Error("ZTF_PIPE_CLOSED");
            return data.toString("ascii");
        }
        const raw=read(parseInt(read(4),16));
        return input.mode==="fakeReceipt"?JSON.stringify({...JSON.parse(raw),token:"0".repeat(64)}):raw;
    },close(){fs.closeSync(fd);}};
}};
const hooks=runtime.bindNativeGaiaHooks(input.scope,input.nonce,input.pin,io,()=>true);
let result=null,error=null;
try{
    const observed=runtime.MarsZtfComponents.captureGaia(hooks.gaiaClass(),input.geometry,input.catalog,()=>true);
    const evidence=JSON.stringify({...input.scope,schema:"BKL046_ZTF_GAIA_OBSERVATION_V1",
        request:input.mode==="otherScope"?"different":input.scope.request,
        invocation:"orion-fixture",descriptorSha256:input.descriptor,nonce:input.nonce,
        before:observed.before,after:observed.after,
        cones:observed.cones.map(({id,sourceCount,withFiniteSpectrum})=>({id,sourceCount,withFiniteSpectrum}))});
    result=hooks.attestGaia(input.scope,observed,evidence);
    try{hooks.attestGaia(input.scope,observed,evidence);}
    catch(replay){if(replay.message!=="ZTF_GAIA_CHANNEL_REPLAY")throw replay;}
}catch(failed){error=failed.message;}
console.log(JSON.stringify({queries,frames,contacts,result,error}));
