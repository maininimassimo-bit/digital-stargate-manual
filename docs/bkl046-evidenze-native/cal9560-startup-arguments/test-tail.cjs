
const vm=require('node:vm');
const component=process.argv[2];
const temp=process.argv[3];
const raw=fs.readFileSync(path.join(component,'source_factory.cjs'));
assert.equal(sha(raw),'103e39a1b22e10ace69d2c511d15d061500dfad5902619ae58741a56d13b138d');
const renderer={exports:{}};
vm.compileFunction(raw.toString('utf8'),['require','module'])(require,renderer);
const subjectBytes=fs.readFileSync(path.join(component,'subject.json'));
const subjectSha256=sha(subjectBytes);
assert.equal(subjectSha256,'d37869debdd834221c8b70a2cf89731453b80b6214aac306dffa31301f7c0e1c');
const spec=JSON.parse(subjectBytes);
const modules=Object.fromEntries(Object.keys(spec.memberSha256).map(name=>[name,fs.readFileSync(path.join(component,name))]));
const binding={operation:spec.operation,requestId:crypto.randomUUID(),reservation:crypto.randomUUID(),
  subjectSha256,admissionBindingSha256:'a'.repeat(64)};
const dispatchRoot=path.join(temp,'dispatch');
const runDir=path.join(dispatchRoot,binding.requestId);
fs.mkdirSync(runDir,{recursive:true});
const trustFile=path.join(temp,'trust.json');
fs.writeFileSync(trustFile,'{}',{flag:'wx'});
const layout={root:path.join(temp,'requests'),kit:path.join(temp,'kit'),dispatchRoot,runDir,
  moduleDir:component,trustFile,trustSha256:sha(Buffer.from('{}')),nodeExecutable:process.execPath,
  nodeSha256:sha(fs.readFileSync(process.execPath))};
const rendered=renderer.exports.render({subjectBytes,subjectSha256,modules,binding,layout});
for(const [name,bytes] of [['native.js',rendered.scriptBytes],['bridge-entry.cjs',rendered.entryBytes],
    ['bridge-descriptor.json',rendered.descriptorBytes]]) fs.writeFileSync(path.join(runDir,name),bytes,{flag:'wx'});
const argv=[pixInsight,...flags,'--run='+path.join(runDir,'native.js').replaceAll('\\','/')];
const good={argv,runDir,rendered,binding};
assert.equal(verifyLaunch(good).entrySha256,rendered.scriptSha256);
for(const bad of [
  [...argv,'--automation-mode'],
  argv.filter(x=>x!=='-n'),
  [...argv.slice(0,-1),argv.at(-1)+',foreign.js'],
  [...argv,'--force-exit']
]) assert.throws(()=>verifyLaunch({...good,argv:bad}),/CAL9560_START_ARGUMENTS/);
assert.throws(()=>verifyLaunch({...good,binding:{...binding,reservation:crypto.randomUUID()}}),/CAL9560_START_BINDING/);
const script=path.join(runDir,'native.js');
fs.appendFileSync(script,'\n');
assert.throws(()=>verifyLaunch(good),/CAL9560_START_RENDER_PIN/);
fs.writeFileSync(script,rendered.scriptBytes);
fs.writeFileSync(path.join(runDir,'ticket.ready'),'');
assert.throws(()=>verifyLaunch(good),/CAL9560_START_EARLY_TICKET_OR_CLAIM/);
console.log(JSON.stringify({exactLaunchAccepted:true,negativeCases:7,pixInsightStarted:false,nativeAdmission:false}));

