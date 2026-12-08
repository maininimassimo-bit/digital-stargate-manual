'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const crypto=require('node:crypto');
const path=require('node:path');
const [action, root] = process.argv.slice(1);
const keyPath=path.join(root,'witness-fixture.pem');
const wire=value=>Buffer.from(JSON.stringify(value,Object.keys(value).sort()));

if (action==='prepare') {
    const pair=crypto.generateKeyPairSync('ed25519');
    fs.writeFileSync(keyPath,pair.privateKey.export({format:'pem',type:'pkcs8'}),{flag:'wx'});
    process.stdout.write(pair.publicKey.export({format:'der',type:'spki'}).toString('base64'));
} else {
    assert.equal(action,'attest');
    const raw=fs.readFileSync(0);
    assert(raw.length>0&&raw.length<=4096);
    const intent=JSON.parse(raw);
    assert(wire(intent).equals(raw));
    assert.equal(intent.protocol,'DSG_R4_COMMON_SIGNED_INTENT_V1');
    assert.equal(intent.scope,'DSG_PI_COMMON_COORDINATOR_R18_R2');
    assert.equal(intent.phase,'BEFORE_SIGN');
    assert.equal(intent.role,'RQ');
    const pem=fs.readFileSync(keyPath);
    try {
        const sig=crypto.sign(null,raw,pem).toString('base64');
        process.stdout.write(Buffer.concat([Buffer.from('{"body":'),raw,Buffer.from(',"signature":"'+sig+'"}')]));
    } finally { pem.fill(0); }
}