'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const [root,moduleFile]=process.argv.slice(2);
const {createExitSigner,readSignedExit}=require(moduleFile);
const item=path.join(root,'positive');
const bytes=name=>fs.readFileSync(path.join(item,name));
const context=JSON.parse(bytes('context.json'));
const exit=JSON.parse(bytes('exit.json'));
const observed=JSON.parse(bytes('observation.json'));
const epoch=Date.parse(exit.closedUtc);
Object.assign(context,{operation:'BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001',
  inputManifestSha256:'cbe45bac1b7f69364899eb2ac45175e352e36ad09b0b57c2c92c030cf4e9efd9',
  pixInsightSha256:'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943',
  startedUtc:new Date(epoch-2000).toISOString(),activeSha256:'e'.repeat(64),originalSha256:'f'.repeat(64)});
const contextBytes=Buffer.from(JSON.stringify(context));
const key=crypto.generateKeyPairSync('ed25519');
const publicKey=key.publicKey.export({type:'spki',format:'der'}).toString('base64');
const signer=createExitSigner({context,contextBytes,privateKey:key.privateKey,expectedPublic:publicKey});
signer.confirmTerminal({consoleBytes:bytes('console.txt'),frameBytes:bytes('frame.bmp'),
  sealBytes:bytes('seal.json'),observed});
const packet=signer.issue({exit,registry:{reservationStillHeld:true,originalParentStillOwned:true,
  activeSha256:context.activeSha256,originalSha256:context.originalSha256},
  archive:Buffer.from('rehearsal payload'),sealedUtc:new Date(epoch-1000).toISOString(),
  observedUtc:new Date(Date.parse(exit.exitedUtc)+1000).toISOString(),failurePresent:false});
const handoff=readSignedExit(packet,publicKey,contextBytes);
const value=JSON.parse(handoff.bytes);
assert.equal(value.consoleSha256,observed.consoleSha256);
assert.equal(value.captureSha256,observed.captureSha256);
assert.equal(value.exit.windowId,exit.windowId);
const summary={actualWitnessConsoleFrameAndExit:true,ed25519Verified:true,
  registryAndArchiveSimulated:true,nativePixInsightProviderQualified:false};
for (const [name,raw] of [['context-signer.json',contextBytes],['envelope-signed.json',JSON.stringify(packet)],
                           ['peer-public.txt',publicKey],['riscontro-firma.json',JSON.stringify(summary)]]) {
  fs.writeFileSync(path.join(item,name),raw,{flag:'wx'});
}
