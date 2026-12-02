'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');
const {spawnSync} = require('node:child_process');

const schema = 'BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1';
const keyPin = '04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5';
const movePin = '30c51890429b88366d4931ba78a568e14f4afbf6d4b13a2941e862312f74cf3b';
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const serialize = row => Buffer.from(JSON.stringify(row) + '\n');

function need(condition, reason) {
    if (!condition) throw Error(reason);
}

function checked(file, pin) {
    const raw = fs.readFileSync(file);
    need(hash(raw) === pin, 'PJSR_BOOTSTRAP_SOURCE_PIN');
    return raw;
}

const keyPath = path.join(path.dirname(__dirname), 'BKL046-MARS-PJSR-chiave-servizio-v370', 'chiave.cjs');
const source = new Module(keyPath, module);
source.filename = keyPath;
source._compile(checked(keyPath, keyPin).toString('utf8'), keyPath);
const {bindKeyCustody} = source.exports;

function equalIdentity(before, after) {
    return ['dev', 'ino', 'size', 'mtimeNs', 'birthtimeNs', 'nlink'].every(key => before[key] === after[key]);
}

function stableRead(file) {
    const before = fs.lstatSync(file, {bigint: true});
    need(before.isFile() && before.nlink === 1n && before.size > 0n && before.size <= 50000n &&
         fs.realpathSync.native(file).toLowerCase() === file.toLowerCase(), 'PJSR_BOOTSTRAP_FILE');
    const fd = fs.openSync(file, 'r');
    try {
        need(equalIdentity(before, fs.fstatSync(fd, {bigint: true})), 'PJSR_BOOTSTRAP_DRIFT');
        const raw = fs.readFileSync(fd);
        need(BigInt(raw.length) === before.size && equalIdentity(before, fs.fstatSync(fd, {bigint: true})) &&
             equalIdentity(before, fs.lstatSync(file, {bigint: true})), 'PJSR_BOOTSTRAP_DRIFT');
        return raw;
    } finally {
        fs.closeSync(fd);
    }
}

function boundBundle(raw, python, sid) {
    const row = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(raw));
    const {schema: format, serviceSid, publicDer, publicSha256, cipher, cipherSha256} = row;
    need(Object.keys(row).join(',') === 'schema,serviceSid,publicDer,publicSha256,cipher,cipherSha256' &&
         format === schema && serviceSid === sid && serialize(row).equals(raw), 'PJSR_BOOTSTRAP_RECORD');
    const der = Buffer.from(publicDer, 'base64');
    const blob = Buffer.from(cipher, 'base64');
    need(der.toString('base64') === publicDer && blob.toString('base64') === cipher &&
         hash(der) === publicSha256 && hash(blob) === cipherSha256, 'PJSR_BOOTSTRAP_CONTENT_PIN');
    const pub = crypto.createPublicKey({key: der, type: 'spki', format: 'der'});
    need(pub.asymmetricKeyType === 'ed25519', 'PJSR_BOOTSTRAP_PUBLIC_TYPE');
    const key = bindKeyCustody({python, sid, publicKeySha256: publicSha256}).open(blob, cipherSha256);
    const challenge = crypto.randomBytes(32);
    need(crypto.verify(null, challenge, pub, crypto.sign(null, challenge, key)), 'PJSR_BOOTSTRAP_KEY_PROOF');
    return {publicSha256, bundleSha256: hash(raw)};
}

function newBundle(python, sid) {
    const {privateKey, publicKey} = crypto.generateKeyPairSync('ed25519');
    const der = publicKey.export({type: 'spki', format: 'der'});
    const publicSha256 = hash(der);
    const blob = bindKeyCustody({python, sid, publicKeySha256: publicSha256}).seal(privateKey);
    return serialize({schema, serviceSid: sid, publicDer: der.toString('base64'), publicSha256,
                      cipher: blob.toString('base64'), cipherSha256: hash(blob)});
}

function noReplace(python, from, to) {
    const helper = path.join(__dirname, 'pubblica-esclusivo.py');
    const raw = checked(helper, movePin);
    const boot = 'import sys; p=sys.argv[1]; b=bytes.fromhex(sys.argv[2]); sys.argv=[p,*sys.argv[3:]]; exec(compile(b,p,"exec"))';
    const result = spawnSync(python, ['-I', '-B', '-S', '-c', boot, helper, raw.toString('hex'), from, to],
                             {windowsHide: true, shell: false, timeout: 5000, maxBuffer: 8192});
    need(!result.error && [0, 10].includes(result.status), 'PJSR_BOOTSTRAP_MOVE');
    return result.status === 0;
}

function initialize(directory, python, sid) {
    const resolved = fs.realpathSync.native(directory);
    need(fs.lstatSync(directory).isDirectory() && resolved.toLowerCase() === directory.toLowerCase(),
         'PJSR_BOOTSTRAP_DIRECTORY');
    const target = path.join(resolved, 'bootstrap.dpapi.json');
    try {
        return {created: false, ...boundBundle(stableRead(target), python, sid)};
    } catch (error) {
        if (error.code !== 'ENOENT') throw error;
    }
    const raw = newBundle(python, sid);
    const expected = boundBundle(raw, python, sid);
    const temporary = path.join(resolved, '.sealed-' + crypto.randomBytes(16).toString('hex') + '.tmp');
    const fd = fs.openSync(temporary, 'wx');
    let placed = false;
    try {
        try {
            fs.writeFileSync(fd, raw);
            fs.fsyncSync(fd);
        } finally {
            fs.closeSync(fd);
        }
        placed = noReplace(python, temporary, target);
        const actual = boundBundle(stableRead(target), python, sid);
        if (placed) need(actual.bundleSha256 === expected.bundleSha256, 'PJSR_BOOTSTRAP_READBACK');
        return {created: placed, ...actual};
    } finally {
        if (!placed) fs.unlinkSync(temporary);
    }
}

module.exports = {initialize};
