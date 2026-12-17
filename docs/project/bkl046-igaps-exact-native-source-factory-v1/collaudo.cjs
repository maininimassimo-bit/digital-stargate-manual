'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {spawnSync}=require('node:child_process');
const {render}=require('./source_factory.cjs');
const [home,kit,...roots]=process.argv.slice(2);
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const root=path.join(home,'requests'),moduleDir=path.join(home,'modules');
for(const folder of [root,moduleDir])fs.mkdirSync(folder);
const requestId='10000000-1000-4000-9000-000000000001';
const reservation='20000000-2000-4000-9000-000000000001';
const runDir=path.join(root,requestId);
fs.mkdirSync(runDir);
const names=[
 ['storage_external_process.js',0],['adattatore.js',1],['controllo-bilineare.js',2],['corpo.js',3],
 ['bootstrap.js',4],['native_terminal.js',5],['bootstrap_entry.cjs',4],['ticket.cjs',4],
 ['endpoint.cjs',6],['storage_wire.cjs',0],['lease_channel.cjs',6],['storage.cjs',7]
];
const modules=Object.fromEntries(names.map(([name,folder])=>[name,fs.readFileSync(path.join(roots[folder],name))]));
const subject={scope:'BKL046_IGAPS_COMPLETE_VM_LAUNCHER',operation:'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001',
  memberSha256:Object.fromEntries(Object.entries(modules).map(([k,v])=>[k,sha(v)]))};
const subjectBytes=Buffer.from(JSON.stringify(subject));
const subjectSha256=sha(subjectBytes);
const binding={requestId,reservation,subjectSha256,admissionBindingSha256:'b'.repeat(64)};
const nodeExecutable=fs.realpathSync.native(process.execPath);
const layout={root,kit,runDir,moduleDir,trustFile:path.join(home,'trust.json'),trustSha256:'1'.repeat(64),
              nodeExecutable,nodeSha256:sha(fs.readFileSync(nodeExecutable))};
const args={subjectBytes,subjectSha256,modules,binding,layout};
const rendered=render(args);
assert.deepEqual(render(args),rendered);
const descriptor=path.join(runDir,'bridge-descriptor.json'),entry=path.join(runDir,'bridge-entry.cjs');
fs.writeFileSync(descriptor,rendered.descriptorBytes,{flag:'wx'});
fs.writeFileSync(entry,rendered.entryBytes,{flag:'wx'});
fs.writeFileSync(path.join(runDir,'native.js'),rendered.scriptBytes,{flag:'wx'});
for (const [name,raw] of Object.entries(modules))
  if(name.endsWith('.cjs')) fs.writeFileSync(path.join(moduleDir,name),raw,{flag:'wx'});
const negatives={};
function reject(name,pattern,func){
  assert.throws(func,new RegExp(pattern));
  negatives[name]=pattern;
}
reject('foreignBinding','IGAPS_RENDER_COORDINATION_BINDING',()=>render({...args,binding:{...binding,subjectSha256:'0'.repeat(64)}}));
reject('wrongRoot','IGAPS_RENDER_REQUEST_DIRECTORY',()=>render({...args,layout:{...layout,runDir:home}}));
reject('changedModule','IGAPS_RENDER_MEMBER_PIN',()=>render({...args,modules:{...modules,'adattatore.js':Buffer.from('changed')}}));
const script=rendered.scriptBytes.toString().replace(/^#engine v8-private\n/,'');
const compiled=new vm.Script(script);
function pjsr(fault) {
  const vmContext=vm.createContext({
    CoreApplication:{versionBuild:fault==='build'?1718:1719},
    ImageWindow:{windows:fault==='images'?[{}]:[]},
    File:{readFile(file){return fault==='pin'?Buffer.from('changed'):fs.readFileSync(file);}},
    CryptographicHash:class{hash(raw){return {toHex:()=>sha(raw)};}},
    ExternalProcess:class {start(exe,argv) {
      assert.equal(exe,nodeExecutable);
      assert.deepEqual(JSON.parse(JSON.stringify(argv)),[entry,descriptor]);
      throw Error('TEST_NATIVE_START_REACHED');
    }}
  });
  if (fault==='reused') vmContext.BKL046_IGAPS_NATIVE_RUNTIME={};
  return ()=>compiled.runInContext(vmContext);
}
reject('wrongBuild','IGAPS_SCRIPT_BUILD_OR_OPEN_IMAGES',pjsr('build'));
reject('openImages','IGAPS_SCRIPT_BUILD_OR_OPEN_IMAGES',pjsr('images'));
reject('changedGeneratedFile','IGAPS_SCRIPT_DEPLOYMENT_PIN',pjsr('pin'));
reject('reusedEngine','IGAPS_SCRIPT_ALREADY_ATTEMPTED',pjsr('reused'));
assert.throws(pjsr('positive'),error=>error.primary?.message==='TEST_NATIVE_START_REACHED');
function nodeRefusal(name,argv,pattern) {
  const result=spawnSync(nodeExecutable,[entry,argv],{encoding:'utf8',windowsHide:true});
  assert.equal(result.status,1);
  assert.match(result.stderr,new RegExp(pattern));
  negatives[name]=pattern;
}
nodeRefusal('otherDescriptor',path.join(home,'foreign.json'),'IGAPS_ENTRY_DESCRIPTOR_PATH');
const tampered=path.join(moduleDir,'ticket.cjs');
fs.appendFileSync(tampered,'\n');
nodeRefusal('modifiedBridgeModule',descriptor,'IGAPS_ENTRY_PIN');
fs.writeFileSync(tampered,modules['ticket.cjs']);
nodeRefusal('missingTrust',descriptor,'ENOENT');
fs.writeFileSync(path.join(home,'riepilogo.json'),JSON.stringify({
  sourceReplayByteIdentical:true,pjsrOptionsReachCheckedBridge:true,
  installedNodeBinaryPinVerified:true,negativeControls:negatives,nativeExecution:false,
  actualNativeAdmissionRequested:false
},null,2)+'\n',{flag:'wx'});
