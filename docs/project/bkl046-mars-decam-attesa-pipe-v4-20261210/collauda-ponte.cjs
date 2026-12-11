'use strict';

const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { createRequire } = require('node:module');
const path = require('node:path');
const vm = require('node:vm');

const previous = path.resolve(__dirname, '../BKL046-MARS-DECam-Broker-Operatore-V4-20261210/collauda.cjs');
const transportPath = path.join(__dirname, 'trasporto.cjs');
const fixturePath = path.join(__dirname, 'fixture.py');
const raw = readFileSync(previous);
assert.equal(createHash('sha256').update(raw).digest('hex'),
    'a5a51c23cb2ab7d7b5ccf16aacd691a14123f03fa6166ced6b698381f18f9edc');

function replace(source, edge, replacement) {
    assert.equal(source.split(edge).length, 2, 'Pinned bridge fixture boundary differs');
    return source.replace(edge, replacement);
}

function tryBeforeReady(source) {
    source = replace(source, '            assert.deepEqual(await read(), { ready: request.action });\n', '');
    source = replace(source, "            if (mode === 'healthy') {",
        `            const begun = issue(request);
            begun.catch(() => {});
            assert.deepEqual(await read(), { ready: request.action });
            if (mode === 'healthy') {`);
    source = replace(source, 'assert.deepEqual(await issue(request), packet);', 'assert.deepEqual(await begun, packet);');
    source = replace(source, 'await assert.rejects(issue(request), expected);', 'await assert.rejects(begun, expected);');
    return source;
}

let source = raw.toString('utf8').replace(/\r\n/g, '\n');
source = replace(source, "path.resolve(__dirname, '../BKL046-MARS-DECam-Legame-SCM-V4-20261210/trasporto.cjs')",
    'candidatePath');
source = replace(source, "const fixture = path.join(__dirname, 'fixture.py');", 'const fixture = delayFixture;');
source = replace(source, '077ddefb073964b5c210aa424d421ab9cede0f4d973b987aeecd446791c182ba',
    '56446329bfcb95cf400b45da7af9ea1c32482f75b506375930686fd37701058f');
source = replace(source, '1de17e558c77392dc1da6f17834005380a66d03791f2f4316addb1b1eb3ae6da',
    'de9556eb50a8738427062f4b8cd66e7c0c5303f818c844af195d6a4c66afd07d');
source = replace(source, "vm.runInThisContext('(function(require,__dirname,candidateTransport,brokerFixture){' + source + '\\n})')(",
    "source = tryBeforeReady(source);\nvm.runInThisContext('(function(require,__dirname,candidateTransport,brokerFixture){' + source + '\\n})')(");
vm.runInThisContext('(function(require,__dirname,candidatePath,delayFixture,tryBeforeReady){' + source + '\n})')(
    createRequire(previous), path.dirname(previous), transportPath, fixturePath, tryBeforeReady,
);
