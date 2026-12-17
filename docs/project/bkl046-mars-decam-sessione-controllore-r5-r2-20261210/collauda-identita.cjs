'use strict';
const assert=require('node:assert/strict');
const {randomBytes}=require('node:crypto');
const {localIdentity,nativeParent}=require('./sessione.cjs');
const {parkTransport}=require('../BKL046-MARS-DECam-Pacchetto-SCM-V4-R4-20261210/trasporto.cjs');
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';

async function main(){
    const {launcher}=localIdentity(python);
    assert.equal(launcher.pid,process.pid);
    const old={facts:launcher,imageSha256:launcher.imageSha256};
    await assert.rejects(parkTransport({parent:old,nonce:randomBytes(16).toString('hex'),fixture:true}),
        /DECAM_TRANSPORT/);
    const parent=nativeParent(launcher);
    assert.deepEqual(Object.keys(parent.facts).sort(),['creationFiletime','exe','pid','session']);
    assert.equal(parent.imageSha256,launcher.imageSha256);
    const parked=await parkTransport({parent,nonce:randomBytes(16).toString('hex'),fixture:true});
    try{
       assert.equal(parked.bridge.facts.session,launcher.session);
       assert.equal(parked.bridge.facts.pid,parked.pid);
       assert.notEqual(parked.pid,process.pid);
    }finally{
       await assert.rejects(parked.close(),/DECAM_TRANSPORT_CLOSED/);
    }
    console.log(JSON.stringify({actualLegacyShapeRefused:true,actualCorrectedBridgeParked:true,
        actualNativeRuntimeUsed:true,scmChanged:false,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});