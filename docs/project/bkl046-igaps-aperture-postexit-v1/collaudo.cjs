'use strict';
const assert = require('node:assert/strict');
const {createHash,generateKeyPairSync,sign} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {createExitSigner} = require('./exit_receipt.cjs');
const {verifyHandoff} = require('./postexit_handoff.cjs');

const [lab, kit, python] = process.argv.slice(2);
const sha = raw => createHash('sha256').update(raw).digest('hex');
const contextBytes = fs.readFileSync(path.join(lab,'context.json'));
const context = JSON.parse(contextBytes);
const archivePath = path.join(lab,'aperture-results.zip');
const archive = fs.readFileSync(archivePath);
const sealBytes = fs.readFileSync(path.join(lab,'seal.json'));
const frameBytes = Buffer.from('emulated window evidence');
const marker = 'DSG_BKL046_IGAPS_APERTURE_TERMINAL_V1 '+['requestId','reservation','subjectSha256',
  'admissionBindingSha256','sealSha256'].map(k=>context[k]).join(' ');
const consoleBytes = Buffer.from(marker+'\n');
const {privateKey,publicKey:key} = generateKeyPairSync('ed25519');
const publicKey = key.export({type:'spki',format:'der'}).toString('base64');
const signer = createExitSigner({context,contextBytes,privateKey,expectedPublic:publicKey});
const observation = {...context.process,requestId:context.requestId,reservation:context.reservation,
  captureSha256:sha(frameBytes),consoleSha256:sha(consoleBytes)};
assert.throws(()=>signer.confirmTerminal({consoleBytes:Buffer.from(marker+'\n'+marker),frameBytes,
  sealBytes,observed:{...observation,consoleSha256:sha(Buffer.from(marker+'\n'+marker))}}),
  /IGAPS_EXIT_EXACT_CONSOLE_MARKER/);
signer.confirmTerminal({consoleBytes,frameBytes,sealBytes,observed:observation});
const signedExit=signer.issue({exit:{...observation,normalClose:true,sameHandle:true,code:0,
  sealSha256:context.sealSha256,closedUtc:'2026-11-30T00:00:02.000Z',exitedUtc:'2026-11-30T00:00:03.000Z'},
  registry:{...context,originalParentStillOwned:true,reservationStillHeld:true},archive,
  sealedUtc:'2026-11-30T00:00:01.000Z',observedUtc:'2026-11-30T00:00:04.000Z',failurePresent:false});
const entry=path.join(__dirname,'postexit_cli.py');
const runtime={python,pythonSha256:sha(fs.readFileSync(python)),entry,entrySha256:sha(fs.readFileSync(entry)),
  modules:__dirname,oracle:path.join(kit,'oracolo.json'),manifest:path.join(kit,'manifest-calcolo.json')};
const options={runtime,publicKey,contextBytes,signedExit,archivePath,failurePresent:false};
assert.throws(()=>verifyHandoff({...options,failurePresent:true}),/IGAPS_APPOST_HANDOFF_FAILURE/);
assert.throws(()=>verifyHandoff({...options,signedExit:{...signedExit,signature:'AAAA'}}),/IGAPS_EXIT_SIGNATURE/);
const altered=JSON.parse(Buffer.from(signedExit.bodyBase64,'base64'));
altered.exit.pid++;
const alteredBytes=Buffer.from(JSON.stringify(altered));
assert.throws(()=>verifyHandoff({...options,signedExit:{bodyBase64:alteredBytes.toString('base64'),
  signature:sign(null,alteredBytes,privateKey).toString('base64')}}),/IGAPS_APPOST_HANDOFF_EXIT/);
const result=verifyHandoff(options);
const report={...result.numeric,emulatedSupervisor:true,canonicalAdmissionRequested:false,pixInsightStarted:false,
  negativeCases:['duplicateMarker','explicitFailure','wrongSignature','differentExitPid','alteredCase','foreignMember']};
fs.writeFileSync(path.join(lab,'riepilogo.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report));
