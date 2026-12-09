'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const vm = require('node:vm');
const request = JSON.parse(fs.readFileSync(0, 'utf8'));
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const script = Buffer.from(request.script, 'base64').toString('utf8');
assert(script.startsWith('#engine ECMA6\n'));
const check = { hashes: 0, imageOpens: 0, imageCloses: 0, pipeCloses: 0, reads: 0 };
const evidence = [];

class CryptographicHash {
    constructor(id) {
        assert.equal(id, 256, 'FIXTURE_SHA256_SELECTOR');
    }
    hash(raw) {
        check.hashes++;
        return { toHex: () => sha(raw) };
    }
}
if (request.exposeStaticEnum) CryptographicHash.SHA256 = 256;

class File {
    static readFile(path) { check.reads++; return fs.readFileSync(path); }
    openForReadWrite(endpoint) {
        assert([request.liveEndpoint, request.receiptEndpoint].includes(endpoint));
        this.endpoint = endpoint;
        this.isOpen = true;
        this.seq = 0;
    }
    write(raw) {
        assert(this.isOpen);
        const row = JSON.parse(raw);
        assert.equal(row.seq, ++this.seq);
        let reply;
        if (this.endpoint === request.liveEndpoint) {
            assert.deepEqual(row.scope, request.scope);
            assert(['check', 'profile', 'close'].includes(row.action));
            reply = { requestSha256: sha(raw), schema: row.schema, seq: row.seq, token: request.token };
        } else {
            evidence.push(row);
            reply = { schema: row.schema, seq: row.seq, requestSha256: sha(raw) };
            if (row.kind === 'complete') reply.receiptSha256 = 'f'.repeat(64);
        }
        const bytes = Buffer.from(JSON.stringify(reply));
        this.pending = Buffer.concat([Buffer.from(bytes.length.toString(16).padStart(4, '0')), bytes]);
    }
    read(_, size) {
        assert(this.isOpen && this.pending.length >= size);
        const data = this.pending.subarray(0, size);
        this.pending = this.pending.subarray(size);
        return data;
    }
    close() { this.isOpen = false; check.pipeCloses++; }
}

const ImageWindow = { open(path, id, hints, acquire) {
    assert.deepEqual([id, hints, acquire], ['', 'no-normalize non-interactive verbosity 0', true]);
    check.imageOpens++;
    const item = request.views[path];
    return [{ hasAstrometricSolution: true, mainView: { image: { width: item.width, height: item.height,
        numberOfChannels: 1, isReal: true, sample: (x, y) => item.samples[`${x},${y}`] } },
    imageToCelestial(x, y) { const [ra, dec] = item.world[`${x},${y}`]; return { x: ra, y: dec }; },
    forceClose() { check.imageCloses++; } }];
} };
const CoreApplication = { instance: request.profile.slot, automationMode: true, versionMajor: 1,
    versionMinor: 9, versionRelease: 6, configDirPath: request.profile.configDirectory,
    pid: '4321', otherInstancesRunning: () => false };
const context = { File, ImageWindow, CryptographicHash, CoreApplication, DataType_ByteArray: 1,
    FileInfo: class FileInfo { constructor(path) { this.size = fs.statSync(path).size; } },
    ByteArray: { stringToUTF8: text => Buffer.from(text, 'utf8') } };
let reason = null;
try { vm.runInNewContext(script.slice('#engine ECMA6\n'.length), context); }
catch (error) { reason = error.message; }
console.log(JSON.stringify({ reason, check, evidence }));
