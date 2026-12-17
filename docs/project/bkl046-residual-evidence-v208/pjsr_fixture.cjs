"use strict";
const fs=require("node:fs");
const path=require("node:path");
const assert=require("node:assert/strict");
const vm=require("node:vm");
const {createHash}=require("node:crypto");
const root=process.argv[2];
const sleep=ms=>Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0,ms);
function write(file,data){
    const tmp=file+".part";
    fs.writeFileSync(tmp,data,{flag:"wx"});
    assert(!fs.existsSync(file));
    fs.renameSync(tmp,file);
}
function wait(file,timeout){
    const until=Date.now()+timeout;
    while(!fs.existsSync(file) || fs.statSync(file).size===0){
        if(Date.now()>=until) return false;
        sleep(12);
    }
    return true;
}
class ByteArray {
    constructor(raw){this.raw=Buffer.from(raw instanceof ByteArray?raw.raw:raw);}
    get length(){return this.raw.length;}
    at(i){return this.raw[i];}
    toBase64(){return this.raw.toString("base64");}
    utf8ToString(){return this.raw.toString("utf8");}
    static stringToUTF8(value){return new ByteArray(Buffer.from(value,"utf8"));}
    static fromBase64(value){return new ByteArray(Buffer.from(value,"base64"));}
}
class ExternalProcess {
    constructor(){this.index=0;this.pid=0;this.response=null;this.exitCode=null;}
    start(exe,args) {
        assert.equal(path.normalize(args[0]),path.join(root,"endpoint.cjs"));
        assert.equal(path.normalize(args[1]),path.join(root,"handoff.json"));
        assert.equal(path.normalize(exe),path.normalize(process.execPath));
        write(path.join(root,"start-helper"),args[2]);
    }
    waitForStarted(ms) {
        const marker=path.join(root,"helper-ready.json");
        if(!wait(marker,ms)) return false;
        this.pid=JSON.parse(fs.readFileSync(marker)).pid;
        return Number.isInteger(this.pid);
    }
    set standardInput(bytes) {
        const seq=this.index++;
        this.response=path.join(root,"pipe-"+seq+"-rx.json");
        write(path.join(root,"pipe-"+seq+"-tx.json"),bytes);
    }
    waitForDataWritten(){return true;}
    waitForDataAvailable(ms){return wait(this.response,ms);}
    get stdout(){
        if(!this.response || !fs.existsSync(this.response)||fs.statSync(this.response).size===0) return new ByteArray([]);
        const data=new ByteArray(fs.readFileSync(this.response));
        this.response=null;
        return data;
    }
    get stderr(){return new ByteArray([]);}
    closeStandardInput(){write(path.join(root,"pipe-eof"),"eof");}
    waitForFinished(ms){
        const file=path.join(root,"helper-exit.json");
        if(!wait(file,ms)) return false;
        this.exitCode=JSON.parse(fs.readFileSync(file)).code;
        return true;
    }
}
const views=[];
class ImageWindow {
    constructor(width,height,count,bits,real,color,id){
        this.isNull=false;
        const samples=Buffer.alloc(12);
        this.mainView={fullId:id,beginProcess(){},endProcess(){},image:{
            width,height,numberOfChannels:count,bitsPerSample:bits,isReal:real,
            setSamples(values){for(let i=0;i<values.length;i++)samples.writeFloatLE(values[i],i*4);},
            pixelData:()=>samples}};
        views.push(this);
    }
    forceClose(){views.splice(views.indexOf(this),1);}
    static get windows(){return views;}
    static windowById(id){return views.find(view=>view.mainView.fullId===id);}
}
const lines=[];
const file={exists:fs.existsSync,readFile:target=>new ByteArray(fs.readFileSync(target)),writeTextFile:write};
const realm=vm.createContext({File:file,ByteArray,ExternalProcess,ImageWindow,UndoFlag_NoSwapFile:4294967295,
    DrizzleIntegration:class{executeGlobal(){throw Error("unexpected DrizzleIntegration");}},CoreApplication:{versionBuild:1719},System:{msleep:sleep},Rect:class{}, console:{
        writeln:line=>lines.push(line),
        flush:()=>write(path.join(root,"client-console.log"),lines.join("\n")+"\n"),
    },CryptographicHash:class {
        hash(data){return {toHex:()=>createHash("sha256").update(data.raw).digest("hex")};}
    }});
const script=fs.readFileSync(path.join(root,"candidate.js"),"utf8").replace(/^#engine[^\n]*\n/,"");
vm.runInContext(script,realm);
