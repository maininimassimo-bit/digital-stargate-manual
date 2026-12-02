
const vm=require('node:vm');
const [fixtures,root,renderer]=process.argv.slice(2);
const active=fs.readFileSync(path.join(fixtures,'acquired-replica.json'));
const original=fs.readFileSync(path.join(fixtures,'original-replica.json'));
const a=JSON.parse(active);
const o=JSON.parse(original,(k,v,token)=>k==='creationFiletime'?token.source:v);
const source=fs.readFileSync(path.join(renderer,'ticket.cjs'));
assert.equal(sha(source),'7b2f85330c835e5c559c596e5382e910be2c8a56dcbe9e2d188527025b27005a');
const consumer={exports:{}};
vm.compileFunction(source.toString('utf8'),['require','module'])(require,consumer);
const {privateKey,publicKey}=crypto.generateKeyPairSync('ed25519');
const trust=path.join(root,'trust.json');
const trustBytes=Buffer.from(JSON.stringify({schema:'BKL046_CAL9560_BOOTSTRAP_ROLE_TRUST_V1',
  subjectSha256:'c'.repeat(64),supervisorPublic:publicKey.export({format:'der',type:'spki'}).toString('base64')}));
writeNew(trust,trustBytes);
function setup(mode){
  const requestId=crypto.randomUUID();
  const run=path.join(root,requestId);
  fs.mkdirSync(run);
  const binding={requestId,operation,reservation:a.reservation,subjectSha256:'c'.repeat(64),
    admissionBindingSha256:'d'.repeat(64),activeSha256:sha(active),originalSha256:sha(original),
    pid:o.pid,creationFiletime:o.creationFiletime,operatorPid:o.callerPid,guardianPid:a.coordinatorPid,
    nativePeer:{pid:o.pid,creationFiletime:o.creationFiletime}};
  let reads=0;
  let alive=true;
  const launchContext={root,kit:root,config:{binding}};
  const policy={trustFile:trust,trustSha256:sha(trustBytes),ticketFile:path.join(run,'ticket.json'),
    claimDirectory:path.join(run,'claims'),expected:{...binding,root,kit:root}};
  const options={policy,launchContext,readHeld:()=>{
    reads++;
    return {active,original:mode==='missing'||(mode==='lost'&&reads>1)?null:original,released:null};
  },privateKey,isOriginalAlive:()=>alive,deadlineMs:Date.now()+10000};
  if(mode==='dead') alive=false;
  if(mode==='wrong-signer') options.privateKey=crypto.generateKeyPairSync('ed25519').privateKey;
  if(mode==='prior') writeNew(path.join(run,'ticket.ready'),Buffer.alloc(0));
  const issue=createTicketIssuer(options);
  return {issue,policy,run,binding};
}
const good=setup('valid');
const issued=good.issue();
const result=consumer.exports.verify({...good.policy,parentPid:o.pid,now:Date.now()});
assert.equal(result.ticketId,issued.ticketId);
assert.equal(result.ticketSha256,issued.ticketSha256);
assert.equal(fs.statSync(path.join(good.run,'ticket.ready')).size,0);
assert.throws(()=>good.issue(),/ALREADY_ATTEMPTED/);
for(const [mode,pattern] of [['missing',/HELD_BYTES/],['dead',/ORIGINAL_UNAVAILABLE/],
   ['wrong-signer',/SIGNER/],['lost',/HELD_BYTES/],['prior',/PRIOR_STATE/]]){
  const bad=setup(mode);
  assert.throws(()=>bad.issue(),pattern);
  assert.throws(()=>bad.issue(),/ALREADY_ATTEMPTED/);
  assert.equal(fs.existsSync(path.join(bad.run,'ticket.ready')),mode==='prior');
  assert.equal(fs.existsSync(bad.policy.ticketFile),mode==='lost');
}
console.log(JSON.stringify({signedTicketAcceptedByFrozenConsumer:true,negativeCases:5,
  archiveRecordsFromRealReplica:true,liveOriginalSimulated:true,ephemeralSigner:true,pixInsightStarted:false}));

