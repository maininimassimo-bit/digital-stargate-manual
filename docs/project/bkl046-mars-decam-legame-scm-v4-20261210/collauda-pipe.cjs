'use strict';

const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { createRequire } = require('node:module');
const path = require('node:path');
const vm = require('node:vm');

const previous = path.resolve(__dirname, '../BKL046-MARS-DECam-Trasporto-Sessione-V4-20261210/collauda.cjs');
const old = readFileSync(previous);
assert.equal(createHash('sha256').update(old).digest('hex'),
    '0f6191a17c7af6c438875b1ae884f6567fdc1b9d3e2d27cd433aca6e86b7547b');
const edge = "require('./trasporto.cjs')";
const raw = old.toString('utf8');
assert.equal(raw.split(edge).length, 2);
const source = raw.replace(edge, "candidateTransport");
vm.runInThisContext('(function(require,__dirname,candidateTransport){' + source + '\n})')(
    createRequire(previous), path.dirname(previous), require('./trasporto.cjs'),
);
