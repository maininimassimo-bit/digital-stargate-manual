'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const path=require('node:path');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const hex=/^[a-f0-9]{64}$/;
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const nativeModules=['aperture_stream.js','aperture_kernel.js','aperture_bootstrap.js'];
const bridgeModules=['bootstrap_entry.cjs','ticket.cjs','aperture_r4.cjs','aperture_endpoint.cjs',
                     'lease_channel.cjs','aperture_store.cjs','startup_ticket.cjs'];
const pythonModules=['lease_server.py','lease_witness.py','collect_guardian_binding.py','guardian_binding.py'];
const operation='BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001';
const inputPin='d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f';
const json=JSON.stringify;

function render({subjectBytes,subjectSha256,modules,binding,layout}) {
  assert(Buffer.isBuffer(subjectBytes)&&hex.test(subjectSha256)&&sha(subjectBytes)===subjectSha256,
    'IGAPS_RENDER_SUBJECT_PIN');
  const subject=JSON.parse(subjectBytes);
  assert(subject.scope==='BKL046_IGAPS_APERTURE_VM_LAUNCHER'&&
    subject.operation===operation&&subject.inputManifestSha256===inputPin,'IGAPS_RENDER_SUBJECT_SCOPE');
  assert(binding.subjectSha256===subjectSha256&&uuid.test(binding.requestId)&&uuid.test(binding.reservation)&&
    hex.test(binding.admissionBindingSha256)&&binding.operation===operation&&binding.inputManifestSha256===inputPin&&
    Number.isSafeInteger(binding.pid)&&binding.pid>0&&/^[1-9][0-9]{14,19}$/.test(binding.creationFiletime),'IGAPS_RENDER_COORDINATION_BINDING');
  const {root,kit,dispatchRoot,runDir,moduleDir,trustFile,trustSha256,nodeExecutable,nodeSha256,pythonExecutable,pythonSha256}=layout;
  assert([root,kit,dispatchRoot,runDir,moduleDir,trustFile,nodeExecutable,pythonExecutable].every(p=>
    typeof p==='string'&&path.isAbsolute(p)&&path.normalize(p)===p)&&hex.test(trustSha256)&&hex.test(nodeSha256)&&hex.test(pythonSha256),
    'IGAPS_RENDER_PATHS_OR_PINS');
  assert(root!==dispatchRoot,'IGAPS_RENDER_SHARED_ROOT');
  const rel=path.relative(dispatchRoot,runDir);
  assert(rel&&rel===binding.requestId,'IGAPS_RENDER_REQUEST_DIRECTORY');
  const pins={};
  for (const name of [...nativeModules,...bridgeModules,...pythonModules]) {
    const raw=modules[name];
    assert(Buffer.isBuffer(raw)&&raw.length>0&&raw.length<=131072&&
      hex.test(subject.memberSha256[name])&&sha(raw)===subject.memberSha256[name],'IGAPS_RENDER_MEMBER_PIN:'+name);
    pins[name]=subject.memberSha256[name];
  }
  const expected=Object.fromEntries(['requestId','reservation','subjectSha256','admissionBindingSha256','operation','inputManifestSha256','pid','creationFiletime']
    .map(k=>[k,binding[k]]));
  const descriptor={schema:'BKL046_IGAPS_GENERATED_DESCRIPTOR_V1',
    policy:{trustFile,trustSha256,ticketFile:path.join(runDir,'ticket.json'),
      claimDirectory:path.join(runDir,'claims'),expected:{...expected,root,kit,pythonExecutable}},
    moduleDir,bridgePins:Object.fromEntries(bridgeModules.map(name=>[name,pins[name]])),
    pythonPins:Object.fromEntries(pythonModules.map(name=>[name,pins[name]])),
    runtime:{nodeExecutable,nodeSha256,pythonExecutable,pythonSha256}};
  const descriptorBytes=Buffer.from(json(descriptor));
  const descriptorSha=sha(descriptorBytes);
  const descriptorPath=path.join(runDir,'bridge-descriptor.json');
  const entryPath=path.join(runDir,'bridge-entry.cjs');

  const entryBytes=Buffer.from(`'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const {compileFunction}=require('node:vm');
const digest=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const file=${json(descriptorPath)};
function openExact(name,size,pin){
  assert(fs.realpathSync.native(name)===path.normalize(name),'IGAPS_ENTRY_PATH');
  const before=fs.lstatSync(name,{bigint:true});
  assert(before.isFile()&&!before.isSymbolicLink()&&before.nlink===1n&&before.size>0n&&before.size<=BigInt(size),
    'IGAPS_ENTRY_FILE');
  const fd=fs.openSync(name,'r');
  try {
    const same=info=>['dev','ino','size','mtimeNs','ctimeNs'].every(k=>info[k]===before[k]);
    assert(same(fs.fstatSync(fd,{bigint:true})),'IGAPS_ENTRY_MOVED');
    const raw=fs.readFileSync(fd);
    assert(digest(raw)===pin&&same(fs.fstatSync(fd,{bigint:true}))&&same(fs.lstatSync(name,{bigint:true})),
      'IGAPS_ENTRY_PIN');
    return raw;
  } finally {fs.closeSync(fd);}
}
async function main(){
  assert(process.argv[2]===file&&process.argv.length===3,'IGAPS_ENTRY_DESCRIPTOR_PATH');
  const descriptor=JSON.parse(openExact(file,16384,'${descriptorSha}'));
  assert(descriptor.schema==='BKL046_IGAPS_GENERATED_DESCRIPTOR_V1','IGAPS_ENTRY_DESCRIPTOR_SCHEMA');
  assert.equal(fs.realpathSync.native(process.execPath),fs.realpathSync.native(descriptor.runtime.nodeExecutable),
    'IGAPS_ENTRY_NODE_PATH');
  openExact(descriptor.runtime.nodeExecutable,256*1024*1024,descriptor.runtime.nodeSha256);
  openExact(descriptor.runtime.pythonExecutable,16*1024*1024,descriptor.runtime.pythonSha256);
  for(const [name,pin] of Object.entries(descriptor.pythonPins)){
    assert(/^[a-z_]+[.]py$/.test(name),'IGAPS_ENTRY_PYTHON_NAME');
    openExact(path.join(descriptor.moduleDir,name),131072,pin);
  }
  const modules=new Map();
  for(const [name,pin] of Object.entries(descriptor.bridgePins)){
    assert(/^[a-z_]+[.]cjs$/.test(name),'IGAPS_ENTRY_MODULE_NAME');
    const full=path.join(descriptor.moduleDir,name);
    modules.set(name,{source:openExact(full,131072,pin),full});
  }
  const cache=new Map();
  function load(name){
    if(cache.has(name)) return cache.get(name).exports;
    assert(modules.has(name),'IGAPS_ENTRY_IMPORT');
    const {source,full}=modules.get(name);
    const local={exports:{}};
    cache.set(name,local);
    const loader=compileFunction(source.toString('utf8'),
      ['require','module','exports','__filename','__dirname'],{filename:full});
    loader(spec=>{
      if(spec==='node:worker_threads'&&name==='lease_channel.cjs'){
        const worker=require(spec);
        return {...worker,Worker:class extends worker.Worker{
          constructor(file,options){
            assert(file===full,'IGAPS_ENTRY_WORKER_SCOPE');
            super(source.toString('utf8'),{...options,eval:true});
          }
        }};
      }
      if(spec.startsWith('node:')) return require(spec);
      assert(spec.startsWith('./'),'IGAPS_ENTRY_IMPORT');
      return load(spec.slice(2));
    },local,local.exports,full,descriptor.moduleDir);
    return local.exports;
  }
  await load('startup_ticket.cjs').waitForTicket(descriptor.policy.ticketFile);
  await load('bootstrap_entry.cjs').enter({
    policy:descriptor.policy,input:process.stdin,output:process.stdout
  });
}
main().catch(error=>{console.error(error.message);process.exitCode=1;});
`);
  const entrySha=sha(entryBytes);
  const scriptTail=`
(function(){
   if(CoreApplication.versionBuild!==1719||ImageWindow.windows.length!==0)
      throw Error("IGAPS_SCRIPT_BUILD_OR_OPEN_IMAGES");
   if(globalThis.BKL046_IGAPS_APERTURE_RUNTIME!==undefined)
      throw Error("IGAPS_SCRIPT_ALREADY_ATTEMPTED");
   function pin(file){
      return String(new CryptographicHash(256).hash(File.readFile(file)).toHex()).toLowerCase();
   }
   if(pin(${json(descriptorPath)})!=="${descriptorSha}"||pin(${json(entryPath)})!=="${entrySha}")
      throw Error("IGAPS_SCRIPT_DEPLOYMENT_PIN");
   var retained={resources:[],processes:[],failures:[]};
   globalThis.BKL046_IGAPS_APERTURE_RUNTIME=retained;
   var line=runIgapsApertureBootstrap({
      used:false,nodeExecutable:${json(nodeExecutable)},bootstrapEntry:${json(entryPath)},
      generatedDescriptor:${json(descriptorPath)},binding:${json(expected)}
   },retained);
   console.writeln(line);
   console.flush();
})();
`;
  const scriptBytes=Buffer.from('#engine v8-private\n'+nativeModules.map(name=>modules[name].toString('utf8'))
    .join('\n')+'\n'+scriptTail);
  assert(scriptBytes.length<=131072&&descriptorBytes.length<=16384&&entryBytes.length<=32768,'IGAPS_RENDER_OUTPUT_BUDGET');
  return {descriptorBytes,entryBytes,scriptBytes,descriptorSha256:descriptorSha,
    entrySha256:entrySha,scriptSha256:sha(scriptBytes)};
}
module.exports={render};
