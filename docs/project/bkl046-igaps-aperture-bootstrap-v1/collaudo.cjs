'use strict';

const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {render} = require('./source_factory.cjs');
const {verify} = require('./ticket.cjs');
const {createApertureCustody} = require('./aperture_store.cjs');

const [inputRoot, labArg, pythonArg] = process.argv.slice(2);
const lab = fs.realpathSync.native(fs.mkdirSync(labArg) || labArg);
const python = fs.realpathSync.native(pythonArg);
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const bytes = value => Buffer.from(JSON.stringify(value));
const operation = 'BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001';
const inputManifestSha256 = 'd1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f';
const modules = Object.fromEntries(fs.readdirSync(__dirname)
  .filter(name => /\.(cjs|js|py)$/.test(name) && !['source_factory.cjs','collaudo.cjs','archivia.py','pubblica.py'].includes(name))
  .map(name => [name, fs.readFileSync(path.join(__dirname, name))]));
const subjectBytes = bytes({scope:'BKL046_IGAPS_APERTURE_VM_LAUNCHER', operation, inputManifestSha256,
  memberSha256:Object.fromEntries(Object.entries(modules).map(([name, raw]) => [name, sha(raw)]))});
const binding = Object.freeze({operation, inputManifestSha256,
  requestId:crypto.randomUUID(), reservation:crypto.randomUUID(), subjectSha256:sha(subjectBytes),
  admissionBindingSha256:'b'.repeat(64), pid:4512, creationFiletime:'134400000010000001'});
const {privateKey, publicKey} = crypto.generateKeyPairSync('ed25519');
const trustFile = path.join(lab,'trust.json');
const trust = bytes({schema:'BKL046_IGAPS_BOOTSTRAP_ROLE_TRUST_V1', subjectSha256:binding.subjectSha256,
  supervisorPublic:publicKey.export({format:'der',type:'spki'}).toString('base64')});
fs.writeFileSync(trustFile,trust);
const dispatchRoot = path.join(lab,'dispatch');
const runDir = path.join(dispatchRoot,binding.requestId);
const moduleDir = path.join(lab,'modules');
const root = path.join(lab,'results');
for (const folder of [runDir,moduleDir,root]) fs.mkdirSync(folder,{recursive:true});
for (const [name, raw] of Object.entries(modules)) fs.writeFileSync(path.join(moduleDir,name),raw);
const layout = {root,kit:inputRoot,dispatchRoot,runDir,moduleDir,trustFile,trustSha256:sha(trust),
  nodeExecutable:fs.realpathSync.native(process.execPath),pythonExecutable:python,
  nodeSha256:sha(fs.readFileSync(process.execPath)),pythonSha256:sha(fs.readFileSync(python))};
const generated = render({subjectBytes,subjectSha256:binding.subjectSha256,modules,binding,layout});
const descriptorPath = path.join(runDir,'bridge-descriptor.json');
const entryPath = path.join(runDir,'bridge-entry.cjs');
fs.writeFileSync(descriptorPath,generated.descriptorBytes);
fs.writeFileSync(entryPath,generated.entryBytes);
const startup = JSON.parse(generated.descriptorBytes).policy;
const launchContext = {root,kit:inputRoot,config:{exe:python,binding:{...binding,
  nativePeer:{pid:5530,creationFiletime:'134400000010000002'}}}};
const now = Date.now();
const body = {schema:'BKL046_IGAPS_BOOTSTRAP_TICKET_V1',operation,ticketId:crypto.randomUUID(),
  issuedMs:now-100, expiresMs:now+45000,launchContext};
function writeTicket(body) {
  const signature = crypto.sign(null,bytes(body),privateKey).toString('base64');
  fs.writeFileSync(startup.ticketFile,bytes({body,signature}));
}
writeTicket(body);
const ticket = () => verify({...startup, now, parentPid:5530});
assert.deepEqual(ticket().context,launchContext);
for (const [key, value] of Object.entries({pid:4513,creationFiletime:'134400000010000004',
  operation:'other', inputManifestSha256:'c'.repeat(64),subjectSha256:'d'.repeat(64)})) {
  writeTicket({...body,launchContext:{...launchContext,config:{...launchContext.config,
    binding:{...launchContext.config.binding,[key]:value}}}});
  assert.throws(ticket,/IGAPS_BOOTSTRAP_BINDING/);
}
writeTicket({...body,issuedMs:now-2000,expiresMs:now-1000});
assert.throws(ticket,/IGAPS_BOOTSTRAP_EXPIRED_OR_FUTURE/);
assert.throws(() => render({subjectBytes,subjectSha256:binding.subjectSha256,
  modules:{...modules,'aperture_kernel.js':Buffer.from('altered')},binding,layout}),/IGAPS_RENDER_MEMBER_PIN/);

// Run the generated bridge in a separate process. Corruption must stop it before ticket handoff.
for (const member of ['ticket.cjs','lease_server.py']) {
  const file = path.join(moduleDir,member);
  fs.appendFileSync(file,' ');
  const child = spawnSync(layout.nodeExecutable,[entryPath,descriptorPath],{encoding:'utf8',timeout:15000});
  assert.ifError(child.error);
  assert.equal(child.status,1);
  assert.match(child.stderr,/IGAPS_ENTRY_PIN/);
  fs.writeFileSync(file,modules[member]);
}

const source = generated.scriptBytes.toString('utf8').replace(/^#engine v8-private\n/,'');
const messages = [];
let starts = 0;
const answer = createApertureCustody({inputRoot,outputRoot:root,binding,verifyCurrent:()=>binding});
class BridgeFixture {
  start(exe,args) {
    assert.equal(exe,layout.nodeExecutable);
    assert.deepEqual(Array.from(args),[entryPath,descriptorPath]);
    starts++;
    this.isRunning = true;
    this.parts = [];
  }
  waitForStarted() { return this.isRunning; }
  set stdin(frame) {
    assert.equal(this.parts.length,0);
    assert(frame.endsWith('\n'));
    const reply = answer(frame.slice(0,-1))+'\n';
    this.parts = [reply.slice(0,7),reply.slice(7)];
  }
  get stdout() { return this.parts.shift(); }
  waitForDataAvailable() { return this.parts.length>0; }
  closeStandardInput() { assert.equal(messages.length,0); }
  waitForFinished() { this.isRunning=false; this.exitCode=0; this.exitStatus=0; return true; }
}
const context = {
  CoreApplication:{versionBuild:1719},ImageWindow:{windows:[]},
  File:{readFile:fs.readFileSync}, CryptographicHash:class { hash(raw) { return {toHex:()=>sha(raw)}; } },
  ExternalProcess:BridgeFixture, ProcessExitStatus:{Normal:0},
  console:{writeln:line=>messages.push(line), flush() {}}
};
fs.appendFileSync(descriptorPath,' ');
assert.throws(() => vm.runInNewContext(source,context),/IGAPS_SCRIPT_DEPLOYMENT_PIN/);
assert.equal(starts,0);
fs.writeFileSync(descriptorPath,generated.descriptorBytes);
vm.runInNewContext(source,context);
const run = path.join(root,binding.requestId);
const seal = fs.readFileSync(path.join(run,'aperture-seal.json'));
assert.equal(messages.length,1);
assert.equal(messages[0],['DSG_BKL046_IGAPS_APERTURE_TERMINAL_V1',binding.requestId,
  binding.reservation,binding.subjectSha256,binding.admissionBindingSha256,sha(seal)].join(' '));
assert.equal(context.BKL046_IGAPS_APERTURE_RUNTIME.processes.length,0);
assert.throws(() => vm.runInNewContext(source,context),/IGAPS_SCRIPT_ALREADY_ATTEMPTED/);
assert.equal(starts,1);
const expected = new Map(fs.readFileSync(path.join(inputRoot,'risultati.ndjson'),'utf8').trim().split(/\r?\n/)
  .map(line => [JSON.parse(line).id,Buffer.from(line+'\n')]));
const record = JSON.parse(seal);
assert.equal(record.cases.length,562);
assert.equal(new Set(record.cases.map(item=>item.id)).size,expected.size);
assert.equal(record.releaseAuthorized,false);
for (const item of record.cases) {
  const got = fs.readFileSync(path.join(run,item.id+'.json'));
  assert(got.equals(expected.get(item.id)));
  assert.equal(sha(got),item.sha256);
}

for (const [name, exited, code, status] of [['timeout',false,0,0],['nonzero',true,1,0],['crash',true,0,1]]) {
  const retained = {processes:[],failures:[]};
  const handle = {
    start() { this.isRunning=true; }, waitForStarted:()=>true, closeStandardInput() {},
    waitForFinished() { this.isRunning=!exited; this.exitCode=code; this.exitStatus=status; return exited; }
  };
  const failure = {bootstrap:{used:false,binding}, retained, ExternalProcess:function(){return handle;},
    ProcessExitStatus:{Normal:0},openIgapsApertureStream:()=>({}),
    runBkl046ApertureBankV1:()=>({caseCount:562,sha256:sha(seal)})};
  assert.throws(() => vm.runInNewContext(modules['aperture_bootstrap.js'].toString()+
    '\nrunIgapsApertureBootstrap(bootstrap,retained)',failure),/IGAPS_APERTURE_BRIDGE_RETAINED/,name);
  assert.equal(retained.processes[0],handle,name);
  assert.equal(retained.failures.length,1,name);
}
const report = {verifiedCases:record.cases.length,fluxesCompared:1124,byteEqualOfflineOracle:true,
  fixtureSubjectSha256:binding.subjectSha256,emulatedExternalProcess:true,canonicalAdmissionRequested:false,
  pixInsightStarted:false,releaseAuthorized:false,
  negatives:['alteredRenderModule','alteredDescriptor','alteredNodeModule','alteredPythonModule',
    'wrongParentPid','wrongParentCreationTime','wrongOperation','wrongInputPin','wrongSubject','expiredTicket',
    'repeatLaunch','uncertainBridgeExit','nonzeroBridgeExit','crashedBridge']};
fs.writeFileSync(path.join(lab,'riepilogo.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report,null,2));
