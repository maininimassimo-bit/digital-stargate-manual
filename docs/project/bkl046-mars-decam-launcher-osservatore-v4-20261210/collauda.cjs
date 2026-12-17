'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {reader}=require('./manifesto.cjs');
const {beforeAcquire,observeTrust,runWithScmObserver}=require('./launcher.cjs');

const root=path.dirname(__dirname);
const manifestFile=path.join(__dirname,'manifest-osservatore.json');
const archive=fs.readFileSync(manifestFile);
const entries=JSON.parse(archive).files;
const pin=raw=>createHash('sha256').update(raw).digest('hex');
assert.equal(reader(root),pin(archive));

const scratch=fs.mkdtempSync(path.join(os.tmpdir(),'decam-review-'));
const directories=new Set();
const copied=[];
try{
    for(const entry of entries){
        const destination=path.join(scratch,entry.path);
        const dir=path.dirname(destination);
        fs.mkdirSync(dir,{recursive:true});
        directories.add(dir);
        fs.copyFileSync(path.join(root,entry.path),destination,fs.constants.COPYFILE_EXCL);
        copied.push(destination);
    }
    assert.equal(reader(scratch),pin(archive));
    const key=copied[0],source=fs.readFileSync(key);
    source[0]^=1;
    fs.writeFileSync(key,source);
    assert.throws(()=>reader(scratch),/DECAM_LAUNCHER_OBSERVER_MODULE/);
}finally{
    for(const target of copied)fs.unlinkSync(target);
    for(const dir of directories)fs.rmdirSync(dir);
    fs.rmdirSync(scratch);
}

async function live(){
    const [python,gh]=process.argv.slice(2);
    const observation=observeTrust(python,gh);
    assert.equal(observation.localAndPublishedTrustMatch,true);
    assert.equal(observation.selfProofsVerified,5);
    assert(['ATTESTED','PENDING_OWNER_ATTESTATION'].includes(observation.status));
    assert.throws(()=>beforeAcquire({},observation),/DECAM_LAUNCHER_OBSERVER_ATTESTATION/);
    let acquire=0,dispatch=0;
    await assert.rejects(runWithScmObserver({python,chain:{},spawnParent(){acquire++;}},{
        gh,dispatch(){dispatch++;}
    }),/DECAM_LAUNCHER_OBSERVER_ATTESTATION/);
    assert.equal(acquire,0);
    assert.equal(dispatch,0);
    console.log(JSON.stringify({liveTrustChecked:true,attestationStatus:observation.status,observerFilesVerified:entries.length,
        alteredFileRejected:true,invalidTrustBlocksBeforeAcquisition:true,nativeParentsStarted:0,
        serviceDispatched:false,canonicalAdmissionRequested:false,pixInsightStarted:false},null,2));
}
live().catch(error=>{console.error(error);process.exitCode=1;});
