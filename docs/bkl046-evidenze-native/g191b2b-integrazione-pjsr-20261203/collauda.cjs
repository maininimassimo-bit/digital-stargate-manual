const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const [deps, work, kit] = process.argv.slice(2);
const {createStorage} = require(path.join(deps, "storage.cjs"));
const {createStorageProtocol} = require(path.join(deps, "storage_wire.cjs"));
const sha = value => crypto.createHash("sha256").update(value).digest("hex");
const modules = ["adattatore.js","valuta.js","bootstrap.js","storage_external_process.js","terminale.js"];
const sources = modules.map(name => fs.readFileSync(path.join(deps, name), "utf8"));

class Bytes {
    constructor(a) { this.raw=Buffer.from(a.buffer,a.byteOffset,a.byteLength); this.length=this.raw.length; }
    static stringToUTF8(text) { return new Bytes(Buffer.from(text,"utf8")); }
    toHex() { return this.raw.toString("hex"); }
    toBase64() { return this.raw.toString("base64"); }
    utf8ToString() { return this.raw.toString("utf8"); }
    toFloat32Array() {
        return Float32Array.from({length:this.length/4},(_,i)=>this.raw.readFloatLE(i*4));
    }
}
class Hash {
    constructor(bits) { assert.equal(bits,256); }
    initialize() { this.h=crypto.createHash("sha256"); }
    update(bytes) { this.h.update(bytes.raw); }
    finalize() { return {toHex:()=>this.h.digest("hex")}; }
}
class File {
    openForReading(name) {
        this.data=fs.readFileSync(name); this.size=this.data.length; this.position=0; this.isOpen=true;
    }
    read(type,length) { assert.equal(type,15); this.position=length; return new Bytes(this.data.subarray(0,length)); }
    close() { this.isOpen=false; }
}
class Image {
    constructor(samples,width,height,numberOfChannels) {
        Object.assign(this,{samples,width,height,numberOfChannels,bitsPerSample:32,isReal:true});
    }
    toFloat32Array(x0,y0,x1,y1,channel) {
        assert.deepEqual([x0,y0,x1,y1,channel],[0,0,64,64,0]); return this.samples;
    }
    free() {}
}

function exercise(fault) {
    const root=path.join(work,fault);
    fs.mkdirSync(root);
    const binding={requestId:"51515151-5151-4151-9151-515151515151",
        reservation:"46464646-4646-4464-9464-464646464646",subjectSha256:"a".repeat(64),
        admissionBindingSha256:"b".repeat(64)};
    const admission={...binding,pid:3210,creationFiletime:"134400000010000000"};
    let current=true, bridgeError=null;
    const storage=createStorage({root,kit,admission,verifyCurrent:expected=>current?expected:null});
    const wire=createStorageProtocol(storage,binding);
    const retained={resources:[],processes:[],failures:[]}, lines=[];
    class Process {
        start() { this.isRunning=true; }
        waitForStarted() { return true; }
        set stdin(frame) {
            const request=JSON.parse(frame);
            if (request.action==="SEAL" && fault==="expired") current=false;
            if (request.action==="SEAL" && fault==="alteredNumeric") {
                const raw=JSON.parse(Buffer.from(request.arguments.base64,"base64"));
                raw.cases[0].longRate+=10;
                const bytes=Buffer.from(JSON.stringify(raw));
                request.arguments={...request.arguments,base64:bytes.toString("base64"),sha256:sha(bytes)};
            }
            try {
                const reply=JSON.parse(wire(JSON.stringify(request)));
                if (request.action==="SEAL" && fault==="wrongReceipt") reply.value.sha256="0".repeat(64);
                this.pending=JSON.stringify(reply)+"\n";
            } catch (error) {
                bridgeError=error.message;
                this.pending=JSON.stringify({seq:request.seq,ok:false})+"\n";
                this.exitCode=1;
            }
        }
        get stdout() { const ready=this.pending; this.pending=""; return ready; }
        closeStandardInput() {
            this.isRunning=false;
            this.exitCode=this.exitCode ?? (fault==="dirtyExit" ? 9 : 0);
            this.exitStatus=0;
        }
        waitForFinished() { return true; }
    }
    const bootstrap={used:false,nodeExecutable:"fixture-node",bootstrapEntry:"fixture-entry",
        generatedDescriptor:"fixture-descriptor",binding};
    const context=vm.createContext({ByteArray:Bytes,File,Image,CryptographicHash:Hash,
        ExternalProcess:Process,ProcessExitStatus:{Normal:0},bootstrap,retained,announce:line=>lines.push(line)});
    for (const source of sources) vm.runInContext(source,context);
    const run=()=>vm.runInContext("finishG191B2BApertureBootstrap(bootstrap,retained,announce)",context);
    const box=path.join(root,binding.requestId);
    const sealPath=path.join(box,"numerical-seal.json");
    if (fault==="success") {
        assert.equal(run().cases.length,4);
        const seal=JSON.parse(fs.readFileSync(sealPath));
        assert.equal(seal.schema,"BKL046_G191B2B_NUMERICAL_SEAL_V1");
        assert.equal(seal.cases,4);
        assert.equal(seal.bindingSha256,sha(fs.readFileSync(path.join(box,"binding.json"))));
        assert.equal(seal.manifestSha256,sha(fs.readFileSync(path.join(box,"numerical","uscite.json"))));
        assert.deepEqual(lines,[["DSG_BKL046_G191B2B_TERMINAL_V1",...Object.values(binding),seal.manifestSha256].join(" ")]);
        assert.throws(run,/BOOTSTRAP_CONTEXT/);
        assert.equal(lines.length,1);
        assert.equal(retained.processes.length,0);
    } else {
        assert.throws(run);
        assert.equal(lines.length,0);
        assert.equal(fs.existsSync(sealPath),["wrongReceipt","dirtyExit"].includes(fault));
        if (fault==="expired") assert.match(bridgeError,/CONTEXT_NOT_CURRENT/);
        if (fault==="alteredNumeric") assert.match(bridgeError,/G191_STORAGE_NUMERIC/);
    }
    assert.equal(retained.resources.length,0);
    return {fault,bridgeError,sealPresent:fs.existsSync(sealPath),markerCount:lines.length,
        retainedBridge:retained.processes.length};
}

const cases=["success","expired","alteredNumeric","wrongReceipt","dirtyExit"].map(exercise);
console.log(JSON.stringify({emulatedProcess:true,productionCoordinatorContacted:false,nativeAdmission:false,
    pixInsightStarted:false,cases}));
