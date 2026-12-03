
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');

const operation='BKL046_VARIABLE15_CFA_PROJECTIVE_DSG_SHARED_001';
const scope=['requestId','reservation','subjectSha256','admissionBindingSha256','inputManifestSha256','candidateManifestSha256'];
const hex=/^[a-f0-9]{64}$/;
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');

function writeNew(file,bytes) {
  const fd=fs.openSync(file,'wx');
  try {
    fs.writeFileSync(fd,bytes);
    fs.fsyncSync(fd);
  } finally { fs.closeSync(fd); }
}

function createTicketIssuer({policy,launchContext,readHeld,privateKey,isOriginalAlive,deadlineMs}) {
  const config=structuredClone(policy);
  const launch=structuredClone(launchContext);
  const binding=launch.config.binding;
  const peer=binding.nativePeer;
  const run=path.dirname(config.ticketFile);
  assert(typeof readHeld==='function'&&typeof isOriginalAlive==='function'&&Number.isSafeInteger(deadlineMs),
    'CAL9560_TICKET_CALLBACKS');
  assert(path.isAbsolute(run)&&fs.realpathSync.native(run)===run&&path.basename(run)===binding.requestId&&
    config.ticketFile===path.join(run,'ticket.json')&&config.claimDirectory===path.join(run,'claims'),
    'CAL9560_TICKET_DIRECTORY');
  assert(scope.every(k=>binding[k]===config.expected[k])&&binding.operation===operation&&
    uuid.test(binding.requestId)&&uuid.test(binding.reservation)&&hex.test(binding.subjectSha256)&&
    hex.test(binding.admissionBindingSha256)&&hex.test(binding.activeSha256)&&hex.test(binding.originalSha256)&&
    peer.pid===binding.pid&&peer.creationFiletime===binding.creationFiletime&&
    Number.isSafeInteger(peer.pid)&&peer.pid>0&&typeof peer.creationFiletime==='string'&&
    /^[1-9][0-9]{14,19}$/.test(peer.creationFiletime)&&launch.root===config.expected.root&&
    launch.kit===config.expected.kit&&path.isAbsolute(launch.root)&&path.isAbsolute(launch.kit),
    'CAL9560_TICKET_BINDING');

  function verifyHeld() {
    const {active,original,released}=readHeld();
    assert(Buffer.isBuffer(active)&&Buffer.isBuffer(original)&&active.length<=4096&&original.length<=4096&&
      sha(active)===binding.activeSha256&&sha(original)===binding.originalSha256&&released===null,
      'CAL9560_TICKET_HELD_BYTES');
    const record=JSON.parse(active);
    const originalRecord=JSON.parse(original,(k,v,token)=>k==='creationFiletime'?token.source:v);
    assert(record.protocol==='DSG_PI_SERIAL_V1'&&record.milestone==='BKL-046'&&record.operation===operation&&
      record.reservation===binding.reservation&&record.coordinatorPid===binding.guardianPid&&
      originalRecord.pid===peer.pid&&originalRecord.creationFiletime===peer.creationFiletime&&
      originalRecord.callerPid===binding.operatorPid,'CAL9560_TICKET_ORIGINAL_SCOPE');
    assert(isOriginalAlive(structuredClone(peer))===true,'CAL9560_TICKET_ORIGINAL_UNAVAILABLE');
  }

  let attempted=false;
  return function issue() {
    assert(!attempted,'CAL9560_TICKET_ALREADY_ATTEMPTED');
    attempted=true;
    assert(binding.inputManifestSha256==="1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec" && binding.candidateManifestSha256==="f1bc461590fb82acb7412450d5e923e341dbd6a503d9810860fb82bc5f69badd" && sha(fs.readFileSync(path.join(launch.kit,"manifest-candidato.json")))===binding.candidateManifestSha256,"CFA_TICKET_CANDIDATE_PIN");
    verifyHeld();
    const publicKey=crypto.createPublicKey(privateKey);
    const trustRaw=fs.readFileSync(config.trustFile);
    assert(trustRaw.length<=8192&&sha(trustRaw)===config.trustSha256,'CAL9560_TICKET_TRUST_PIN');
    const trust=JSON.parse(trustRaw);
    assert(trust.schema==='BKL046_VARIABLE15_BOOTSTRAP_ROLE_TRUST_V1'&&
      trust.subjectSha256===binding.subjectSha256&&publicKey.asymmetricKeyType==='ed25519'&&
      publicKey.export({format:'der',type:'spki'}).toString('base64')===trust.supervisorPublic,
      'CAL9560_TICKET_SIGNER');
    const issuedMs=Date.now();
    const expiresMs=Math.min(issuedMs+120000,deadlineMs);
    assert(expiresMs>issuedMs,'CAL9560_TICKET_DEADLINE');
    const ticketId=crypto.randomUUID();
    const body={schema:'BKL046_VARIABLE15_BOOTSTRAP_TICKET_V1',operation,ticketId,issuedMs,expiresMs,launchContext:launch};
    const signature=crypto.sign(null,Buffer.from(JSON.stringify(body)),privateKey).toString('base64');
    const bytes=Buffer.from(JSON.stringify({body,signature}));
    assert(bytes.length<=32768,'CAL9560_TICKET_SIZE');
    const ready=path.join(run,'ticket.ready');
    for (const file of [ready,config.ticketFile,config.claimDirectory])
      assert(fs.lstatSync(file,{throwIfNoEntry:false})===undefined,'CAL9560_TICKET_PRIOR_STATE');
    fs.mkdirSync(config.claimDirectory);
    writeNew(config.ticketFile,bytes);
    assert(fs.readFileSync(config.ticketFile).equals(bytes),'CAL9560_TICKET_READBACK');
    assert(binding.inputManifestSha256==="1ed958186e6395c754cbc3cc2ded6433d1b73699f65c56e39f0441ef0c8187ec" && binding.candidateManifestSha256==="f1bc461590fb82acb7412450d5e923e341dbd6a503d9810860fb82bc5f69badd" && sha(fs.readFileSync(path.join(launch.kit,"manifest-candidato.json")))===binding.candidateManifestSha256,"CFA_TICKET_CANDIDATE_PIN");
    verifyHeld();
    assert(Date.now()<expiresMs,'CAL9560_TICKET_DEADLINE');
    writeNew(ready,Buffer.alloc(0));
    return {ticketId,ticketSha256:sha(bytes)};
  };
}

module.exports={createTicketIssuer};

