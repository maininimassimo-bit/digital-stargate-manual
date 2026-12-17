'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const crypto = require('node:crypto');
const {spawnSync} = require('node:child_process');

const workspace = path.resolve('C:/Users/DSGSetup/Documents/ChatGPT/ADR/BKL046-MARS-v12-attivazione-unica-20261203');
const program = path.resolve('C:/Program Files/DSG-MARS-UI-v12');
const control = path.resolve('C:/Program Files/DSG-MARS-UI-control-v12');
const powershell = 'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe';
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const hex = /^[a-f0-9]{64}$/;
const protectedNames = ['arb.json', 'deployment.json', 'launcher-manifest.json', 'operator.json',
    'production-anchor.json', 'python-deployment.json', 'rq.json', 'runtime-manifest.json',
    'subject.json', 'trust.json'];

function directory(input) {
    const target = path.resolve(input);
    const stat = fs.lstatSync(target);
    assert(stat.isDirectory() && !stat.isSymbolicLink(), 'MARS_V12_HANDOFF_DIRECTORY');
    assert.equal(fs.realpathSync.native(target).toLowerCase(), target.toLowerCase(), 'MARS_V12_HANDOFF_DIRECTORY');
    return target;
}

function read(file, limit) {
    const name = path.resolve(file);
    const before = fs.lstatSync(name, {bigint:true});
    const identity = st => [st.dev,st.ino,st.birthtimeNs,st.mtimeNs,st.size,st.nlink].join(':');
    assert(before.isFile() && before.nlink === 1n && before.size > 0n && before.size <= BigInt(limit),
        'MARS_V12_HANDOFF_FILE');
    assert.equal(fs.realpathSync.native(name).toLowerCase(), name.toLowerCase(), 'MARS_V12_HANDOFF_FILE');
    const fd = fs.openSync(name, 'r');
    try {
        assert.equal(identity(fs.fstatSync(fd,{bigint:true})), identity(before), 'MARS_V12_HANDOFF_DRIFT');
        const result = fs.readFileSync(fd);
        assert(BigInt(result.length) === before.size, 'MARS_V12_HANDOFF_SIZE');
        for (const stat of [fs.fstatSync(fd,{bigint:true}),fs.lstatSync(name,{bigint:true})]) {
            assert.equal(identity(stat), identity(before), 'MARS_V12_HANDOFF_DRIFT');
        }
        return result;
    } finally {
        fs.closeSync(fd);
    }
}

const unprotect = `
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Add-Type -AssemblyName System.Security
$m=[IO.MemoryStream]::new()
$a=$null
$b=$null
try {
    [Console]::OpenStandardInput().CopyTo($m)
    $a=$m.ToArray()
    if($a.Length -lt 1 -or $a.Length -ge 8192){throw 'DPAPI_SIZE'}
    $b=[Security.Cryptography.ProtectedData]::Unprotect($a,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
    [Console]::OpenStandardOutput().Write($b,0,$b.Length)
} finally {
    if($null -ne $a){[Array]::Clear($a,0,$a.Length)}
    if($null -ne $b){[Array]::Clear($b,0,$b.Length)}
    $buf=$m.GetBuffer()
    [Array]::Clear($buf,0,$buf.Length)
    $m.Dispose()
}
`;

function runPowerShell(script, input) {
    const modules='C:/Windows/System32/WindowsPowerShell/v1.0/Modules';
    const env={...process.env,PSModulePath:modules};
    return spawnSync(powershell,['-NoProfile','-NonInteractive','-EncodedCommand',
        Buffer.from(script,'utf16le').toString('base64')],{
        encoding:'buffer',input,timeout:12000,maxBuffer:16384,windowsHide:true,env
    });
}

function scopeFromToken() {
    assert.equal(process.platform,'win32','MARS_V12_HANDOFF_HOST');
    assert.equal(os.hostname().toUpperCase(),'DSG-SHARED','MARS_V12_HANDOFF_HOST');
    const report=runPowerShell(`
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[ordered]@{
    account=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    localData=[Environment]::GetFolderPath([Environment+SpecialFolder]::LocalApplicationData)
} | ConvertTo-Json -Compress
`);
    assert(!report.error && report.status===0 && report.stdout?.length,'MARS_V12_HANDOFF_TOKEN');
    const token=JSON.parse(report.stdout.toString('utf8'));
    assert.equal(token.account.toUpperCase(),'DSG-SHARED\\DSGSETUP','MARS_V12_HANDOFF_ACCOUNT');
    return Object.freeze({host:os.hostname().toUpperCase(),localData:directory(token.localData)});
}

function unwrap(encrypted, expectedPublic) {
    const reply=runPowerShell(unprotect,encrypted);
    try {
        if(reply.error || reply.status!==0 || !reply.stdout?.length) throw Error('MARS_V12_HANDOFF_DPAPI');
        const key=crypto.createPrivateKey({key:reply.stdout,format:'der',type:'pkcs8'});
        assert.equal(key.asymmetricKeyType,'ed25519','MARS_V12_HANDOFF_KEY_TYPE');
        assert.equal(crypto.createPublicKey(key).export({format:'der',type:'spki'}).toString('base64'),
            expectedPublic,'MARS_V12_HANDOFF_OPERATOR');
        return key;
    } finally {
        reply.stdout?.fill(0);
        reply.stderr?.fill(0);
    }
}

function prepare(receiptsPath) {
    const token=scopeFromToken();
    assert(fs.existsSync(program) && fs.existsSync(control),'MARS_V12_HANDOFF_INSTALL_NOT_PRESENT');
    directory(program);
    directory(control);

    const receiptDir=directory(receiptsPath);
    assert.equal(path.dirname(receiptDir).toLowerCase(),workspace.toLowerCase(),'MARS_V12_HANDOFF_RECEIPT_SCOPE');
    assert(/^ricevute-[a-f0-9]{32}$/.test(path.basename(receiptDir)),'MARS_V12_HANDOFF_RECEIPT_SCOPE');
    const receipt=JSON.parse(read(path.join(receiptDir,'iscrizione.json'),16384));
    const installed=JSON.parse(read(path.join(receiptDir,'controllo.json'),16384).toString('utf8').replace(/^\uFEFF/,''));
    assert(installed.installed && receipt.sequence===1 && installed.sequence===1 &&
        hex.test(receipt.publicationSha256) && installed.publicationSha256===receipt.publicationSha256 &&
        installed.anchorSha256===receipt.anchorSha256,'MARS_V12_HANDOFF_RECEIPT');
    const source=directory(receipt.source);
    assert.equal(path.dirname(source).toLowerCase(),path.resolve('O:/BKL046-MARS-custodia-v12').toLowerCase(),
        'MARS_V12_HANDOFF_SOURCE_SCOPE');
    assert(/^iscrizione-v12-[a-f0-9]{32}$/.test(path.basename(source)),'MARS_V12_HANDOFF_SOURCE_SCOPE');
    const indexRaw=read(path.join(source,'publication.json'),16384);
    assert.equal(hash(indexRaw),receipt.publicationSha256,'MARS_V12_HANDOFF_PUBLICATION');
    const index=JSON.parse(indexRaw);
    assert(index.schema==='BKL046_MARS_PROTECTED_ACTIVATION_V1' && index.sequence===1,'MARS_V12_HANDOFF_INDEX');
    assert.deepEqual(Object.keys(index.files).sort(),protectedNames);
    const packets=new Map();
    for (const name of protectedNames) {
        const raw=read(path.join(control,name),8*1024*1024);
        assert.equal(hash(raw),index.files[name],'MARS_V12_HANDOFF_PROTECTED_READBACK');
        packets.set(name,raw);
    }
    const anchor=JSON.parse(packets.get('production-anchor.json'));
    const trust=JSON.parse(packets.get('trust.json'));
    const deployment=JSON.parse(packets.get('deployment.json')).body;
    const grant=JSON.parse(packets.get('operator.json')).body;
    assert.equal(index.files['production-anchor.json'],receipt.anchorSha256,'MARS_V12_HANDOFF_ANCHOR');
    assert.equal(anchor.trustSha256,index.files['trust.json'],'MARS_V12_HANDOFF_TRUST');
    assert.equal(anchor.subjectSha256,'5edc345c1169600a29b19202fd6ea67d35925f554bc7028d31e4e669a29a47d2',
        'MARS_V12_HANDOFF_SUBJECT');
    assert.equal(anchor.subjectSha256,index.files['subject.json'],'MARS_V12_HANDOFF_SUBJECT');
    assert.equal(anchor.manifestSha256,index.files['launcher-manifest.json'],'MARS_V12_HANDOFF_MANIFEST');
    assert.equal(deployment.sessionNonce,anchor.sessionNonce,'MARS_V12_HANDOFF_SESSION');
    assert.equal(grant.sessionNonce,anchor.sessionNonce,'MARS_V12_HANDOFF_SESSION');
    assert.equal(grant.enrollmentSha256,index.files['deployment.json'],'MARS_V12_HANDOFF_GRANT');
    assert.equal(deployment.operatorPublic,trust.operator,'MARS_V12_HANDOFF_OPERATOR');
    assert(grant.notBeforeMs===deployment.notBeforeMs && grant.expiresAtMs===deployment.expiresAtMs &&
        receipt.expiresAtMs===deployment.expiresAtMs && grant.notBeforeMs<=Date.now() && Date.now()<grant.expiresAtMs,
        'MARS_V12_HANDOFF_EXPIRY');

    const vault=directory(receipt.operatorVault);
    assert.equal(path.dirname(vault).toLowerCase(),token.localData.toLowerCase(),
        'MARS_V12_HANDOFF_VAULT');
    assert(/^DSG-MARS-UI-v12-operator-[a-f0-9]{32}$/.test(path.basename(vault)),'MARS_V12_HANDOFF_VAULT');
    const bootstrap=path.join(program,'bootstrap-custodia.cjs');
    assert.equal(hash(read(bootstrap,65536)),'25aaae6c4f12cd78f20a7e1cdab96fd55d38306feb43a059e4c5d7b64222718d',
        'MARS_V12_HANDOFF_BOOTSTRAP');
    const app=require(bootstrap).load({
        expectedInventorySha256:'f046d94b7ca54b50ddb929b0ee5cacab0ddcc731f79a80c38eb5b0125431c0da'
    });
    assert(app.ownerProtected && app.verifiedFiles===2500,'MARS_V12_HANDOFF_CUSTODY');
    const privateKey=unwrap(read(path.join(vault,'operator.dpapi'),8191),trust.operator);
    let begun=false;
    const evidence=Object.freeze({sequence:1,subjectSha256:anchor.subjectSha256,
        publicationSha256:receipt.publicationSha256,protectedFiles:protectedNames.length,
        expiresAtMs:grant.expiresAtMs,operatorKeyMatched:true,admissionRequested:false});
    return Object.freeze({evidence,begin(){
        assert(!begun && Date.now()<grant.expiresAtMs,'MARS_V12_HANDOFF_START');
        begun=true;
        return app.beginReview({operatorPrivate:privateKey});
    }});
}

module.exports={prepare,scopeFromToken,unwrap};

