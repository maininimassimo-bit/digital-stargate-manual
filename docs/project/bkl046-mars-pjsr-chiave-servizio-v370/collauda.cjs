'use strict';

const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {bindKeyCustody}=require('./chiave.cjs');

const python=process.argv[2],sid=process.argv[3];
const registry=path.join('K:/','DigitalStarGate','pixinsight-coordination-20261114-r1','state','active.json');
const before=fs.readFileSync(registry);
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const keys=crypto.generateKeyPairSync('ed25519');
const publicKeySha256=hash(keys.publicKey.export({format:'der',type:'spki'}));
const custody=bindKeyCustody({python,sid,publicKeySha256});
const blob=custody.seal(keys.privateKey);
const blobPin=hash(blob);
assert(blob.length>48);
const challenge=crypto.randomBytes(48);
const opened=custody.open(blob,blobPin);
assert(crypto.verify(null,challenge,keys.publicKey,crypto.sign(null,challenge,opened)));

const separate=bindKeyCustody({python,sid,publicKeySha256});
assert(crypto.verify(null,challenge,keys.publicKey,crypto.sign(null,challenge,separate.open(blob,blobPin))));
const corrupt=Buffer.from(blob);
corrupt[corrupt.length-1]^=1;
assert.throws(()=>separate.open(corrupt,blobPin),/PJSR_KEY_BLOB_PIN/);
assert.throws(()=>separate.open(corrupt,hash(corrupt)),/PJSR_KEY_DPAPI/);
const wrong=bindKeyCustody({python,sid,publicKeySha256:'8'.repeat(64)});
assert.throws(()=>wrong.open(blob,blobPin),/PJSR_KEY_DPAPI/);
const otherSid=sid.replace(/-\d+$/,'-4294960000');
const other=bindKeyCustody({python,sid:otherSid,publicKeySha256});
assert.throws(()=>other.open(blob,blobPin),/PJSR_KEY_TOKEN/);
const different=crypto.generateKeyPairSync('ed25519');
assert.throws(()=>custody.seal(different.privateKey),/PJSR_KEY_IDENTITY/);
assert(fs.readFileSync(registry).equals(before));

const report={schema:'BKL046_MARS_PJSR_KEY_DPAPI_FIXTURE_V1',actualWindowsCurrentUserDpapi:true,
    validKeyRecoveredFromIndependentHelperProcesses:true,signatureVerified:true,wrongTokenSidRejected:true,
    changedCiphertextRejected:true,wrongPublicContextRejected:true,unrelatedPrivateKeyRejected:true,
    temporaryInMemoryKeys:true,serviceAccountTested:false,canonicalUnchanged:true,pixInsightStarted:false};
const raw=Buffer.from(JSON.stringify(report,null,2)+'\n');
fs.writeFileSync(process.argv[4],raw,{flag:'wx',flush:true});
console.log(hash(raw));
