
'use strict';
const fs=require('node:fs');
const crypto=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {createInterface}=require('node:readline');
const {createTicketIssuer}=require('./ticket-issuer.cjs');
const [python,observer,trustFile,subjectSha256]=process.argv.slice(2);
const {privateKey,publicKey}=crypto.generateKeyPairSync('ed25519');
const trust=Buffer.from(JSON.stringify({schema:'BKL046_CAL9560_BOOTSTRAP_ROLE_TRUST_V1',subjectSha256,
  supervisorPublic:publicKey.export({format:'der',type:'spki'}).toString('base64')}));
fs.writeFileSync(trustFile,trust,{flag:'wx'});
console.log(JSON.stringify({status:'ISSUER_READY',trustSha256:crypto.createHash('sha256').update(trust).digest('hex')}));
const input=createInterface({input:process.stdin});
input.once('line',line=>{
  input.close();
  try{
    const j=JSON.parse(line);
    const readOptional=file=>fs.existsSync(file)?fs.readFileSync(file):null;
    const issue=createTicketIssuer({
      policy:j.policy,launchContext:j.context,privateKey,deadlineMs:Date.now()+10000,
      readHeld:()=>({active:readOptional(j.active),original:readOptional(j.original),released:readOptional(j.released)}),
      isOriginalAlive:peer=>spawnSync(python,['-I','-S','-B',observer,String(peer.pid),peer.creationFiletime],
        {windowsHide:true,timeout:3000}).status===0
    });
    console.log(JSON.stringify({status:'ISSUED',...issue()}));
  }catch(error){
    console.log(JSON.stringify({status:'REFUSED',code:error.message}));
  }
});

