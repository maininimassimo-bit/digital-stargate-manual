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
  toHex(){return this.raw.toString("hex");} utf8ToString(){return this.raw.toString("utf8");}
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
const {connect}=require("./lease_channel.cjs");
async function main(){
  const io=readline.createInterface({input:process.stdin})[Symbol.asyncIterator]();
  const packet=JSON.parse((await io.next()).value);
  const channel=connect(packet.config), retained={resources:[],failures:[]};
  const host=createStorage({root:packet.root,kit,admission:packet.config.binding,verifyCurrent:channel.verifyCurrent});
  const box=path.join(packet.root,packet.config.binding.requestId);
  const numeric=path.join(box,"numerical","uscite.json");
  const seal=path.join(box,"numerical-seal.json");
  try {
    if(packet.mode==="live"){
      const store={...host,sealExclusive:(name,bytes,expected)=>host.sealExclusive(name,bytes.raw,expected)};
      const ctx=vm.createContext({ByteArray:Bytes,CryptographicHash:Hash,File,Image,store,retained});
      vm.runInContext(adapter,ctx); vm.runInContext(evaluation,ctx);
      const value=vm.runInContext("evaluateSaturationFixture(createIgapsPjsrAdapter(store,retained,15))",ctx);
      assert.equal(value.checks,160); assert.equal(retained.resources.length,0);
      const raw=fs.readFileSync(numeric), receipt=JSON.parse(fs.readFileSync(seal));
      assert.equal(receipt.manifestSha256,digest(raw));
      assert.equal(receipt.bindingSha256,digest(fs.readFileSync(path.join(box,"binding.json"))));
      console.log(JSON.stringify({status:"SEALED_WHILE_LIVE",checks:value.checks,refused:value.apertureRefusals,
        sha256:digest(raw),sealPresent:true}));
    } else {
      host.beginExclusive();
      assert.equal(digest(fs.readFileSync(host.resolveReadOnlyInput("manifest-scienza.json"))),manifestPin);
      console.log(JSON.stringify({status:"OPEN_WHILE_LIVE"}));
      assert.equal((await io.next()).value,"observe-exit");
      const raw=fs.readFileSync(packet.oracle);
      assert.throws(()=>host.sealExclusive("uscite.json",raw,digest(raw)),/ORIGINAL_PROCESS_NOT_LIVE/);
      assert.throws(()=>host.sealExclusive("uscite.json",raw,digest(raw)),/SATURATION_STORAGE_STATE/);
      assert.throws(()=>channel.verifyCurrent(),/LEASE_CHANNEL_FAILED/);
      assert(!fs.existsSync(numeric)&&!fs.existsSync(seal));
      console.log(JSON.stringify({status:"REFUSED_AFTER_EXIT",sealPresent:false}));
    }
  } finally {channel.close(); await io.return();}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
