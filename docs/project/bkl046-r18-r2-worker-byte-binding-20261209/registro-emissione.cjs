'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const cp=require('node:child_process');

const protocol='DSG_R18_RQ_LIVE_CONSUMPTION_FIXTURE_V1';
const encode=value=>Buffer.from(JSON.stringify(value,Object.keys(value).sort()));
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const worker='O:/BKL046-R18-R2-Custodia-Registro-Consumo-20261209/collauda.py';
const workerPin='3aeee569c0f38ca86701578f2db08d8b3dfb72c6144f79569348d9746274399b';
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const pythonPin='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';

function proof(body,key) {
    const wire=encode(body);
    return Buffer.concat([Buffer.from('{"body":'),wire,
        Buffer.from(',"signature":"'+crypto.sign(null,wire,key).toString('base64')+'"}')]);
}

function file(context,leaf) {
    return path.join(context.folder,leaf);
}

function namedIdentity(profile) {
    const canonical=fs.realpathSync.native(profile.folder);
    assert(profile.folder===canonical && path.isAbsolute(canonical)
           && path.basename(canonical).startsWith('rq-rollback-log-'),'RQ_JOURNAL_PATH');
    const info=fs.lstatSync(file(profile,'journal.log'),{bigint:true});
    assert(info.isFile()&&!info.isSymbolicLink()&&info.nlink===1n,'RQ_JOURNAL_OBJECT');
    return {volume:String(info.dev),inode:String(info.ino)};
}

function enroll(profile) {
    const {publicKey, privateKey}=crypto.generateKeyPairSync('ed25519');
    const context={...profile,namedIdentity:namedIdentity(profile),
        publicKey:publicKey.export({format:'der',type:'spki'}).toString('base64')};
    return {context,write(anchor,batch,syncWrite) {
        const first=proof({batch,contextSha256:anchor,previous:null,protocol,sequence:0,state:'ENROLLED'},privateKey);
        const consumed=proof({batch,contextSha256:anchor,previous:hash(first),protocol,sequence:1,state:'CONSUMED'},privateKey);
        syncWrite(file(context,'journal.log'),Buffer.concat([first,Buffer.from('\n')]),'r+');
        syncWrite(file(context,'consume-envelope'),consumed,'wx');
    }};
}

function captureWorker(sourcePath=worker) {
    const source=fs.readFileSync(sourcePath);
    assert.equal(hash(source),workerPin,'RQ_JOURNAL_WORKER_PIN');
    const text=source.toString('ascii');
    assert(Buffer.from(text,'ascii').equals(source),'RQ_JOURNAL_WORKER_ENCODING');
    const program='import sys\n__file__=sys.argv.pop(1)\n'+text;
    return (profile,action,role,input)=>{
        assert.equal(hash(fs.readFileSync(python)),pythonPin,'RQ_JOURNAL_PYTHON_PIN');
        const args=['-I','-S','-B','-c',program,sourcePath,action,profile.folder,profile[role]];
        const call=cp.spawnSync(python,args,{input,timeout:6000,maxBuffer:16384});
        assert.equal(call.status,0,'RQ_JOURNAL_WORKER');
        return JSON.parse(call.stdout);
    };
}

function readWorker(profile,action,role,input) {
    return captureWorker()(profile,action,role,input);
}

function verify(profile,anchor,batch) {
    const packet=readWorker(profile,'read','rqSid');
    assert(encode(namedIdentity(profile)).equals(encode(profile.namedIdentity)),'RQ_JOURNAL_NAMED_IDENTITY');
    assert.equal(packet.volume,profile.workerIdentity.volume,'RQ_JOURNAL_VOLUME');
    assert.equal(packet.inode,profile.workerIdentity.inode,'RQ_JOURNAL_ID');
    const raw=Buffer.from(packet.bytes,'base64');
    assert(raw.toString('base64')===packet.bytes,'RQ_JOURNAL_ENCODING');
    return {raw,state:validate(profile,anchor,batch,raw)};
}

function validate(profile,anchor,batch,raw) {
    const der=Buffer.from(profile.publicKey,'base64');
    const pub=crypto.createPublicKey({type:'spki',format:'der',key:der});
    assert(pub.asymmetricKeyType==='ed25519'&&pub.export({type:'spki',format:'der'}).toString('base64')===profile.publicKey,
        'RQ_JOURNAL_PUBLIC_KEY');
    const text=raw.toString('ascii');
    assert(raw.equals(Buffer.from(text,'ascii'))&&raw.length>0&&raw.length<=4096&&text.endsWith('\n'),'RQ_JOURNAL_FRAME');
    const lines=text.slice(0,-1).split('\n');
    assert(lines.length<=2,'RQ_JOURNAL_SEQUENCE');
    let previous=null;
    for (const [sequence,line] of lines.entries()) {
        const entry=JSON.parse(line);
        const body=encode(entry.body);
        const expected={batch,contextSha256:anchor,previous,protocol,sequence,state:sequence===0?'ENROLLED':'CONSUMED'};
        assert.equal(line,'{"body":'+body.toString('ascii')+',"signature":"'+entry.signature+'"}');
        assert(body.equals(encode(expected)),'RQ_JOURNAL_CONTEXT_OR_SEQUENCE');
        const signature=Buffer.from(entry.signature,'base64');
        assert(signature.length===64&&signature.toString('base64')===entry.signature&&crypto.verify(null,body,pub,signature),
            'RQ_JOURNAL_SIGNATURE');
        previous=hash(Buffer.from(line,'ascii'));
    }
    return lines.length===2?'CONSUMED':'ENROLLED';
}

function consume(profile,anchor,batch) {
    const before=verify(profile,anchor,batch);
    assert.equal(before.state,'ENROLLED','RQ_JOURNAL_ALREADY_CONSUMED');
    const leaf=fs.readFileSync(file(profile,'consume-envelope'));
    assert(leaf.length>0&&leaf.length<=1000,'RQ_JOURNAL_CONSUMPTION_LENGTH');
    const line=Buffer.concat([leaf,Buffer.from('\n')]);
    const expected=Buffer.concat([before.raw,line]);
    assert.equal(validate(profile,anchor,batch,expected),'CONSUMED','RQ_JOURNAL_CONSUMPTION');
    assert.equal(readWorker(profile,'append','custodianSid',line).win32,0,'RQ_JOURNAL_APPEND');
    const after=verify(profile,anchor,batch);
    assert(after.raw.equals(expected)&&after.state==='CONSUMED','RQ_JOURNAL_READBACK');
}

module.exports={enroll,verify,consume,captureWorker};
