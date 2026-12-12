'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const hash=value=>crypto.createHash('sha256').update(value).digest('hex');
const read=(directory,name)=>fs.readFileSync(path.join(directory,name));

const persistent='K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state';
const recovery='O:/BKL046-MARS-v11-riconciliazione-4cbfc473/attivazione-3b6fc471007c9368cf4dcdd1d937222c';
const proposed='U:/coordinatore-r4-bkl046/BKL046-MARS-v334-emittente-candidato-20261203';
const installed='C:/Program Files/DSG-MARS-PJSR-1719-Control';
const publicProof=JSON.parse(read(proposed,'richiesta-attestazione.pub.json'));
const {reservation,subjectSha256}=publicProof;
assert.equal(reservation,'4cbfc473-7bd6-4314-a58c-92728127a9e8');
assert.equal(subjectSha256,'91665a21979ff73ca417c3358ebb1d7138233a82d9901038207911ead1ceeef2');
assert.equal(publicProof.trusted,false);
assert.equal(publicProof.recoveryIssuanceCreated,false);

const verifier=path.join(recovery,'verifica-autorizzazione.cjs');
assert.equal(hash(fs.readFileSync(verifier)),'bbfc4a2e3c64e07c2d897830a207a08bba45e5763789dbd159d36531fdda8b38');
const {bytes,verify}=require(verifier);
const inputs={trustRaw:read(recovery,'trust.json'),trustSha256:'6f0d8e70001d89db66770e1c325b56db36581a9a2e37de39dcc897380e7d36e7',
    subjectRaw:read(recovery,'subject.json'),scriptRaw:read(recovery,'riconcilia.py'),
    inspectionRaw:read(recovery,'ispezione-registro.json'),arbRaw:read(recovery,'arb.json'),
    rqRaw:read(recovery,'rq.json'),issuanceRaw:read(recovery,'issuance.json')};
const old=JSON.parse(inputs.issuanceRaw).body;
assert.equal(hash(inputs.issuanceRaw),'81e0c1d86aec54d91cafae6045ec69793b79a25a8d36c12ce0f78352e4f417e3');
assert.equal(verify({...inputs,nowMs:old.notBeforeMs}).subjectSha256,subjectSha256);
assert.throws(()=>verify(inputs),/RECOVERY_TIME/);

const proposedTrust=read(proposed,'trust-candidato.pub.json');
const newTrust=JSON.parse(proposedTrust);
const oldTrust=JSON.parse(inputs.trustRaw);
assert.equal(hash(proposedTrust),publicProof.candidateTrustSha256);
assert.equal(newTrust.issuer,publicProof.candidateIssuerPublic);
assert.deepEqual({...newTrust,issuer:oldTrust.issuer},oldTrust);
const der=Buffer.from(publicProof.candidateIssuerPublic,'base64');
const pub=crypto.createPublicKey({key:der,format:'der',type:'spki'});
assert.equal(hash(der),publicProof.issuerSpkiSha256);
assert.equal(pub.asymmetricKeyType,'ed25519');
const nonce=publicProof.challengeNonce;
const challenge=bytes({schema:'BKL046_MARS_RECOVERY_ISSUER_CUSTODY_CHALLENGE_V1',
    reservation,subject:subjectSha256,nonce});
assert(crypto.verify(null,challenge,pub,Buffer.from(publicProof.proofSignature,'base64')));
assert(!crypto.verify(null,bytes({schema:'BKL046_MARS_RECOVERY_ISSUER_CUSTODY_CHALLENGE_V1',
    reservation,subject:subjectSha256,nonce:'0'.repeat(64)}),pub,Buffer.from(publicProof.proofSignature,'base64')));

const active=read(persistent,'active.json');
const original=read(persistent,reservation+'-original.json');
assert.deepEqual(active,read(persistent,reservation+'-acquired.json'));
assert.equal(hash(active),'8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a');
assert.equal(hash(original),'a716bdb51c7778d0f0da27c00de5b9d12f0892ebe58e96cb3e8bb4410b02eaf7');
assert(!fs.existsSync(path.join(persistent,reservation+'-released.json')));
const serviceCfg=JSON.parse(read(installed,'service/service-config.json'));
const workload=read(installed,'service/workload.py');
const workerPolicy=read(installed,'worker-config.json');
const policy=JSON.parse(workerPolicy);
assert.equal(hash(workload),serviceCfg.workloadSha256);
assert.equal(hash(workerPolicy),serviceCfg.workerPolicySha256);
assert.equal(policy.schema,'BKL046_MARS_PJSR_BOOTSTRAP_POLICY_V3');
assert.equal(policy.reservation,reservation);
assert.equal(policy.activeSha256,hash(active));
assert.equal(policy.originalSha256,hash(original));
assert(workload.includes(Buffer.from('m.exports.initialize')));
assert(!workload.includes(Buffer.from('DECAM_SCIENCE_ACTION_PERMIT_V1')));
assert.deepEqual(read(persistent,'active.json'),active);

console.log(JSON.stringify({reservation,subjectSha256,canonicalActiveSha256:hash(active),
    historicalIssuanceVerifiedAtIssue:true,historicalIssuanceExpiredUtc:new Date(old.expiresAtMs).toISOString(),
    historicalIssuanceRejectedNow:true,proposedIssuerProofVerified:true,proposedTrustSha256:hash(proposedTrust),
    proposedTrustAttestedByOwner:false,installedWorkerPolicy:policy.schema,
    installedWorkerPolicySha256:hash(workerPolicy),installedWorkloadSha256:hash(workload),
    inspectedServiceSupportsDecamActionPermits:false,
    canonicalReservationReleased:false,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
