const a=require('node:assert/strict'), c=require('node:crypto'), cp=require('node:child_process'), fs=require('node:fs'), p=require('node:path');
const [candidateFolder,source,sourcePin]=process.argv.slice(2);
const base='O:/BKL046-MARS-v11-riconciliazione-4cbfc473';
const prior=p.join(base,'attivazione-3b6fc471007c9368cf4dcdd1d937222c');
const vault=p.join(process.env.LOCALAPPDATA,'DSG-MARS-Recovery-Issuer-V334');
const path='C:/Program Files/DSG-MARS-Recovery-4cbfc473';
const active='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json';
const digest=raw=>c.createHash('sha256').update(raw).digest('hex');
const read=(dir,leaf)=>fs.readFileSync(p.join(dir,leaf));
const key=raw=>c.createPublicKey({key:Buffer.from(raw,'base64'),format:'der',type:'spki'});
const candidatePin='5a2fda295c373c1fb66cc8f09327def53f73a4ad1b6996be2ee5f9ca5c4632bb';
const subjectPin='91665a21979ff73ca417c3358ebb1d7138233a82d9901038207911ead1ceeef2';
const hold='4cbfc473-7bd6-4314-a58c-92728127a9e8';
const before=fs.readFileSync(active);
a.equal(JSON.parse(before).reservation,hold);
a.equal(digest(before),'8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a');
a.equal(fs.existsSync(path),false);
const emission=p.join(base,'emetti-autorizzazione.cjs');
a.equal(digest(fs.readFileSync(emission)),'c671727672aadc43430de7b7f07fe097ce82a040ae5af1c2f3e4256d5acdde68');
const first=fs.readdirSync(base).filter(x=>/^attivazione-[a-f0-9]{32}$/.test(x)).sort();
a.equal(digest(read(base,'subject-candidato.json')),subjectPin);
const verifier=p.join(prior,'verifica-autorizzazione.cjs');
a.equal(digest(fs.readFileSync(verifier)),'bbfc4a2e3c64e07c2d897830a207a08bba45e5763789dbd159d36531fdda8b38');
const {bytes,verify}=require(verifier);
const att=read(candidateFolder,'richiesta-attestazione.pub.json');
const trust=read(candidateFolder,'trust-candidato.pub.json');
a(att.equals(read(vault,'attestation-request.json')));
a(trust.equals(read(vault,'candidate-trust.public.json')));
a.equal(digest(trust),candidatePin);
const req=JSON.parse(att);
a.equal(req.subjectSha256,subjectPin);
a.equal(req.reservation,hold);
a.equal(req.trusted,false);
const historic=read(prior,'trust.json');
const joined=JSON.parse(trust);
a(bytes({...JSON.parse(historic),issuer:req.candidateIssuerPublic}).equals(trust));
const publicKey=key(joined.issuer);
a.equal(digest(publicKey.export({format:'der',type:'spki'})),req.issuerSpkiSha256);
function challenge(nonce){
  return bytes({schema:'BKL046_MARS_RECOVERY_ISSUER_CUSTODY_CHALLENGE_V1',reservation:hold,subject:subjectPin,nonce});
}
a(c.verify(null,challenge(req.challengeNonce),publicKey,Buffer.from(req.proofSignature,'base64')));
const nonce=c.randomBytes(32).toString('hex');
a.equal(digest(fs.readFileSync(source)),sourcePin);
const sub=cp.spawnSync(process.execPath,[source,'prove',nonce],{encoding:'utf8',timeout:20000,windowsHide:true,maxBuffer:16384});
a.equal(sub.status,0);
const proof=JSON.parse(sub.stdout);
a.equal(proof.publicKey,joined.issuer);
a(c.verify(null,challenge(nonce),publicKey,Buffer.from(proof.signature,'base64')));
for(const role of ['arb','rq']){
  const now=read(p.join(base,'verbali'),role.toUpperCase()+'.json');
  a(now.equals(read(prior,role+'.json')));
}
const signed=read(prior,'issuance.json');
const args={trustRaw:historic,trustSha256:'6f0d8e70001d89db66770e1c325b56db36581a9a2e37de39dcc897380e7d36e7',
    subjectRaw:read(prior,'subject.json'),scriptRaw:read(prior,'riconcilia.py'),inspectionRaw:read(prior,'ispezione-registro.json'),
    arbRaw:read(prior,'arb.json'),rqRaw:read(prior,'rq.json'),issuanceRaw:signed};
a.equal(verify({...args,nowMs:JSON.parse(signed).body.notBeforeMs}).subjectSha256,subjectPin);
a.throws(()=>verify(args),/RECOVERY_TIME/);
a.throws(()=>verify({...args,trustRaw:trust,trustSha256:candidatePin,nowMs:JSON.parse(signed).body.notBeforeMs}),/RECOVERY_PACKET_SCOPE/);
a(fs.readFileSync(active).equals(before));
a.deepEqual(fs.readdirSync(base).filter(x=>/^attivazione-[a-f0-9]{32}$/.test(x)).sort(),first);
a.equal(fs.existsSync(path),false);
console.log(JSON.stringify({schema:'BKL046_MARS_RECOVERY_CANDIDATE_PREISSUANCE_READBACK_V1',
  reservation:hold, subjectSha256:subjectPin,candidateTrustSha256:candidatePin,
  freshCustodyProofVerified:true,historicalArbRqVerified:true,historicalIssuanceRejectedNow:'RECOVERY_TIME',
  historicalIssuanceRejectedUnderCandidateTrust:'RECOVERY_PACKET_SCOPE',
  newProductionIssuanceCreated:false,canonicalReservationUnchanged:true,protectedInstallPresent:false},null,2));
