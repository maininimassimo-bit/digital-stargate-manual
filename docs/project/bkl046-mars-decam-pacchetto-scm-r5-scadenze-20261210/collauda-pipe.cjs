'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const {createRequire}=require('node:module');
const {setTimeout:wait}=require('node:timers/promises');
const vm=require('node:vm');
const path=require('node:path');
const previous=path.resolve(__dirname,'../BKL046-MARS-DECam-Trasporto-Sessione-V4-20261210/collauda.cjs');
const source=fs.readFileSync(previous);
assert.equal(createHash('sha256').update(source).digest('hex'),
    '0f6191a17c7af6c438875b1ae884f6567fdc1b9d3e2d27cd433aca6e86b7547b');
let code=source.toString('utf8').replace(/\r\n/g,'\n');
function replace(from,to){
    assert.equal(code.split(from).length,2);
    code=code.replace(from,to);
}
replace("require('./trasporto.cjs')",
    "require('../BKL046-MARS-DECam-Legame-SCM-V4-20261210/trasporto.cjs')");
replace("path.join(__dirname, 'fixture.py')","localFixture");
replace('const timeout = setTimeout(() => server.kill(), 24000);','const timeout = setTimeout(() => server.kill(), 85000);');
replace('        const acknowledgements = [];',`
        const scopeForBroker={...scope,slot:program.slot,currentSha256:lease.currentSha256,
            r4ManifestSha256:lease.r4ManifestSha256};
        const issuance=Date.now();
        const job={notBeforeMs:issuance,expiresAtMs:issuance+60000,authorityExpiresAtMs:issuance+165000};
        server.stdin.write(JSON.stringify({bridgePid:transport.pid,scope:scopeForBroker,lease,job})+'\\n');
        const acknowledgements = [];`);
replace('        for (const request of [start, close]) {',`        for (const request of [start, close]) {
            if(request.action==='CLOSE_NATURAL') await wait(Math.max(1,job.expiresAtMs-Date.now()+1400));`);
replace('        return { mode, acknowledgements };',
    '        return { mode, acknowledgements, closeAfterJobExpiry:Date.now()>job.expiresAtMs };');
replace("['healthy', 'altered_signature', 'wrong_peer']","['healthy']");
replace('        realNamedPipe: true, signerKeys:', '        realNamedPipe: true, actualLongWait:true, signerKeys:');
replace("const source = bytes.toString('utf8').replace(edge,",
    "const source = fresh(bytes.toString('utf8')).replace(edge,");
function fresh(text){
    const sentinel="...time,expiresAtMs},'operator');";
    assert.equal(text.split(sentinel).length,2);
    return text.replace(sentinel,"...time,notBeforeMs:Date.now()-1,expiresAtMs},'operator');");
}
vm.runInThisContext('(function(require,__dirname,localFixture,wait,fresh){'+code+'\n})',
    {filename:previous})(createRequire(previous),path.dirname(previous),path.join(__dirname,'fixture-scadenze.py'),wait,fresh);