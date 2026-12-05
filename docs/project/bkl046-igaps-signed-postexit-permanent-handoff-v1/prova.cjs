'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {createExitSigner}=require('./exit_receipt.cjs');
const {verifyHandoff}=require('./postexit_handoff.cjs');
const [base,python,post,compare,deps,kit,publisher,mirror]=process.argv.slice(2);
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const entry=path.join(base,'postexit_cli.py');
const fixture=path.join(base,'archivio-fixture');
const item=path.join(base,'finestra','positive');
const file=(folder,name)=>fs.readFileSync(path.join(folder,name));
const load=(folder,name)=>JSON.parse(file(folder,name));
const archivePath=path.join(fixture,'numerical.zip');
const archive=fs.readFileSync(archivePath);
const binding=load(fixture,'binding.json');
const pins=load(fixture,'r4-fixture-pins.json');
const context=load(item,'context.json');
const exit=load(item,'exit.json');
const observed=load(item,'observation.json');
const closed=Date.parse(exit.closedUtc);
Object.assign(context,pins,{schema:'BKL046_IGAPS_POSTEXIT_CONTEXT_V1',
  operation:'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001',
  inputManifestSha256:binding.inputManifestSha256,
  pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
  originalParent:{pid:binding.pid,creationFiletime:binding.creationFiletime},
  startedUtc:new Date(closed-2000).toISOString()});
const contextBytes=Buffer.from(JSON.stringify(context));
const key=crypto.generateKeyPairSync('ed25519');
const publicKey=key.publicKey.export({type:'spki',format:'der'}).toString('base64');
const signer=createExitSigner({context,contextBytes,privateKey:key.privateKey,expectedPublic:publicKey});
signer.confirmTerminal({consoleBytes:file(item,'console.txt'),frameBytes:file(item,'frame.bmp'),
                        sealBytes:file(item,'seal.json'),observed});
const signedExit=signer.issue({exit,registry:{...pins,reservationStillHeld:true,originalParentStillOwned:true},
    archive,sealedUtc:new Date(closed-1000).toISOString(),
    observedUtc:new Date(Date.parse(exit.exitedUtc)+1000).toISOString(),failurePresent:false});
const runtime={entry,entrySha256:sha(fs.readFileSync(entry)),post,compare,deps,kit,python,
               pythonSha256:sha(fs.readFileSync(python))};
const payload={runtime,publicKey,contextBytes,signedExit,archivePath,failurePresent:false};
assert.throws(()=>verifyHandoff({...payload,signedExit:{...signedExit,
  signature:Buffer.alloc(64).toString('base64')}}),/IGAPS_EXIT_SIGNATURE/);
assert.throws(()=>verifyHandoff({...payload,failurePresent:true}),/IGAPS_HANDOFF_CONTEXT/);
assert.throws(()=>verifyHandoff({...payload,runtime:{...runtime,entrySha256:'0'.repeat(64)}}),
  /IGAPS_HANDOFF_ENTRY_PIN/);
const terminal=verifyHandoff(payload);
assert(terminal.numeric.numericAccepted&&terminal.numeric.comparisons===3990&&terminal.numeric.images===2660);
const {createPublisher}=require(publisher);
assert.equal(sha(fs.readFileSync(publisher)),'7c267c53a71baa1e58b54cdb2340eb6ec11fbedf469e56f8f0464e8b84b9ba07');
const local=path.join(base,'deposito');
fs.mkdirSync(local);
const roots=[{role:'K_HOSTED_VM',path:local,resolved:fs.realpathSync.native(local)},
             {role:'H_PHYSICAL',path:mirror,resolved:fs.realpathSync.native(mirror)}];
const {requestId,reservation}=context;
const receipt=createPublisher(roots)({ticket:{requestId,reservation,ticketSha256:'a'.repeat(64)},
  grant:{requestId,reservation},terminal});
assert(receipt.readbackVerified&&receipt.copiesVerified===2&&receipt.archiveSha256===sha(archive));
const summary={realWitnessConsoleCaptureExit:true,exactSignedHandoff:true,storedPhysicalCopies:2,
  numericalImages:terminal.numeric.images,varianceComparisons:terminal.numeric.comparisons,
  archiveSha256:receipt.archiveSha256,archiveReceiptSha256:receipt.receiptSha256,
  negativeControls:['wrongSignature','failureRecordPresent','wrongVerifierPin'],
  canonicalAdmission:false,registryEvidenceFromEarlierReplica:true,nativePixInsightStarted:false};
for (const [name,value] of Object.entries({'context.json':context,'envelope.json':signedExit,
  'proof.json':terminal.numeric,'riepilogo.json':summary})) {
  fs.writeFileSync(path.join(base,name),JSON.stringify(value,null,2)+'\n',{flag:'wx'});
}
fs.writeFileSync(path.join(base,'peer-public.txt'),publicKey,{flag:'wx'});
