const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const [root, kit, primitive, work] = process.argv.slice(2);
const digest = raw => crypto.createHash('sha256').update(raw).digest('hex');
const primitiveBytes = fs.readFileSync(primitive);
assert.equal(digest(primitiveBytes), '92b3e1a56d9835a182671253cc0001107363fa034c6f50807e0465955a2b8f53');
const body = fs.readFileSync(path.join(root,'corpo.js'));
const sandbox = vm.createContext({});
vm.runInContext(primitiveBytes.toString(),sandbox);
vm.runInContext(body.toString(),sandbox);
const run = sandbox.runIgapsBilinearNumericalBody;
const control = sandbox.bkl046BilinearSampleControl;

function image(samples = new Float32Array(4096)) {
  return {
    samples, interpolation: 5, width: 64, height: 64, numberOfChannels: 1,
    interpolate(x,y,channel) {
      if (channel !== 0 || this.interpolation !== 1) throw new Error('MOCK_PIXEL_CALL');
      const i=Math.floor(x), j=Math.floor(y), dx=x-i, dy=y-j;
      const index=j*64+i;
      return (1-dx)*(1-dy)*samples[index]+dx*(1-dy)*samples[index+1]
        +(1-dx)*dy*samples[index+64]+dx*dy*samples[index+65];
    },
    setSample(v,x,y,channel) {
      if (channel !== 0) throw new Error('MOCK_PIXEL_CALL');
      samples[y*64+x]=v;
    }
  };
}

function fixture(name, failure) {
  const folder=path.join(work,name);
  const live=new Set();
  const ledger={published:0, retained:0, opened:0, released:0, stages:0};
  let retained;
  const track = resource => {
    ledger.opened++;
    live.add(resource);
    return resource;
  };
  const io={
    readManifest(expected) {
      const raw=fs.readFileSync(path.join(kit,'manifest-scienza.json'));
      assert.equal(digest(raw), expected);
      return {value:JSON.parse(raw),sha256:failure === 'manifest' ? '0'.repeat(64) : digest(raw)};
    },
    begin() { fs.mkdirSync(folder); if (failure === 'begin') throw Error('MOCK_BEGIN'); },
    openVerifiedInput(input) {
      assert.equal(path.basename(input.name),input.name);
      const raw=fs.readFileSync(path.join(kit,'ingressi',input.name));
      assert.equal(raw.length,input.bytes);
      assert.equal(digest(raw),input.sha256);
      const values=Float32Array.from({length:4096},(_,i)=>raw.readFloatLE(i*4));
      const original=image(values);
      original.isSource=true;
      return track(original);
    },
    newTarget() { return track(image()); },
    release(im) {
      assert.equal(im.interpolation,5);
      assert(live.has(im));
      if (failure === 'release' && ledger.released === 0 && ledger.opened === 2 && ledger.stages === 1 && !im.isSource)
        throw Error('MOCK_RELEASE');
      live.delete(im);
      ledger.released++;
    },
    stageInterior(name,im) {
      if (failure === 'stage') throw Error('MOCK_STAGE');
      assert(live.has(im));
      const raw=Buffer.alloc(15376);
      let p=0;
      for (let y=1; y<63; y++)
        for (let x=1; x<63; x++) {
          raw.writeFloatLE(im.samples[y*64+x],p);
          p+=4;
        }
      fs.writeFileSync(path.join(folder,name),raw,{flag:'wx'});
      ledger.stages++;
      return {name,bytes:raw.length,sha256:digest(raw)};
    },
    sealNumericalInventory(inventory) {
      assert.equal(live.size,0);
      assert.equal(ledger.stages,2660);
      fs.writeFileSync(path.join(folder,'uscite.json'),JSON.stringify(inventory),{flag:'wx'});
      ledger.published++;
    },
    retainFailure(error) {
      retained=error;
      ledger.retained++;
    }
  };
  return {io,ledger,live,folder,retained:()=>retained};
}

const good = fixture('uscite-node');
const context = {consumed:false};
assert.equal(run(context,good.io,control).stagedImages,2660);
assert.deepEqual(good.ledger,{published:1,retained:0,opened:3192,released:3192,stages:2660});
assert.throws(()=>run(context,good.io,control),/IGAPS_CONTEXT_INVALID/);
const negatives={reuse:'IGAPS_CONTEXT_INVALID'};
for (const fault of ['manifest','begin','sample','stage','release']) {
  const f=fixture(fault,fault);
  const expected={manifest:'IGAPS_SOURCE_MANIFEST_HASH',begin:'MOCK_BEGIN',sample:'IGAPS_SAMPLE_COUNT',
                  stage:'MOCK_STAGE',release:'IGAPS_RESOURCE_RELEASE_FAILED'}[fault];
  assert.throws(()=>run({consumed:false},f.io,fault==='sample' ? ()=>3843 : control),new RegExp(expected));
  assert.equal(f.ledger.published,0);
  assert.equal(fs.existsSync(path.join(f.folder,'uscite.json')),false);
  assert.equal(f.ledger.retained,fault==='manifest' ? 0 : 1);
  if (fault==='release') {
    assert.equal(f.retained().releaseError.message,'MOCK_RELEASE');
    assert(f.live.has(f.retained().resource));
    assert.equal(f.live.size,1);
  } else {
    assert.equal(f.live.size,0);
  }
  negatives[fault]=expected;
}
const report={bodySha256:digest(body),primitiveSha256:digest(primitiveBytes),
  expectedImages:2660,resourcesOpened:good.ledger.opened,resourcesReleased:good.ledger.released,
  negativeControls:negatives,nativeExecuted:false,coordinatorAdmissionRequested:false};
fs.writeFileSync(path.join(work,'riscontro-node.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
