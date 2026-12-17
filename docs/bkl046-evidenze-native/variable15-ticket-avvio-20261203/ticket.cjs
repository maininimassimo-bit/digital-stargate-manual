'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');

const shell='BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001';
const hex=/^[a-f0-9]{64}$/;
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function readStable(file,maximum) {
  assert(path.isAbsolute(file),'IGAPS_BOOTSTRAP_ABSOLUTE_PATH');
  assert.equal(fs.realpathSync.native(file),path.normalize(file),'IGAPS_BOOTSTRAP_INDIRECT_PATH');
  const ref=fs.lstatSync(file,{bigint:true});
  assert(ref.isFile()&&!ref.isSymbolicLink()&&ref.nlink===1n&&ref.size>0&&
    ref.size<=BigInt(maximum),'IGAPS_BOOTSTRAP_FILE');
  const same=stat=>['dev','ino','size','mtimeNs','ctimeNs','nlink'].every(k=>ref[k]===stat[k]);
  const fd=fs.openSync(file,'r');
  try {
    assert(same(fs.fstatSync(fd,{bigint:true})),'IGAPS_BOOTSTRAP_FILE_MOVED');
    const bytes=fs.readFileSync(fd);
    assert(BigInt(bytes.length)===ref.size&&same(fs.fstatSync(fd,{bigint:true}))&&
      same(fs.lstatSync(file,{bigint:true})),'IGAPS_BOOTSTRAP_FILE_CHANGED');
    return bytes;
  } finally {
    fs.closeSync(fd);
  }
}

function canonicalBase64(text) {
  assert.equal(typeof text,'string','IGAPS_BOOTSTRAP_BASE64');
  const bytes=Buffer.from(text,'base64');
  assert.equal(bytes.toString('base64'),text,'IGAPS_BOOTSTRAP_BASE64');
  return bytes;
}

function verify({trustFile,trustSha256,ticketFile,expected,now,parentPid}) {
  assert(hex.test(trustSha256)&&uuid.test(expected.requestId)&&uuid.test(expected.reservation)&&
    hex.test(expected.subjectSha256)&&hex.test(expected.admissionBindingSha256)&&
    Number.isSafeInteger(parentPid)&&parentPid>0&&Number.isSafeInteger(now),'IGAPS_BOOTSTRAP_POLICY');
  const trustRaw=readStable(trustFile,8192);
  assert.equal(sha(trustRaw),trustSha256,'IGAPS_BOOTSTRAP_TRUST_PIN');
  const trust=JSON.parse(trustRaw);
  assert.equal(trust.schema,'BKL046_VARIABLE15_BOOTSTRAP_ROLE_TRUST_V1','IGAPS_BOOTSTRAP_TRUST_SCHEMA');
  assert.equal(trust.subjectSha256,expected.subjectSha256,'IGAPS_BOOTSTRAP_TRUST_SUBJECT');
  const raw=readStable(ticketFile,32768);
  const packet=JSON.parse(raw);
  const signer=crypto.createPublicKey({key:canonicalBase64(trust.supervisorPublic),format:'der',type:'spki'});
  assert.equal(signer.asymmetricKeyType,'ed25519','IGAPS_BOOTSTRAP_KEY_TYPE');
  assert(crypto.verify(null,Buffer.from(JSON.stringify(packet.body)),signer,
    canonicalBase64(packet.signature)),'IGAPS_BOOTSTRAP_SIGNATURE');
  const body=packet.body;
  assert(body.schema==='BKL046_VARIABLE15_BOOTSTRAP_TICKET_V1'&&body.operation===shell&&
    uuid.test(body.ticketId),'IGAPS_BOOTSTRAP_TICKET_DOMAIN');
  assert(Number.isSafeInteger(body.issuedMs)&&Number.isSafeInteger(body.expiresMs)&&
    body.issuedMs<=now&&now<body.expiresMs&&body.expiresMs-body.issuedMs<=120000,
    'IGAPS_BOOTSTRAP_EXPIRED_OR_FUTURE');
  const ctx=body.launchContext;
  const binding=ctx.config.binding;
  assert(['requestId','reservation','subjectSha256','admissionBindingSha256','inputManifestSha256','candidateManifestSha256']
    .every(k=>binding[k]===expected[k]),'IGAPS_BOOTSTRAP_BINDING');
  assert(binding.operation===shell && binding.nativePeer.pid===parentPid &&
    typeof binding.nativePeer.creationFiletime==='string'&&
    /^[1-9][0-9]{14,19}$/.test(binding.nativePeer.creationFiletime),
    'IGAPS_BOOTSTRAP_PROCESS_BINDING');
  assert(ctx.root===expected.root&&ctx.kit===expected.kit&&
    path.isAbsolute(ctx.root)&&path.isAbsolute(ctx.kit),'IGAPS_BOOTSTRAP_STORAGE_BINDING');
  assert(binding.inputManifestSha256==="1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec" && binding.candidateManifestSha256==="f1bc461590fb82acb7412450d5e923e341dbd6a503d9810860fb82bc5f69badd" && sha(readStable(path.join(ctx.kit,"manifest-candidato.json"),262144))===binding.candidateManifestSha256,"CFA_TICKET_CANDIDATE_PIN");
  return {context:ctx,ticketId:body.ticketId,ticketSha256:sha(raw)};
}

function consume(options) {
  const result=verify({...options,now:Date.now(),parentPid:process.ppid});
  const directory=options.claimDirectory;
  assert(path.isAbsolute(directory)&&fs.realpathSync.native(directory)===path.normalize(directory)&&
    fs.lstatSync(directory).isDirectory(),'IGAPS_BOOTSTRAP_CLAIM_DIRECTORY');
  const file=path.join(directory,result.ticketId+'.claim');
  const bytes=Buffer.from(JSON.stringify({ticketSha256:result.ticketSha256,
    requestId:options.expected.requestId,processId:process.ppid}));
  const fd=fs.openSync(file,'wx');
  try {
    fs.writeFileSync(fd,bytes);
    fs.fsyncSync(fd);
  } finally {
    fs.closeSync(fd);
  }
  assert(readStable(file,8192).equals(bytes),'IGAPS_BOOTSTRAP_CLAIM_READBACK');
  return result.context;
}
module.exports={verify,consume};
