'use strict';

const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');
const assert=require('node:assert/strict');

const file=path.join(__dirname,'custodia-avvio.cjs');
const source=fs.readFileSync(file);
assert.equal(crypto.createHash('sha256').update(source).digest('hex'),
    '6457c5f86eb1d9fb0b54d4da2da0ccb35bd575f82b1c216c731c92c1063bbb4a');
const box={exports:{}};
vm.runInNewContext(source.toString('ascii'),{module:box,require,Buffer,process},{filename:file});

const der=crypto.generateKeyPairSync('ed25519').publicKey.export({type:'spki',format:'der'});
const alias=Buffer.concat([der,Buffer.from([0])]);
const decoded=crypto.createPublicKey({key:alias,type:'spki',format:'der'}).export({type:'spki',format:'der'});
assert(decoded.equals(der));
assert.equal(box.exports.publicKeyExact(der.toString('base64')).asymmetricKeyType,'ed25519');
assert.throws(()=>box.exports.publicKeyExact(alias.toString('base64')),/RQ_LAUNCH_CUSTODIAN_KEY_CANONICAL/);
process.stdout.write(JSON.stringify({
    schema:'BKL046_R18_RQ_CUSTODY_DER_ALIAS_FIXTURE_V1',
    nativeParserCanonicalizesAlias:true,strictVerifierRejectsAlias:true,canonicalKeyAccepted:true
})+'\n');
