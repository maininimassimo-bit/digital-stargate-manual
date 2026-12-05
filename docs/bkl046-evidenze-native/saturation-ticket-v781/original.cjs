const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");

const [component,kit]=process.argv.slice(2);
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


const readline=require("node:readline");
const {PipeBackedExternalProcess}=require("./pipe-emulator.cjs");
const moduleBytes=["storage_external_process.js","bootstrap.js","terminal.js"].map(n=>fs.readFileSync(path.join(__dirname,n),"utf8"));

function issueTemporaryReplicaTicket(pkt,kit,mode){
  const root=path.join(pkt.root,"ticket-fixture");
  fs.mkdirSync(root);
  const claims=path.join(root,"claims");
  fs.mkdirSync(claims);
  const binding=pkt.config.binding;
  const key=crypto.generateKeyPairSync("ed25519");
  const write=(file,value)=>fs.writeFileSync(file,JSON.stringify(value),{flag:"wx"});
  const trustFile=path.join(root,"trust.json");
  write(trustFile,{schema:"BKL046_CAL9560_BOOTSTRAP_ROLE_TRUST_V1",subjectSha256:binding.subjectSha256,
    supervisorPublic:key.publicKey.export({format:"der",type:"spki"}).toString("base64")});
  const ticketFile=path.join(root,"ticket.json");
  const launchContext={config:structuredClone(pkt.config),root:pkt.root,kit};
  if(mode==="wrong-bridge-parent") launchContext.config.binding.nativePeer.pid=process.pid+1;
  if(mode==="foreign-reservation") launchContext.config.binding.reservation="30000000-0000-4000-8000-000000000001";
  const now=Date.now();
  const ticketId="50000000-0000-4000-8000-000000000001";
  const body={schema:"BKL046_CAL9560_BOOTSTRAP_TICKET_V1",operation:binding.operation,ticketId,
    issuedMs:now-1200,expiresMs:mode==="expired"?now-1:now+105000,launchContext};
  let signature=crypto.sign(null,Buffer.from(JSON.stringify(body)),key.privateKey);
  if(mode==="wrong-signature") signature[0]^=1;
  write(ticketFile,{body,signature:signature.toString("base64")});
  const policy={trustFile,trustSha256:digest(fs.readFileSync(trustFile)),ticketFile,claimDirectory:claims,
    expected:{requestId:binding.requestId,reservation:binding.reservation,subjectSha256:binding.subjectSha256,
      admissionBindingSha256:binding.admissionBindingSha256,root:pkt.root,kit}};
  return {policy,claim:path.join(claims,ticketId+".claim")};
}

async function main(){
  const io=readline.createInterface({input:process.stdin})[Symbol.asyncIterator]();
  const pkt=JSON.parse((await io.next()).value);
  const mode=pkt.mode, binding=pkt.config.binding;
  assert.equal(binding.pid,process.pid,"REPLICA_ORIGINAL_PID");
  const b={requestId:binding.requestId,reservation:binding.reservation,
    subjectSha256:binding.subjectSha256,admissionBindingSha256:binding.admissionBindingSha256};
  const ticket=issueTemporaryReplicaTicket(pkt,kit,mode);
  const encoded=Buffer.from(JSON.stringify(ticket.policy)).toString("base64");
  const boot={used:false,nodeExecutable:process.execPath,bootstrapEntry:path.join(__dirname,"replica-endpoint.cjs"),
    generatedDescriptor:encoded,binding:b};
  const retained={resources:[],processes:[],failures:[]}, lines=[];
  let transport;
  class ExternalProcess extends PipeBackedExternalProcess{
    start(...args){transport=this; super.start(...args);}
  }
  const ctx=vm.createContext({ByteArray:Bytes,CryptographicHash:Hash,File,Image,ExternalProcess,
    ProcessExitStatus:{Normal:0},boot,retained,record:line=>{
      assert(!transport.isRunning); assert.equal(transport.exitCode,0); lines.push(line);
    }});
  for(const src of [adapter,evaluation,...moduleBytes]) vm.runInContext(src,ctx);
  const run=()=>vm.runInContext("finishSaturationNumericalBootstrap(boot,retained,record)",ctx);
  const request=path.join(pkt.root,b.requestId);
  let hash=null;
  if(mode==="valid"){
    const value=run();
    const receipt=JSON.parse(fs.readFileSync(path.join(request,"numerical-seal.json")));
    hash=digest(fs.readFileSync(path.join(request,"numerical","uscite.json")));
    assert.equal(hash,receipt.manifestSha256);
    assert.deepEqual(lines[0].split(" "),[
      "DSG_BKL046_CAL9560_TERMINAL_V1",b.requestId,b.reservation,b.subjectSha256,b.admissionBindingSha256,hash]);
    assert.equal(value.checks,160); assert.equal(value.apertureRefusals,2);
    assert.equal(retained.processes.length,0);
    assert.equal(transport.frames,356);
  } else {
    assert.throws(run);
    assert(!fs.existsSync(request));
    assert.equal(retained.processes.length,1);
    assert.equal(transport.exitCode,1);
  }
  const validFrames=mode==="valid"?transport.frames:null;
  const validExit=transport.exitCode;
  const validRetained=retained.processes.length;
  let replayRefused=null;
  if(mode==="valid"){
    const claim=fs.readFileSync(ticket.claim);
    assert.equal(JSON.parse(claim).requestId,b.requestId);
    boot.used=false;
    assert.throws(run);
    assert.equal(lines.length,1);
    assert.equal(transport.exitCode,1);
    assert.deepEqual(fs.readFileSync(ticket.claim),claim);
    replayRefused=true;
  } else assert(!fs.existsSync(ticket.claim));
  console.log(JSON.stringify({status:"TEST_RESULT",mode,hash,terminalLines:lines.length,frames:validFrames,replayRefused,
    bridgeExitCode:validExit,retainedProcesses:validRetained}));
  assert.equal((await io.next()).value,"finish");
  await io.return();
}
main().catch(error=>{console.error(error.message);process.stdin.destroy();process.exitCode=1;});
