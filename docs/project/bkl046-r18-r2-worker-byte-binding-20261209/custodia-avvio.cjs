'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');

const protocol='DSG_R18_RQ_SIGNED_LAUNCH_FIXTURE_V1';
const fields=['contextSha256','creationFiletime','fileId','pid','protocol','volume'];
const encode=value=>Buffer.from(JSON.stringify(value));
const bytes=value=>Buffer.from(JSON.stringify(value,Object.keys(value).sort()));

function decode(wire) {
    assert(wire.length>0&&wire.length<=700,'RQ_LAUNCH_FRAME_LENGTH');
    const doc=JSON.parse(wire.toString('utf8'));
    assert.deepEqual(Object.keys(doc),['body','signature'],'RQ_LAUNCH_ENVELOPE');
    assert(encode(doc).equals(wire),'RQ_LAUNCH_NONCANONICAL');
    const body=doc.body;
    assert.deepEqual(Object.keys(body),fields,'RQ_LAUNCH_FIELDS');
    assert(body.protocol===protocol && Number.isSafeInteger(body.pid) && body.pid>0,'RQ_LAUNCH_PROTOCOL');
    assert(typeof body.creationFiletime==='string' && /^[1-9][0-9]{0,19}$/.test(body.creationFiletime)
        && BigInt(body.creationFiletime)<2n**64n,'RQ_LAUNCH_CREATION_FORMAT');
    assert(typeof body.volume==='string' && /^[1-9][0-9]{0,19}$/.test(body.volume)
        && BigInt(body.volume)<2n**64n,'RQ_LAUNCH_VOLUME');
    assert(typeof body.fileId==='string' && /^[0-9a-f]{32}$/.test(body.fileId),'RQ_LAUNCH_FILE_ID');
    assert(typeof body.contextSha256==='string' && /^[0-9a-f]{64}$/.test(body.contextSha256),'RQ_LAUNCH_CONTEXT_PIN');
    const signature=Buffer.from(doc.signature,'base64');
    assert(signature.length===64&&signature.toString('base64')===doc.signature,'RQ_LAUNCH_SIGNATURE_FORMAT');
    return {body,signature};
}

function publicKeyExact(publicKeyWire) {
    const der=Buffer.from(publicKeyWire,'base64');
    assert.equal(der.toString('base64'),publicKeyWire,'RQ_LAUNCH_CUSTODIAN_KEY_ENCODING');
    const publicKey=crypto.createPublicKey({key:der,format:'der',type:'spki'});
    assert.equal(publicKey.asymmetricKeyType,'ed25519','RQ_LAUNCH_CUSTODIAN_KEY_TYPE');
    assert(publicKey.export({format:'der',type:'spki'}).equals(der),'RQ_LAUNCH_CUSTODIAN_KEY_CANONICAL');
    return publicKey;
}

function verify(wire, publicKeyWire, observation) {
    const {body,signature}=decode(wire);
    assert(crypto.verify(null,bytes(body),publicKeyExact(publicKeyWire),signature),'RQ_LAUNCH_CUSTODIAN_SIGNATURE');
    assert(bytes({...observation,protocol}).equals(bytes(body)),'RQ_LAUNCH_KERNEL_OR_CONTEXT_MISMATCH');
}

module.exports={decode,verify,protocol,publicKeyExact};

if (require.main===module || process.argv[1]==='custody-prepare' || process.argv[1]==='custody-sign') {
    const [action, root, fault]=process.argv.slice(1);
    const keyPath=path.join(root,'custode-fixture.pem');
    if (action==='custody-prepare') {
        const {privateKey,publicKey}=crypto.generateKeyPairSync('ed25519');
        fs.writeFileSync(keyPath,privateKey.export({format:'pem',type:'pkcs8'}),{flag:'wx'});
        process.stdout.write(publicKey.export({format:'der',type:'spki'}).toString('base64'));
    } else {
        assert.equal(action,'custody-sign');
        assert(['','altered-launch-signature','foreign-launch-key'].includes(fault));
        const raw=fs.readFileSync(0);
        const body=JSON.parse(raw.toString('utf8'));
        assert(bytes(body).equals(raw),'RQ_LAUNCH_UNSIGNED_BODY');
        const pem=fault==='foreign-launch-key' ? null : fs.readFileSync(keyPath);
        try {
            const privateKey=pem || crypto.generateKeyPairSync('ed25519').privateKey;
            const signature=crypto.sign(null,raw,privateKey);
            if (fault==='altered-launch-signature') signature[0]^=1;
            const wire=encode({body,signature:signature.toString('base64')});
            decode(wire);
            process.stdout.write(wire);
        } finally { if (pem) pem.fill(0); }
    }
}
