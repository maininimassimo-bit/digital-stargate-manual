const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const {createStorage}=require("./storage.cjs");
const [component,kit,root]=process.argv.slice(2);
const digest=b=>crypto.createHash("sha256").update(b).digest("hex");
const inputs=path.join(kit,"ingressi");
const reference=JSON.parse(fs.readFileSync(path.join(kit,"manifest-scienza.json")));
const manifestPin="5f84d7d057dc8b731e2239a64b5eea8cee86594531372f2aa9fccf803ebd3dd3";
const subjects={subjectSha256:"a".repeat(64),admissionBindingSha256:"b".repeat(64),
  reservation:"20000000-0000-4000-8000-000000000001",pid:12345,creationFiletime:"134398481352154997"};
const exact=(leaf,sha)=>{
  const raw=fs.readFileSync(path.join(component,leaf));
  assert.equal(digest(raw),sha);
  return raw.toString("utf8");
};
const adapter=exact("adattatore.js","377f4be475da77010fe70d4ac3dce167b631653e8d9a474b1b1ca0037a6d1877");
const evaluation=exact("evaluate.js","ca8591a192ba2f5916fe2f970934ff226e69076c1f21406a143db8e16031d1ac");
class Bytes {
  constructor(b){this.raw=Buffer.isBuffer(b)?b:Buffer.from(b.buffer,b.byteOffset,b.byteLength);this.length=this.raw.length;}
  toHex(){return this.raw.toString("hex");} toBase64(){return this.raw.toString("base64");} utf8ToString(){return this.raw.toString("utf8");}
  toFloat32Array(){return Float32Array.from({length:this.length/4},(_,i)=>this.raw.readFloatLE(4*i));}
  static stringToUTF8(s){return new Bytes(Buffer.from(s));}
}
class Hash {
  initialize(){this.hash=crypto.createHash("sha256");}
  update(b){this.hash.update(b.raw);}
  finalize(){return {toHex:()=>this.hash.digest("hex")};}
}
class File {
  openForReading(name){this.raw=fs.readFileSync(name);this.size=this.raw.length;this.position=0;this.isOpen=true;}
  read(type,n){assert.equal(type,15);const b=this.raw.subarray(this.position,this.position+n);this.position+=b.length;return new Bytes(b);}
  close(){this.isOpen=false;}
}
class Image {
  constructor(source,w,h,c){this.width=w;this.height=h;this.numberOfChannels=c;this.bitsPerSample=32;this.isReal=true;this.data=source;}
  toFloat32Array(x0,y0,x1,y1,c){
    assert.deepEqual([x0,y0,x1,y1,c],[9,9,54,54,0]);
    return Float32Array.from({length:2025},(_,i)=>this.data[(9+Math.floor(i/45))*64+9+i%45]);
  }
  free(){this.data=null;}
}

const {createStorageProtocol}=require("./storage_wire.cjs");
const moduleBytes=["storage_external_process.js","bootstrap.js","terminal.js"].map(n=>fs.readFileSync(path.join(__dirname,n),"utf8"));
const statuses=[];
for(const [i,fault] of ["full","wrong-binding","wrong-sequence","uncertain-exit"].entries()){
  const requestId="10000000-0000-4000-8000-00000000000"+(i+1);
  const admission={requestId,...subjects};
  const b={requestId,reservation:admission.reservation,subjectSha256:admission.subjectSha256,
    admissionBindingSha256:admission.admissionBindingSha256};
  const host=createStorage({root,kit,admission,verifyCurrent:binding=>binding});
  const handle=createStorageProtocol(host,b);
  const retained={resources:[],failures:[],processes:[]};
  const messages=[];
  let frames=0, splits=0, ended=false;
  class ExternalProcess {
    start(exe,args){assert.equal(exe,"test-node"); assert.deepEqual(Array.from(args),["test-entry","test-descriptor"]);
      this.isRunning=true; this.buffer=[]; this.exitStatus=0; this.exitCode=0;}
    waitForStarted(){return this.isRunning;}
    set stdin(request) {
      assert(request.endsWith("\n"));
      ++frames;
      let response=handle(request.slice(0,-1));
      if(fault==="wrong-sequence"&&frames===1){
        const altered=JSON.parse(response); ++altered.seq; response=JSON.stringify(altered);
      }
      const at=Math.floor(response.length/2);
      this.buffer=[response.slice(0,at),response.slice(at)+"\n"];
      ++splits;
    }
    get stdout(){return this.buffer.shift();}
    waitForDataAvailable(){return this.buffer.length>0;}
    closeStandardInput(){ended=true;}
    waitForFinished(){if(fault==="uncertain-exit") return false; this.isRunning=false; return true;}
  }
  const boot={used:false,nodeExecutable:"test-node",bootstrapEntry:"test-entry",generatedDescriptor:"test-descriptor",
    binding:fault==="wrong-binding"?{...b,reservation:"30000000-0000-4000-8000-000000000001"}:b};
  const ctx=vm.createContext({ByteArray:Bytes,CryptographicHash:Hash,File,Image,ExternalProcess,
    ProcessExitStatus:{Normal:0},boot,retained,record:line=>{assert(ended);messages.push(line);}});
  for(const src of [adapter,evaluation,...moduleBytes]) vm.runInContext(src,ctx);
  const run=()=>vm.runInContext("finishSaturationNumericalBootstrap(boot,retained,record)",ctx);
  const box=path.join(root,requestId), seal=path.join(box,"numerical-seal.json");
  if(fault==="full"){
    assert.equal(run().checks,160);
    assert.equal(messages.length,1);
    const receipt=JSON.parse(fs.readFileSync(seal));
    assert.deepEqual(messages[0].split(" "),[
      "DSG_BKL046_CAL9560_TERMINAL_V1",requestId,b.reservation,b.subjectSha256,b.admissionBindingSha256,receipt.manifestSha256]);
    assert.equal(splits,356);
    assert.throws(run,/BOOTSTRAP_CONTEXT/);
  } else {
    assert.throws(run);
    assert.equal(messages.length,0);
    assert.equal(fs.existsSync(seal),fault==="uncertain-exit");
    assert.equal(retained.processes.length,fault==="uncertain-exit"?1:0);
  }
  statuses.push({case:fault,frames,terminalLines:messages.length,
                 numericalSealPresent:fs.existsSync(seal),retainedProcesses:retained.processes.length});
}
console.log(JSON.stringify({emulatedExternalProcess:true,realFiles:true,productionAdmission:false,
                           pixInsightStarted:false,scenarios:statuses}));
