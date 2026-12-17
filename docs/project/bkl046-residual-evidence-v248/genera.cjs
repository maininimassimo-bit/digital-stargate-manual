'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const digest = b => crypto.createHash('sha256').update(b).digest('hex');
const [members, temp] = process.argv.slice(2);
const {render} = require(path.join(members,'source_factory.cjs'));
const subjectBytes = fs.readFileSync(path.join(members,'launcher-subject.json'));
const subjectSha256 = digest(subjectBytes);
assert.equal(subjectSha256,'f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766');
const names=Object.keys(JSON.parse(subjectBytes).memberSha256);
const modules=Object.fromEntries(names.map(name=>[name,fs.readFileSync(path.join(members,name))]));
const nodeExecutable=fs.realpathSync.native(process.execPath);
const nodeSha256=digest(fs.readFileSync(nodeExecutable));
const requestId='fcb58f7a-6bb6-4a77-bf4f-801c22530b91';
const reservation='3205fb09-c627-4f16-b952-da1c006e7844';
const dispatchRoot=path.join(temp,'dispatch-fixture');
const fixtures={subjectBytes,subjectSha256,modules,binding:{requestId,reservation,subjectSha256,
    admissionBindingSha256:'a'.repeat(64)},
  layout:{root:path.join(temp,'numerical-fixture'),kit:path.join(temp,'kit-fixture'),
    dispatchRoot,runDir:path.join(dispatchRoot,requestId),moduleDir:members,trustFile:path.join(temp,'fixture-trust.json'),
    trustSha256:'b'.repeat(64),nodeExecutable,nodeSha256}};
const one=render(fixtures);
const two=render(fixtures);
assert.deepEqual(one,two);
const desc=JSON.parse(one.descriptorBytes);
assert.deepEqual(desc.runtime,{nodeExecutable,nodeSha256});
assert.equal(desc.policy.expected.subjectSha256,subjectSha256);
assert.equal(desc.policy.expected.requestId,requestId);
const pjsr=one.scriptBytes.toString('utf8');
assert(pjsr.startsWith('#engine v8-private\n'));
assert(pjsr.includes('CoreApplication.versionBuild!==1719'));
assert.equal(digest(one.descriptorBytes),one.descriptorSha256);
assert.equal(digest(one.entryBytes),one.entrySha256);
assert.equal(digest(one.scriptBytes),one.scriptSha256);
new vm.Script(one.entryBytes.toString('utf8'));
new vm.Script(pjsr.slice(pjsr.indexOf('\n')+1));
assert.throws(()=>render({...fixtures,modules:{...modules,'corpo.js':Buffer.concat([modules['corpo.js'],Buffer.from('\n')])}}),
  /IGAPS_RENDER_MEMBER_PIN:corpo.js/);
assert.throws(()=>render({...fixtures,binding:{...fixtures.binding,subjectSha256:'e'.repeat(64)}}),
  /IGAPS_RENDER_COORDINATION_BINDING/);
assert.throws(()=>render({...fixtures,layout:{...fixtures.layout,runDir:dispatchRoot}}),
  /IGAPS_RENDER_REQUEST_DIRECTORY/);
const numericModules=['storage_external_process.js','adattatore.js','controllo-bilineare.js','corpo.js','bootstrap.js','native_terminal.js'];
const numericBytes=numericModules.map(n=>modules[n].toString('utf8')).join('\n');
assert(pjsr.startsWith('#engine v8-private\n'+numericBytes+'\n'));
process.stdout.write(JSON.stringify({subjectSha256,nodeVersion:process.version,nodeSha256,descriptorSha256:one.descriptorSha256,
  scriptSha256:one.scriptSha256,entrySha256:one.entrySha256,syntaxOnly:true,negativeRenderChecks:3,numericModulePins:numericModules.map(n=>digest(modules[n])),
  offlineRenderDeterministic:true,nativeScriptExecuted:false,admissionRequested:false}));
