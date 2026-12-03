
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const root=process.argv[2];
const manifestPin="fc2c68a90c3425dd6cc9befdb19d6f5855ca319c7252c0feb544d176f8b72cde";
let alter=false,shortRead=false,badCleanup=false;
class ByteArray {
  constructor(input){this.raw=Buffer.isBuffer(input)?input:Buffer.from(input.buffer,input.byteOffset,input.byteLength);
    this.length=this.raw.length;}
  toHex(){return this.raw.toString("hex");}
  utf8ToString(){return this.raw.toString("utf8");}
  toFloat32Array(){return Float32Array.from({length:this.raw.length/4},(_,i)=>this.raw.readFloatLE(i*4));}
}
class CryptographicHash {
  initialize(){this.h=crypto.createHash("sha256");}
  update(b){this.h.update(b.raw);}
  finalize(){return {toHex:()=>this.h.digest("hex")};}
  hash(b){return {toHex:()=>crypto.createHash("sha256").update(b.raw).digest("hex")};}
}
class File{
  constructor(){this.isOpen=false;}
  openForReading(file){this.raw=fs.readFileSync(file);this.size=this.raw.length;this.position=0;this.isOpen=true;}
  read(type,n){assert.equal(type,15);let raw=this.raw.subarray(0,shortRead?n-1:n);this.position=raw.length;return new ByteArray(raw);}
  close(){this.isOpen=false;}
}
class Image{
  constructor(pixels,w,h,c){Object.assign(this,{width:w,height:h,numberOfChannels:c,bitsPerSample:32,isReal:true,pixels});}
  toFloat32Array(x0,y0,x1,y1,c){
    assert.deepEqual([x0,y0,x1,y1,c],[0,0,64,64,0]);
    const reader=Float32Array.from(this.pixels);
    if(alter) reader[0]=0;
    return reader;
  }
  free(){if(badCleanup)throw Error('fixture cleanup');this.pixels=null;}
}
const storage={resolveReadOnlyInput:file=>{assert.equal(path.basename(file),file);return path.join(root,file);}};
const CoreApplication={versionBuild:1719};
const ImageWindow={windows:[]};
const fresh=()=>({resources:[],failures:[]});
const ok=fresh();
const result=verifyRgbCfaFixture(storage,ok,manifestPin);
assert.equal(result.channelChecks,18);
assert.equal(result.tiles.filter(x=>x.role==='positive').reduce((n,x)=>n+x.bands.B.normalizationOnly,0),10);
CoreApplication.versionBuild=1706;
assert.throws(()=>verifyRgbCfaFixture(storage,fresh(),manifestPin),/BUILD/);
CoreApplication.versionBuild=1719;
shortRead=true;
const short=fresh();
assert.throws(()=>verifyRgbCfaFixture(storage,short,manifestPin),/SHORT_OR_CHANGED/);
assert.equal(short.resources.length,0);
shortRead=false;
alter=true;
const changed=fresh();
assert.throws(()=>verifyRgbCfaFixture(storage,changed,manifestPin),/IMAGE_ROUNDTRIP/);
assert.equal(changed.resources.length,0);
badCleanup=true;
const failed=fresh();
assert.throws(()=>verifyRgbCfaFixture(storage,failed,manifestPin),
  e=>e.message==='RGB_NATIVE_IMAGE_RETAINED'&&e.primary.message==='RGB_NATIVE_IMAGE_ROUNDTRIP'&&e.cleanup.message==='fixture cleanup');
assert.equal(failed.resources.length,1);
console.log(JSON.stringify({emulatedPjsrAbi:true,pixelCodeRoundTripVerified:24576,channelChecks:result.channelChecks,
  negativeCases:4,actualPixInsightExecuted:false}));

