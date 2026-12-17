'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const [file,expected]=process.argv.slice(2);
const anchor=fs.readFileSync(file);
assert(anchor.length<=8192&&sha(anchor)===expected,'IGAPS_PARENT_TRUST_PIN');
const trust=JSON.parse(anchor);
assert.equal(trust.schema,'BKL046_IGAPS_PARENT_CHANNEL_TRUST_V1');
const certificate=crypto.createPublicKey({key:Buffer.from(trust.operatorPublic,'base64'),
  type:'spki',format:'der'});
assert.equal(certificate.asymmetricKeyType,'ed25519');
const packet=JSON.parse(fs.readFileSync(0));
const raw=Buffer.from(packet.bodyBase64,'base64');
assert(raw.length>0&&raw.length<=32768&&packet.bodyBase64===raw.toString('base64')&&
  crypto.verify(null,raw,certificate,Buffer.from(packet.signature,'base64')),'IGAPS_PARENT_SIGNATURE');
const body=JSON.parse(raw);
assert(body.schema==='BKL046_IGAPS_PARENT_ACTION_V1'&&body.subjectSha256===trust.subjectSha256&&
  body.channelNonce===trust.channelNonce,'IGAPS_PARENT_SIGNED_SCOPE');
process.stdout.write(raw);
