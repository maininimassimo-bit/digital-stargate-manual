'use strict';
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {spawnSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const {assemble}=require('./emissione.cjs');
const hash=raw=>createHash('sha256').update(raw).digest('hex');
const trust=fs.readFileSync(path.resolve(__dirname,'../BKL046-MARS-DECam-Identita-V4-20261210/trust-candidato.json'));
const subject=Buffer.from('fixture-subject');
const handoff=Buffer.from('fixture-original-handoff-1795441506472771900');
const fields=['installedEvidenceSha256','installedLauncherSha256','installedPixInsightSha256',
    'installedR4ManifestSha256','installedCurrentSha256','installedLibrarySha256','installedProfileFragmentSha256',
    'installedProfileContractSha256','installedTimeBudgetSha256','installedObserverManifestSha256'];
const chain={trustSha256:hash(trust),subjectSha256:hash(subject),trustRaw:trust.toString('base64'),
    subjectRaw:subject.toString('base64'),...Object.fromEntries(fields.map(key=>[key,'a'.repeat(64)])),
    ...Object.fromEntries(['arbRaw','rqRaw','enrollmentRaw','ownerRaw'].map(field=>
        [field,Buffer.from(field).toString('base64')]))};
const request={schema:'BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1',chain,handoff:handoff.toString('base64'),
    handoffSha256:hash(handoff)};
const scope={servicePid:123,imagePathSha256:'2'.repeat(64),consumptionIdentity:'11:22:33'};
const data={scope,request};
let calls=0;
function issue(input){
    calls++;
    assert(input.handoff.equals(handoff)&&input.chain.subjectRaw.equals(subject));
    assert.equal(input.consumptionDirectory,path.normalize('O:/BKL046-MARS-DECam-operazioni-v4/deployment-issuance-r5'));
    const request=Buffer.from('fixture-signed-job');
    return {request,jobFileSha256:hash(request),handoffSha256:hash(handoff),signedJobSha256:'9'.repeat(64)};
}
assert.equal(assemble(data,issue).job,Buffer.from('fixture-signed-job').toString('base64'));
assert.throws(()=>assemble({...data,scope:{...scope,consumptionDirectory:'C:/override'}},issue),
    /DECAM_DEPLOYMENT_ENTRY_INPUT/);
assert.throws(()=>assemble({...data,request:{...request,handoffSha256:'b'.repeat(64)}},issue),
    /DECAM_DEPLOYMENT_ENTRY_PINS/);
assert.throws(()=>assemble({...data,request:{...request,chain:{...chain,trustSha256:'d'.repeat(64)}}},issue),
    /DECAM_DEPLOYMENT_ENTRY_MATERIAL/);
assert.equal(calls,1);
const result=spawnSync(process.execPath,[path.join(__dirname,'emissione.cjs')],{
    input:JSON.stringify(data),timeout:12000,encoding:'utf8'});
assert.equal(result.status,13,result.stderr);
assert.match(result.stderr,/DECAM_SERVICE_TRUST_OWNER_PENDING|MARS_AUTH_/);
console.log(JSON.stringify({exactHandoffBytesKept:true,wrongHandoffAndTrustPinsRefused:true,
    callerCannotChooseOutputStore:true,actualProductionAdapterRefusedFixture:true,ordinaryScmNotStarted:true,
    canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));