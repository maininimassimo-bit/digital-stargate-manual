'use strict';

const assert=require('node:assert/strict');
const cp=require('node:child_process');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const dir='O:/BKL046-API-probe-R4-Autorita-Comune-R18-R2-20261208';
const source=path.join(dir,'collauda.cjs');
const raw=fs.readFileSync(source);
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
assert.equal(hash(raw),'bc264a56ce3631b76ba1a21228e50ecb5fbd67b51c9dfa30c481375653505c26');
assert.equal(hash(fs.readFileSync(path.join(dir,'common_review.cjs'))),
    'e0c4e39e839a9bc3951f1a77d451304463b272b9a916a7dcf65b9d16a655f8f6');
assert.equal(hash(fs.readFileSync(path.join(dir,'protected_entry.cjs'))),
    'f55d58c1b882bf02a915113253f92b9108808218f9a7162c0d1972e99509a0ac');
const text=raw.toString('utf8');
const anchor='const checks=[];';
assert.equal(text.split(anchor).length,2);
const common=require('node:module').createRequire(source);
const tail=[
    'assert.throws(()=>prepareCommonCandidate(rawPolicy,input),/TRUST_ANCHOR_REQUIRED/);',
    'const good=assemble(input);',
    'assert.throws(()=>assemble({...input,signedRqRaw:Buffer.from("{}")}),/F06_AUTHORITY_FIELDS/);',
    'return good;',
    '})',
].join('\n');
const assembleFixture=vm.runInThisContext('(function(require){'+text.slice(0,text.indexOf(anchor))+tail);
const result=assembleFixture(common);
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