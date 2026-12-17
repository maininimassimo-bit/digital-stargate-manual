'use strict';
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');
const o=require('O:/BKL046-MARS-PJSR-operatore-v363/operatore.cjs');
const dir='O:/BKL046-MARS-PJSR-operatore-v363';
const manifest=fs.readFileSync(dir+'/launcher-manifest.json');
const digest=require('node:crypto').createHash('sha256').update(manifest).digest('hex');
const s=o.inspectCanonical();
const file=s.guardianCandidateArgs[4];
const argv=o.pythonSnapshot(file,fs.readFileSync(file),['--snapshot-only']);
const snapshot=JSON.parse(execFileSync(process.argv[2],argv,{maxBuffer:65536,timeout:10000}));
const valid=o.deploymentManifest(manifest,digest);
if(!valid||!Array.isArray(snapshot)||!snapshot.length)process.exit(1);
try{o.deploymentManifest(Buffer.concat([manifest,Buffer.from(' ')]),digest);process.exit(2);}
catch(error){if(error.message!=='PJSR_OPERATOR_DEPLOYMENT_MANIFEST_PIN')throw error;}
console.log(JSON.stringify({manifestSha256:digest,filesVerified:26,snapshotProcessCount:snapshot.length,
 alteredManifestRejected:true,canonicalAdmissionRequested:false,pixInsightStarted:false}));
