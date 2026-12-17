'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {openCandidate} = require('./candidate_entry.cjs');

const [previous,lab,python,kit] = process.argv.slice(2);
const root = fs.realpathSync.native(__dirname);
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const trusted = JSON.parse(fs.readFileSync(previous));
const operation='BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001';
const manifest='d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f';
const offline = new Set(['collaudo_canale.cjs','fixture_parent.py','congela.cjs','archivia.py','pubblica.py']);
const members = fs.readdirSync(root).filter(name => /\.(cjs|py|js|ps1)$/.test(name) && !offline.has(name));
const subject = {scope:'BKL046_IGAPS_APERTURE_VM_LAUNCHER',operation,inputManifestSha256:manifest,
  commonR4ManifestSha256:'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150',
  windowProfile:trusted.windowProfile,
  memberSha256:Object.fromEntries(members.map(name=>[name,sha(fs.readFileSync(path.join(root,name)))]))};
const raw = Buffer.from(JSON.stringify(subject,null,2)+'\n');
const subjectSha256 = sha(raw);
fs.writeFileSync(path.join(root,'launcher-subject.json'),raw,{flag:'wx'});
assert.throws(()=>openCandidate(root,'0'.repeat(64)),/IGAPS_CANDIDATE_HASH/);
const candidate=openCandidate(root,subjectSha256);
assert.equal(Object.keys(candidate.source.modules).length,members.length);
assert.equal(typeof candidate.load('run_science.cjs').runScience,'function');
const layout = {root:path.join(lab,'results'),dispatchRoot:path.join(lab,'dispatch'),kit,moduleDir:root,
  trustFile:path.join(lab,'absent-trust.json'),trustSha256:'a'.repeat(64),
  nodeExecutable:fs.realpathSync.native(process.execPath),nodeSha256:sha(fs.readFileSync(process.execPath)),
  pythonExecutable:fs.realpathSync.native(python),pythonSha256:sha(fs.readFileSync(python))};
fs.mkdirSync(layout.root);
fs.mkdirSync(layout.dispatchRoot);
const grant={status:'ADMITTED',operation,requestId:crypto.randomUUID(),reservation:crypto.randomUUID(),
  subjectSha256,bindingSha256:'b'.repeat(64),inputManifestSha256:manifest,
  witness:{originalParent:{pid:1234,creationFiletime:'134400000010000001'}}};
const {stageStartup}=candidate.load('startup_deployment.cjs');
const staged=stageStartup({source:candidate.source,layout,grant});
const descriptor=JSON.parse(fs.readFileSync(path.join(staged.runDir,'bridge-descriptor.json')));
assert.equal(descriptor.policy.expected.pid,grant.witness.originalParent.pid);
assert.equal(descriptor.policy.expected.creationFiletime,grant.witness.originalParent.creationFiletime);
assert.equal(descriptor.policy.expected.operation,operation);
assert.equal(descriptor.policy.expected.inputManifestSha256,manifest);
assert.equal(descriptor.policy.expected.reservation,grant.reservation);
assert.equal(sha(fs.readFileSync(path.join(staged.runDir,'startup-intent.json'))),staged.intentSha256);
const report={subjectSha256,verifiedMembers:members.length,canonicalR4PackageReadOnly:true,
  stagedFixtureOnly:true,canonicalAdmissionRequested:false,pixInsightStarted:false};
fs.writeFileSync(path.join(root,'soggetto-verificato.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report));
