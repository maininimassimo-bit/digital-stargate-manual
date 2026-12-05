const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");

const [root,fixtureDir]=process.argv.slice(2);
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const adapterSource=fs.readFileSync(path.join(root,"adattatore.js"));
assert.equal(sha(adapterSource),"377f4be475da77010fe70d4ac3dce167b631653e8d9a474b1b1ca0037a6d1877");

function test(fault) {
  const retained={resources:[],failures:[]};
  const counts={open:0,close:0,image:0,freed:0,seal:0};
  class Bytes {
    constructor(b) {this.raw=Buffer.isBuffer(b)?b:Buffer.from(b.buffer,b.byteOffset,b.byteLength); this.length=this.raw.length;}
    toHex(){return this.raw.toString("hex");}
    utf8ToString(){return this.raw.toString("utf8");}
    toFloat32Array(){return Float32Array.from({length:this.length/4},(_,i)=>this.raw.readFloatLE(i*4));}
    static stringToUTF8(s){return new Bytes(Buffer.from(s));}
  }
  class Hash {
    constructor(mode){assert.equal(mode,256);}
    initialize(){this.hash=crypto.createHash("sha256");}
    update(b){this.hash.update(b.raw);}
    finalize(){return {toHex:()=>this.hash.digest("hex")};}
  }
  class File {
    openForReading(file){this.file=file;this.data=fs.readFileSync(file);this.size=this.data.length;this.position=0;this.isOpen=true;++counts.open;}
    read(type,length){
      assert.equal(type,15);
      const isPlane=this.file.endsWith(".f32");
      if (isPlane && fault==="short") --length;
      const bytes=Buffer.from(this.data.subarray(0,length));
      if ((isPlane&&fault==="plane-hash")||(!isPlane&&fault==="manifest-hash")) bytes[0]^=1;
      this.position+=bytes.length;
      return new Bytes(bytes);
    }
    close(){this.isOpen=false;++counts.close;}
  }
  class Image {
    constructor(source,width,height,channels){this.width=width;this.height=height;this.numberOfChannels=channels;this.bitsPerSample=32;this.isReal=true;this.pixels=new Float32Array(source);++counts.image;}
    toFloat32Array(x0,y0,x1,y1,c){
      assert.deepEqual([x0,y0,x1,y1,c],[9,9,54,54,0]);
      return Float32Array.from({length:2025},(_,i)=>this.pixels[(9+Math.floor(i/45))*64+9+i%45]);
    }
    free(){if(fault==="release") throw Error("MOCK_RELEASE"); ++counts.freed;}
  }
  const store={
    resolveReadOnlyInput(name){
      assert.equal(path.basename(name),name);
      return path.join(fixtureDir,name==="manifest-scienza.json"?"fixture.json":name);
    },
    beginExclusive(){if(fault==="begin") throw Error("MOCK_BEGIN");},
    sealExclusive(name,bytes,expected){
      assert.equal(retained.resources.length,0);
      assert.equal(retained.failures.length,0);
      assert.equal(name,"uscite.json");
      assert.equal(sha(bytes.raw),expected);
      if(fault==="seal") return {name,bytes:bytes.length,sha256:"0".repeat(64)};
      ++counts.seal;
      return {name,bytes:bytes.length,sha256:expected};
    }
  };
  const ctx=vm.createContext({ByteArray:Bytes,File,Image,CryptographicHash:Hash,store,retained});
  vm.runInContext(adapterSource.toString("utf8"),ctx);
  vm.runInContext(fs.readFileSync(path.join(root,"evaluate.js"),"utf8"),ctx);
  const run=()=>vm.runInContext("evaluateSaturationFixture(createIgapsPjsrAdapter(store,retained,15))",ctx);
  let numerical=null;
  if(!fault){
    const value=run();
    numerical={cases:value.cases,checks:value.checks,apertureRefusals:value.apertureRefusals,maximumMetricDifference:value.maximumMetricDifference};
    assert.equal(value.cases,32);
    assert.equal(value.checks,160);
    assert.equal(value.apertureRefusals,2);
    assert.ok(value.maximumMetricDifference<1e-5);
    assert.equal(counts.seal,1);
    assert.equal(counts.open,353);
    assert.equal(counts.image,352);
    assert.equal(retained.failures.length,0);
  } else {
    assert.throws(run);
    assert.equal(counts.seal,0);
    assert.ok(retained.failures.length>0);
  }
  assert.equal(counts.open,counts.close);
  assert.equal(counts.image-counts.freed,fault==="release"?1:0);
  assert.equal(retained.resources.length,fault==="release"?1:0);
  return {fault:fault||"none",counts,numerical,retainedResources:retained.resources.length};
}
console.log(JSON.stringify({emulated:true,nativeExecuted:false,cases:[null,"begin","short","plane-hash","manifest-hash","release","seal"].map(test)}));