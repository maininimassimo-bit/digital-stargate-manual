const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const [base,kit,primitive,body,work]=process.argv.slice(2);
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const digest='cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9';
const modules=[[primitive,'92b3e1a56d9835a182671253cc0001107363fa034c6f50807e0465955a2b8f53'],
               [body,'1ec5f8f8d21c72a5449177f2aae031c87c26f88409dffd2d35c4047118584be9']];
const fixed=modules.map(([file,hash])=>{
  const bytes=fs.readFileSync(file);
  assert.equal(sha(bytes),hash);
  return bytes.toString();
});
const adapterBytes=fs.readFileSync(path.join(base,'adattatore.js'));

function fixture(name, fault) {
  let manifestPath;
  const folder=path.join(work,name);
  const retained={resources:[],failures:[]};
  const counts={fileOpened:0,fileClosed:0,imageCreated:0,imageFreed:0,sealed:0};
  class Bytes {
    constructor(array) {
      this.raw=Buffer.isBuffer(array) ? array : Buffer.from(array.buffer,array.byteOffset,array.byteLength);
      this.length=this.raw.length;
    }
    toHex() {return this.raw.toString('hex');}
    utf8ToString() {return this.raw.toString('utf8');}
    toFloat32Array() {return Float32Array.from({length:this.length/4},(_,i)=>this.raw.readFloatLE(i*4));}
    static stringToUTF8(value) {return new Bytes(Buffer.from(value));}
  }
  class Hasher {
    constructor(id) {assert.equal(id,256);}
    initialize() {this.hash=crypto.createHash('sha256');}
    update(bytes) {this.hash.update(bytes.raw);}
    finalize() {return {toHex:()=>this.hash.digest('hex')};}
  }
  class File {
    openForReading(file) {
      this.data=fs.readFileSync(file);
      this.size=this.data.length;
      this.position=0;
      this.isOpen=true;
      this.manifest=manifestPath===file;
      counts.fileOpened++;
    }
    read(type,length) {
      assert.equal(type,15);
      if (!this.manifest && fault==='short') length--;
      if (!this.manifest && fault==='read-close') throw Error('MOCK_READ');
      const bytes=Buffer.from(this.data.subarray(0,length));
      this.position+=bytes.length;
      if (!this.manifest && fault==='digest') bytes[0]^=1;
      return new Bytes(bytes);
    }
    close() {
      if (!this.manifest && (fault==='close' || fault==='read-close')) throw Error('MOCK_CLOSE');
      this.isOpen=false;
      counts.fileClosed++;
    }
  }
  class Image {
    constructor(source, width, height, channels) {
      const copy=typeof source!=='number';
      this.width=copy ? width : source;
      this.height=copy ? height : width;
      this.numberOfChannels=copy ? channels : height;
      this.bitsPerSample=32;
      this.isReal=true;
      this.source=copy;
      this.pixels=copy ? new Float32Array(source) : new Float32Array(4096);
      this.interpolation=5;
      counts.imageCreated++;
    }
    interpolate(x,y,c) {
      assert.equal(c,0);
      assert.equal(this.interpolation,1);
      const i=Math.floor(x), j=Math.floor(y), dx=x-i,dy=y-j,k=64*j+i,p=this.pixels;
      return (1-dx)*(1-dy)*p[k]+dx*(1-dy)*p[k+1]+(1-dx)*dy*p[k+64]+dx*dy*p[k+65];
    }
    setSample(value,x,y,c) {
      assert.equal(c,0);
      this.pixels[y*64+x]=value;
    }
    toFloat32Array(x0,y0,x1,y1,c) {
      assert.deepEqual([x0,y0,x1,y1,c],[1,1,63,63,0]);
      return Float32Array.from({length:3844},(_,i)=>this.pixels[(1+Math.floor(i/62))*64+1+i%62]);
    }
    free() {
      assert.equal(this.interpolation,5);
      if (fault==='free' && counts.imageCreated===2 && counts.imageFreed===0 && !this.source)
        throw Error('MOCK_FREE');
      counts.imageFreed++;
    }
  }
  const context=vm.createContext({File,Image,ByteArray:Bytes,CryptographicHash:Hasher});
  for (const js of [...fixed,adapterBytes.toString()]) vm.runInContext(js,context);
  function stage(name,bytes,expected) {
    assert.equal(path.basename(name),name);
    const child=path.join(folder,name);
    fs.writeFileSync(child,bytes.raw,{flag:'wx'});
    const reread=fs.readFileSync(child);
    assert.equal(sha(reread),expected);
    return {name,bytes:reread.length,sha256:expected};
  }
  const storage={
    resolveReadOnlyInput(name) {
      assert.equal(path.basename(name),name);
      if (name==='manifest-scienza.json') {
        manifestPath=path.join(kit,name);
        return manifestPath;
      }
      return path.join(kit,'ingressi',name);
    },
    beginExclusive() {fs.mkdirSync(folder);},
    stageExclusive(name,bytes,expected) {
      const value=stage(name,bytes,expected);
      if (fault==='readback') value.sha256='0'.repeat(64);
      return value;
    },
    sealExclusive(name,bytes,expected) {
      assert.equal(retained.resources.length,0);
      const info=stage(name,bytes,expected);
      counts.sealed++;
      return info;
    }
  };
  const io=context.createIgapsPjsrAdapter(storage,retained,15);
  return {run:()=>context.runIgapsBilinearNumericalBody({consumed:false},io,context.bkl046BilinearSampleControl),
          io, folder, retained, counts};
}
const good=fixture('uscite-adattatore');
assert.equal(good.run().stagedImages,2660);
assert.deepEqual(good.counts,{fileOpened:533,fileClosed:533,imageCreated:3192,imageFreed:3192,sealed:1});
assert.equal(good.retained.resources.length,0);
const failures={
  short:'IGAPS_PJSR_INPUT_SHORT_OR_CHANGED',
  digest:'IGAPS_PJSR_INPUT_HASH',
  close:'IGAPS_PJSR_FILE_RETAINED',
  'read-close':'IGAPS_PJSR_FILE_RETAINED',
  readback:'IGAPS_PJSR_STAGE_READBACK',
  free:'IGAPS_RESOURCE_RELEASE_FAILED'
};
for (const [fault,code] of Object.entries(failures)) {
  const sample=fixture(fault,fault);
  assert.throws(sample.run,new RegExp(code));
  assert.equal(sample.counts.sealed,0);
  assert.equal(fs.existsSync(path.join(sample.folder,'uscite.json')),false);
  const pending=sample.retained.resources;
  assert.equal(pending.length,['close','read-close','free'].includes(fault) ? 1:0);
  if (fault==='read-close') {
    const error=sample.retained.failures[0];
    assert.equal(error.primary.message,'MOCK_READ');
    assert.equal(error.closeError.message,'MOCK_CLOSE');
    assert.equal(error.entry,pending[0]);
  }
}
const summary={adapterSha256:sha(adapterBytes),inputManifestSha256:digest,success:good.counts,
               negatives:failures,actualNativeExecution:false,coordinatorAdmissionRequested:false};
fs.writeFileSync(path.join(work,'riscontro-adattatore.json'),JSON.stringify(summary,null,2)+'\n',{flag:'wx'});
