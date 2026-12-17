
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');

const pixInsight='C:\\Program Files\\PixInsight\\bin\\PixInsight.exe';
const pixInsightSha256='76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943';
const flags=['-n','--no-startup-scripts','--no-startup-check-updates','--no-focus-stealing'];
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const fields=['dev','ino','size','mtimeNs','ctimeNs','birthtimeNs','nlink'];

function readExact(file,max) {
  assert(fs.realpathSync.native(file)===file,'V15_START_PATH');
  const before=fs.lstatSync(file,{bigint:true});
  assert(before.isFile()&&!before.isSymbolicLink()&&before.nlink===1n&&before.size>0n&&before.size<=BigInt(max),
    'V15_START_FILE');
  const fd=fs.openSync(file,'r');
  const same=info=>fields.every(field=>info[field]===before[field]);
  try {
    assert(same(fs.fstatSync(fd,{bigint:true})),'V15_START_FILE_CHANGED');
    const bytes=fs.readFileSync(fd);
    assert(BigInt(bytes.length)===before.size&&same(fs.fstatSync(fd,{bigint:true}))&&
      same(fs.lstatSync(file,{bigint:true})),'V15_START_FILE_CHANGED');
    return bytes;
  } finally { fs.closeSync(fd); }
}

function verifyLaunch({argv,runDir,rendered,binding,supervisorPublic,nodeSha256}) {
  assert(typeof runDir==='string'&&path.win32.isAbsolute(runDir)&&path.win32.normalize(runDir)===runDir&&
    path.basename(runDir)===binding.requestId&&fs.realpathSync.native(runDir)===runDir,'V15_START_REQUEST_DIRECTORY');
  const native=path.join(runDir,'native.js');
  const scriptArgument=native.replaceAll('\\','/');
  assert(/^[A-Za-z]:\/[A-Za-z0-9_./ -]+$/.test(scriptArgument),'V15_START_SCRIPT_PATH');
  assert.deepEqual(argv,[pixInsight,...flags,'--run='+scriptArgument],'V15_START_ARGUMENTS');
  assert(sha(readExact(pixInsight,128*1024*1024))===pixInsightSha256,'V15_START_EXECUTABLE');
  for(const [member,expected,max] of [
    ['native.js',rendered.scriptSha256,131072],
    ['bridge-entry.cjs',rendered.entrySha256,32768],
    ['bridge-descriptor.json',rendered.descriptorSha256,16384]
  ]) assert(sha(readExact(path.join(runDir,member),max))===expected,'V15_START_RENDER_PIN:'+member);
  const descriptor=JSON.parse(rendered.descriptorBytes);
  assert(sha(rendered.descriptorBytes)===rendered.descriptorSha256&&
    descriptor.schema==='BKL046_VARIABLE15_GENERATED_DESCRIPTOR_V1'&&
    binding.operation==='BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001'&&
    binding.subjectSha256==='6bf96a2697b49cf4dc31cd0cc37f88193c061a3a68dfd99d7928a9a674decdc7'&&
    descriptor.policy.ticketFile===path.join(runDir,'ticket.json')&&
    descriptor.policy.claimDirectory===path.join(runDir,'claims')&&
    ['requestId','reservation','subjectSha256','admissionBindingSha256','candidateManifestSha256','inputManifestSha256'].every(key=>
      descriptor.policy.expected[key]===binding[key]),'V15_START_BINDING');
  assert(descriptor.runtime.nodeSha256===nodeSha256,'V15_START_NODE_BINDING');
  const trustRaw=readExact(descriptor.policy.trustFile,8192);
  const trust=JSON.parse(trustRaw);
  assert(sha(trustRaw)===descriptor.policy.trustSha256&&
    trust.schema==='BKL046_VARIABLE15_BOOTSTRAP_ROLE_TRUST_V1'&&
    trust.subjectSha256===binding.subjectSha256&&trust.supervisorPublic===supervisorPublic,
    'V15_START_SUPERVISOR_BINDING');
  for(const member of ['ticket.json','ticket.ready','claims']){
    const file=path.join(runDir,member);
    assert(fs.lstatSync(file,{throwIfNoEntry:false})===undefined,'V15_START_EARLY_TICKET_OR_CLAIM');
  }
  return {argv:argv.slice(),requestId:binding.requestId,reservation:binding.reservation,
    entrySha256:rendered.scriptSha256,executableSha256:pixInsightSha256};
}

module.exports={verifyLaunch};

