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
let oracle;
const results=[];
for(const [i,mode] of ["full-emulated-chain","stale-at-entry","foreign-input","unwanted-plane-write","wrong-measurement","loss-after-numeric-write","duplicate"].entries()){
  const requestId="10000000-0000-4000-8000-00000000000"+(i+1);
  const admission={requestId,...subjects};
  const box=path.join(root,requestId);
  const numeric=path.join(box,"numerical","uscite.json");
  const seal=path.join(box,"numerical-seal.json");
  const verifyCurrent=binding=>{
    if(mode==="stale-at-entry" || (mode==="loss-after-numeric-write"&&fs.existsSync(numeric)))
      return {...binding,reservation:"30000000-0000-4000-8000-000000000001"};
    assert.deepEqual(binding,{...admission,inputManifestSha256:manifestPin});
    return binding;
  };
  const host=createStorage({root,kit,admission,verifyCurrent});
  const digestSeal=(bytes,expected=digest(bytes))=>host.sealExclusive("uscite.json",bytes,expected);
  if(mode==="full-emulated-chain"){
    const retained={resources:[],failures:[]};
    const store={...host,sealExclusive:(name,bytes,expected)=>host.sealExclusive(name,bytes.raw,expected)};
    const ctx=vm.createContext({ByteArray:Bytes,CryptographicHash:Hash,File,Image,store,retained});
    vm.runInContext(adapter,ctx); vm.runInContext(evaluation,ctx);
    const value=vm.runInContext("evaluateSaturationFixture(createIgapsPjsrAdapter(store,retained,15))",ctx);
    assert.equal(value.checks,160); assert.equal(retained.resources.length,0);
    oracle=fs.readFileSync(numeric);
    const receipt=JSON.parse(fs.readFileSync(seal));
    assert.equal(receipt.manifestSha256,digest(oracle));
    assert.equal(receipt.bindingSha256,digest(fs.readFileSync(path.join(box,"binding.json"))));
    assert.throws(()=>digestSeal(oracle),/STATE/);
  } else if(mode==="stale-at-entry") {
    assert.throws(()=>host.beginExclusive(),/CONTEXT_NOT_CURRENT/);
    assert(!fs.existsSync(box));
  } else {
    if(mode==="duplicate"){
      fs.mkdirSync(box);
      assert.throws(()=>host.beginExclusive(),/EEXIST/);
    } else {
      host.beginExclusive();
      if(mode==="foreign-input") assert.throws(()=>host.resolveReadOnlyInput("../plane-001.f32"),/INPUT_NAME/);
      if(mode==="unwanted-plane-write") assert.throws(()=>host.stageExclusive(),/UNEXPECTED_PLANE_WRITE/);
      if(mode==="wrong-measurement"){
        const altered=JSON.parse(oracle);
        altered.rows[0].methods.long_only.apertureRelativeError+=.01;
        assert.throws(()=>digestSeal(Buffer.from(JSON.stringify(altered))),/METRIC_MISMATCH/);
      }
      if(mode==="loss-after-numeric-write"){
        assert.throws(()=>digestSeal(oracle),/CONTEXT_NOT_CURRENT/);
        assert(fs.existsSync(numeric));
      }
    }
    assert(!fs.existsSync(seal));
  }
  results.push({scenario:mode,sealed:fs.existsSync(seal),numericalFilePresent:fs.existsSync(numeric)});
}
assert.equal(reference.scenarios.length,32);
assert.equal(fs.readdirSync(inputs).length,49);
console.log(JSON.stringify({emulatedPjsr:true,realFiles:true,canonicalRegistryAccessed:false,admissionRequested:false,
                            pixInsightStarted:false,scenarios:results}));