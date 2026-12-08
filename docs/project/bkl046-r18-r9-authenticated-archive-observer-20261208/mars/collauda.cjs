'use strict';

const assert=require('node:assert/strict');
const cp=require('node:child_process');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const source=process.argv[2];
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
const raw=fs.readFileSync(source);
assert.equal(hash(raw),'50681792bed363f608fbbb1f8c883346578500915edc50a0d89755472a8b8336');
const text=raw.toString('utf8');
const end='const work=';
assert.equal(text.split(end).length,2);
const common=require('node:module').createRequire(source);
const assembleFixture=vm.runInThisContext('(function(require,__dirname){'+text.slice(0,text.indexOf(end))+
    'return commonFiles(crypto.generateKeyPairSync("ed25519"),crypto.generateKeyPairSync("ed25519"));\n})');
const result=assembleFixture(common,path.dirname(source));
const files=Object.fromEntries(Object.entries(result.files).map(([leaf,bytes])=>[leaf,bytes.toString('base64')]));
const fixture={scope:'TEST_EPHEMERAL_COMMON_RECEIPTS',subjectSha256:result.subjectSha256,
    files,currentSha256:result.currentSha256,commonTrustSha256:result.commonTrustSha256};
const python='C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
assert.equal(hash(fs.readFileSync(python)),'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
assert.equal(process.env.COMPUTERNAME.toUpperCase(),'DSG-SHARED');
const base=fs.realpathSync(__dirname);
assert.ok(/^O:\\/i.test(base));
const lab=fs.mkdtempSync(path.join(base,'riallineamento-fixture-'));
assert.equal(path.dirname(fs.realpathSync(lab)),base);
try{
    const roots=['a','b'].map(key=>path.join(lab,'replica-riallineata-'+key));
    const build=roots.map(root=>{
        const out=cp.spawnSync(python,['-I','-S','-B',path.join(base,'riallinea.py'),lab,root],
            {input:JSON.stringify(fixture),encoding:'utf8',windowsHide:true,timeout:30000});
        assert.equal(out.status,0,out.stderr);
        return JSON.parse(out.stdout);
    });
    assert.equal(build[0].reportSha256,build[1].reportSha256);
    const out=cp.spawnSync(python,['-I','-S','-B',path.join(base,'verifica.py'),...roots],
        {encoding:'utf8',windowsHide:true,timeout:60000});
    assert.equal(out.status,0,out.stderr);
    console.log(JSON.stringify(JSON.parse(out.stdout),null,2));
}finally{
    const target=fs.realpathSync(lab);
    assert.equal(path.dirname(target),base);
    assert.ok(path.basename(target).startsWith('riallineamento-fixture-'));
    fs.rmSync(target,{recursive:true});
}