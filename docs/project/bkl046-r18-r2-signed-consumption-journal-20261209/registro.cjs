'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');

const protocol='DSG_R18_RQ_APPEND_ONLY_RESERVATION_FIXTURE_V1';
const encode=value=>Buffer.from(JSON.stringify(value,Object.keys(value).sort()));
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const [command, root, sourceRoot, contextPin]=process.argv.slice(2);
const externalPath='O:/BKL046-R18-R2-Testimone-RQ-Permesso-Monouso-20261209/registro-separato.cjs';
const storeCode=fs.readFileSync(externalPath);
assert.equal(hash(storeCode),'61a399da2a59d85a811411494a3c3e7430e307a26bc1f6de7985d585b45a70b7');
const box={exports:{}};
vm.runInNewContext(storeCode.toString('ascii'),{module:box,Buffer,require},{filename:externalPath});
const store=box.exports;

function write(file,raw,mode) {
    const fd=fs.openSync(file,mode);
    try {
        fs.writeFileSync(fd,raw);
        fs.fsyncSync(fd);
    } finally { fs.closeSync(fd); }
}

function signed(body,key) {
    const wire=encode(body);
    return Buffer.concat([Buffer.from('{"body":'),wire,
        Buffer.from(',"signature":"'+crypto.sign(null,wire,key).toString('base64')+'"}')]);
}

function issueFixtures() {
    const batch=crypto.randomBytes(32).toString('hex');
    const permit=store.enroll(sourceRoot,batch,write);
    const {publicKey,privateKey}=crypto.generateKeyPairSync('ed25519');
    const foreign=crypto.generateKeyPairSync('ed25519').privateKey;
    const pk=publicKey.export({format:'der',type:'spki'}).toString('base64');
    const journal=path.join(root,'journal.log');
    const workerIdentity=JSON.parse(fs.readFileSync(0,'utf8'));
    const file=fs.statSync(journal,{bigint:true});
    const context=Buffer.from(JSON.stringify({batch,permit,publicKey:pk,
        journal:{volume:String(file.dev),inode:String(file.ino)},workerIdentity}));
    const anchor=hash(context);
    store.provision(permit,anchor,batch,write);
    const first=signed({batch,contextSha256:anchor,previous:null,protocol,sequence:0,state:'ENROLLED'},privateKey);
    const body={batch,contextSha256:anchor,previous:hash(first),protocol,sequence:1,state:'CONSUMED'};
    const variants={
        enrolled:first,
        consumed:signed(body,privateKey),
        foreign:signed(body,foreign),
        otherContext:signed({...body,contextSha256:'c'.repeat(64)},privateKey)
    };
    write(journal,Buffer.concat([first,Buffer.from('\n')]),'r+');
    write(path.join(root,'context.json'),context,'wx');
    fs.writeFileSync(path.join(root,'test-records.json'),JSON.stringify(
        Object.fromEntries(Object.entries(variants).map(([name,value])=>[name,value.toString('base64')]))),{flag:'wx'});
}

function observe() {
    const contextRaw=fs.readFileSync(path.join(root,'context.json'));
    assert.equal(hash(contextRaw),contextPin,'CHECKPOINT_CONTEXT');
    const context=JSON.parse(contextRaw);
    const der=Buffer.from(context.publicKey,'base64');
    const key=crypto.createPublicKey({type:'spki',format:'der',key:der});
    assert.equal(key.asymmetricKeyType,'ed25519');
    assert.equal(key.export({type:'spki',format:'der'}).toString('base64'),context.publicKey);
    // Compare the unchanged v8 storage precondition with the extra journal decision.
    const files=store.observe(context.permit,contextPin,context.batch);
    const v8StorageCondition=files.permit==='ready'&&files.mirror===null?'ABSENT_READY':'HOLD';
    try {
        const input=fs.readFileSync(0);
        const packet=JSON.parse(input);
        const entry=fs.lstatSync(path.join(root,'journal.log'),{bigint:true});
        assert(entry.isFile()&&!entry.isSymbolicLink()&&entry.nlink===1n
            && String(entry.dev)===context.journal.volume&&String(entry.ino)===context.journal.inode,
            'CHECKPOINT_NAMED_IDENTITY');
        assert.equal(packet.volume,context.workerIdentity.volume,'CHECKPOINT_JOURNAL_VOLUME');
        assert.equal(packet.inode,context.workerIdentity.inode,'CHECKPOINT_JOURNAL_ID');
        const text=Buffer.from(packet.bytes,'base64').toString('ascii');
        assert(text.length>0&&text.length<=4096&&text.endsWith('\n'),'CHECKPOINT_RECORD_BOUNDARY');
        const lines=text.slice(0,-1).split('\n');
        assert(lines.length<=2,'CHECKPOINT_SEQUENCE_LENGTH');
        let previous=null;
        for (const [sequence,line] of lines.entries()) {
            const wire=Buffer.from(line,'ascii');
            const entry=JSON.parse(line);
            const body=encode(entry.body);
            assert.equal(line,'{"body":'+body.toString('ascii')+',"signature":"'+entry.signature+'"}');
            const signature=Buffer.from(entry.signature,'base64');
            assert(signature.length===64&&signature.toString('base64')===entry.signature,'CHECKPOINT_SIGNATURE_FORMAT');
            assert(crypto.verify(null,body,key,signature),'CHECKPOINT_SIGNATURE');
            const expected={batch:context.batch,contextSha256:contextPin,previous,protocol,sequence,
                            state:sequence===0?'ENROLLED':'CONSUMED'};
            assert(encode(expected).equals(body),'CHECKPOINT_LINK_OR_SCOPE');
            previous=hash(wire);
        }
        let status='HOLD_UNCERTAIN';
        if (lines.length===2) status='HOLD_AUTHENTICATED_CONSUMPTION';
        else if(v8StorageCondition==='ABSENT_READY') status='READY';
        return {status,v8StorageCondition,authenticatedEntries:lines.length,retryAllowed:status==='READY'};
    } catch (error) {
        return {status:'HOLD_JOURNAL_REJECTED',v8StorageCondition,retryAllowed:false};
    }
}

if (command==='fixture') issueFixtures();
else if (command==='observe') process.stdout.write(JSON.stringify(observe()));
else throw new Error('Require a bounded fixture action');
