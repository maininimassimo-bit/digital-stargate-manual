'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');

const base = 'O:/BKL046-MARS-custodia-v12';
const staging = path.resolve(base, 'staging');
const protectedRoot = path.resolve('C:/Program Files/DSG-MARS-UI-v12');
const plan = path.join(staging, 'BKL046-MARS-roundtrip-qualifica-runtime-v10');
const reviewRoot = path.join(base, 'verbali-sequenza-1');
const ws = path.resolve(process.argv[2]);
assert.equal(process.platform, 'win32');
assert.equal(process.env.COMPUTERNAME?.toUpperCase(), 'DSG-SHARED');
const hash = raw => crypto.createHash('sha256').update(raw).digest('hex');
const canonical = value => Array.isArray(value) ? '[' + value.map(canonical).join(',') + ']' :
    value !== null && typeof value === 'object' ?
        '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}' :
        JSON.stringify(value);

function checked(file, pin, size) {
    const target = path.resolve(file);
    const st = fs.lstatSync(target);
    assert(st.isFile() && !st.isSymbolicLink() && st.nlink === 1, target);
    assert.equal(fs.realpathSync.native(target).toLowerCase(), target.toLowerCase(), target);
    if (size !== undefined) assert.equal(st.size, size, target);
    const raw = fs.readFileSync(target);
    assert.equal(raw.length, st.size, target);
    assert.equal(hash(raw), pin, target);
    return raw;
}

const inventoryPin = 'f046d94b7ca54b50ddb929b0ee5cacab0ddcc731f79a80c38eb5b0125431c0da';
const inventory = JSON.parse(checked(path.join(staging, 'inventory.json'), inventoryPin));
assert.equal(inventory.schema, 'BKL046_MARS_PROTECTED_PROGRAM_V1');
assert.equal(inventory.files.length, 2500);
const pins = new Map();
for (const item of inventory.files) {
    assert(typeof item.path === 'string' && item.path.split('/').every(part => /^[\w.@+-]+$/.test(part) &&
           part !== '.' && part !== '..'));
    const key = item.path.toLowerCase();
    assert(!pins.has(key));
    checked(path.join(staging, item.path), item.sha256, item.bytes);
    pins.set(key, item);
}
const summary = JSON.parse(checked(path.join(plan, 'piani/consegna-revisione.json'),
    '29336428c4aa987a36db4a20e7895902477f2f9dacd3522d1b51bc60051a9cdf'));
const planned = summary.runs.find(run => run.sequence === 1);
const inputs = path.join(plan, 'piani/avvio-1');
assert.equal(planned.manifestSha256, 'ced13e707fdc3e5e184802916d168c2d8543e10aff2df1b7fb2834e63d28ce33');
const manifest = JSON.parse(checked(path.join(inputs, 'launcher-manifest.json'), planned.manifestSha256));
const configFile = path.join(inputs, 'python-deployment.json');
const config = JSON.parse(checked(configFile, planned.configurationSha256));
const runtime = JSON.parse(checked(path.join(plan, 'rilettura-2/manifest-runtime.json'), summary.runtimeManifestSha256));
assert.equal(manifest.runtimeManifestSha256, summary.runtimeManifestSha256);
assert.deepEqual([manifest.sources.length, manifest.installed.length], [82, 8]);
for (const item of manifest.sources) {
    const rel = path.relative(protectedRoot, path.resolve(item.path)).split(path.sep).join('/');
    const staged = pins.get(rel.toLowerCase());
    assert(staged && staged.bytes === item.bytes && staged.sha256 === item.sha256, rel);
}
const operative = path.join(plan, 'operativo.cjs');
checked(operative, '4bc4a592f74623b04238960495f099d4b4825d19425b5ff4db5ab5321a527bfb');
const preflight = require(operative);
preflight.verifyFiles(manifest.installed, [process.execPath, summary.python], ['c:', 'k:'], preflight.readInstalled);
function stagedPath(file) {
    const relative = path.relative(protectedRoot, path.resolve(file));
    assert(relative && !relative.startsWith('..') && !path.isAbsolute(relative));
    return path.join(staging, relative);
}
const stagedTools = {root:stagedPath(runtime.custodianTools.root), files:runtime.custodianTools.files.map(item=>{
    const file = stagedPath(item.path);
    const relative = path.relative(staging, file).split(path.sep).join('/');
    const staged = pins.get(relative.toLowerCase());
    assert(staged && staged.bytes === item.bytes && staged.sha256 === item.sha256, relative);
    return {...item,path:file};
})};
preflight.verifyRuntime({...runtime,custodianTools:stagedTools}, summary.python);

const subjectBytes = checked(path.join(inputs, 'subject.json'), planned.subjectSha256);
const subject = JSON.parse(subjectBytes);
const subjectRaw = Buffer.from(canonical(subject));
assert.deepEqual(subjectBytes, Buffer.concat([subjectRaw, Buffer.from([10])]));
const subjectSha256 = '5edc345c1169600a29b19202fd6ea67d35925f554bc7028d31e4e669a29a47d2';
assert.equal(hash(subjectRaw), subjectSha256);
assert.equal(subject.host, 'DSG-SHARED');
assert.equal(subject.operation, manifest.operation);
assert.equal(subject.launcherSha256, planned.manifestSha256);

function readRole(role, publicPin, packetPin) {
    const publicText = checked(path.join(reviewRoot, role + '.pub'), publicPin).toString('utf8').trim();
    const publicKey = crypto.createPublicKey({key: Buffer.from(publicText, 'base64'), format: 'der', type: 'spki'});
    assert.equal(publicKey.asymmetricKeyType, 'ed25519');
    assert.equal(publicKey.export({format: 'der', type: 'spki'}).toString('base64'), publicText);
    const raw = checked(path.join(reviewRoot, role + '-1.json'), packetPin);
    const packet = JSON.parse(raw);
    assert.deepEqual(raw, Buffer.from(canonical(packet)));
    return {publicText, publicKey, packet, digest: hash(raw)};
}
const arb = readRole('ARB', 'd6aa93956d915605c482cf7f712e7ead1a42fd1c26e45e8ba04a8cd27fde5bc6',
    '843a961a67ac3bb3d47c21f79e30332b33338456b16e71e6bbe72bda6de5c49b');
const rq = readRole('RQ', 'ba7b13891e074f161c27b6728d9939ce64fef6d423d439217a766f21fea797ab',
    'fdda89bb2cb6aaab58776136b968d86176c886bd3d796fc9e6095576b3ef2cc8');
assert.notEqual(arb.publicText, rq.publicText);
const approved = {schema:'MARS_FORMAT_REVIEW_V1', operation:manifest.operation, decision:'APPROVED', subjectSha256};
assert.deepEqual(arb.packet.body, {...approved, role:'ARB'});
assert.deepEqual(rq.packet.body, {...approved, role:'RQ', arbSha256:arb.digest});
for (const review of [arb, rq]) {
    const signature = Buffer.from(review.packet.signature, 'base64');
    assert(signature.length === 64 && signature.toString('base64') === review.packet.signature);
    assert(crypto.verify(null, Buffer.from(canonical(review.packet.body)), review.publicKey, signature));
    assert(!crypto.verify(null, Buffer.from(canonical({...review.packet.body, decision:'REJECTED'})),
        review.publicKey, signature));
}

function simpleDirectory(input) {
    const name = path.resolve(input);
    assert(fs.lstatSync(name).isDirectory());
    assert.equal(fs.realpathSync.native(name).toLowerCase(), name.toLowerCase());
    return name;
}
const claims = fs.lstatSync(simpleDirectory(summary.claimsRoot), {bigint:true});
const claimsIdentity = [claims.dev, claims.ino, claims.birthtimeNs].map(String).join(':');
assert.equal(claimsIdentity, summary.claimsIdentity);
simpleDirectory(summary.outputRoot);
simpleDirectory(config.workRoot);
const storageCheck = "import json, os, sys; c=json.load(open(sys.argv[1], encoding='utf8')); s=os.lstat(c['workRoot']); assert [s.st_dev, s.st_ino, s.st_birthtime_ns]==c['storagePin']";
execFileSync(summary.python, ['-I', '-S', '-B', '-c', storageCheck, configFile], {windowsHide:true, timeout:12000});
const powershell = 'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe';
const scripts = [
    [path.join(ws, 'attiva.ps1'), 'bec9a68edb67fb3cee10259c4c24174407bdd4fe6b2c559e870927ea4112643b'],
    [path.join(base, 'installa-custodia.ps1'), 'aa5f22410e7e9ccb62aba9b008edd7e94074d7dd4e1c41b9dbfa3f62b5ddb1df'],
    [path.join(base, 'installa-controllo-v12.ps1'), '54fbca933699768c5b9ee1be54aaea3c586bf1a4013cc0fa2564763ccf4121f6'],
];
for (const [file, pin] of scripts) {
    checked(file, pin);
    const source = `$ErrorActionPreference='Stop'
        $tokens=$null; $errors=$null
        [void][System.Management.Automation.Language.Parser]::ParseFile('${file}',[ref]$tokens,[ref]$errors)
        if(@($errors).Count){throw 'MARS_V12_PS51_SYNTAX'}`;
    execFileSync(powershell, ['-NoProfile', '-NonInteractive', '-EncodedCommand',
        Buffer.from(source, 'utf16le').toString('base64')], {windowsHide:true, timeout:12000});
}
const state = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state';
const activeObserved = fs.existsSync(path.join(state, 'active.json'));
console.log(JSON.stringify({schema:'BKL046_MARS_V12_EXACT_NON_ISSUING_PREFLIGHT_V1',
    host:process.env.COMPUTERNAME, inventoryPin, stagedFiles:pins.size, launcherSources:manifest.sources.length,
    installedPins:manifest.installed.length, ps51Parsed:scripts.length, subjectSha256, arb:arb.digest, rq:rq.digest,
    bothSignaturesVerified:true, rejectedAlteredBodies:true, boundClaimsDirectory:true, outputDirectoryPresent:true,
    boundWorkDirectory:true, runtimeFiles:Object.fromEntries(Object.entries(runtime).map(([name,value])=>[name,value.files.length])),
    activeObserved, programInstalled:fs.existsSync(protectedRoot),
    controlInstalled:fs.existsSync('C:/Program Files/DSG-MARS-UI-control-v12'),
    diskFreeBytes:Object.fromEntries(['C:/','K:/','O:/'].map(volume=>{
        const stat=fs.statfsSync(volume,{bigint:true});
        return [volume,(stat.bsize*stat.bavail).toString()];
    })),
    enrollmentIssued:false, nativeAdmissionRequested:false, startedPixInsight:false}, null, 2));

