'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const operation='BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001';
const manifest='61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150';
const kit='d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f';
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[0-9a-f]{12}$/;
const hex=/^[a-f0-9]{64}$/;
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');

function bridge({python,startOriginal,start,readRegistry,onOwned}) {
  let called=false;
  return async function admit(request) {
    assert(!called,'IGAPS_R4_REQUEST_USED');
    called=true;
    assert(request.operation===operation&&request.r4ManifestSha256===manifest&&
      request.inputManifestSha256===kit&&uuid.test(request.requestId)&&
      [request.subjectSha256,request.deploymentSha256,request.enrollmentSha256].every(p=>hex.test(p)),
      'IGAPS_R4_REQUEST_SCOPE');
    const owned=await startOriginal({identityProtocol:'DSG_PARENT_IDENTITY_FD3_V2',python,
      milestone:'BKL-046',operation,start});
    onOwned(owned);
    const ack=owned.identity;
    assert(owned.child&&ack.status==='ORIGINAL_BOUND'&&owned.child.pid===ack.pid&&
      ack.callerPid===process.pid&&owned.child.exitCode===null&&owned.child.signalCode===null,
      'IGAPS_R4_PROCESS_BINDING');
    const witness=await readRegistry(ack);
    assert(witness.operation===operation&&witness.commonR4ManifestSha256===manifest&&
      uuid.test(witness.reservation)&&hex.test(witness.activeSha256)&&hex.test(witness.originalSha256)&&
      witness.originalParent.pid===ack.pid&&witness.originalParent.creationFiletime===ack.creationFiletime&&
      witness.operatorPid===ack.callerPid&&Number.isSafeInteger(witness.guardianPid),
      'IGAPS_R4_WITNESS_BINDING');
    const checkedWitness=Object.freeze({
      activeSha256:witness.activeSha256,originalSha256:witness.originalSha256,
      originalParent:Object.freeze({...witness.originalParent}),operatorPid:witness.operatorPid,guardianPid:witness.guardianPid});
    const binding={...request,reservation:witness.reservation,...checkedWitness};
    return Object.freeze({status:'ADMITTED',...request,reservation:witness.reservation,
      bindingSha256:sha(Buffer.from(JSON.stringify(binding))),witness:checkedWitness});
  };
}
module.exports={bridge};
