'use strict';

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { createHash } = require('node:crypto');
const { EventEmitter, once } = require('node:events');
const fs = require('node:fs');
const path = require('node:path');
const { PassThrough } = require('node:stream');
const { TextDecoder } = require('node:util');
const vm = require('node:vm');

const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const node = 'C:/Program Files/DSG-MARS-v12-Signer/node.exe';
const candidate = 'O:/BKL046-API-probe-R4-Soggetto-Comune-R18-R2-20261208/original-parent-adapter.cjs';
const candidateSha256 = 'baf39b4ed836641f29482d3a213be03e24da577a1098fc7a56d1789871d7411e';

function hash(file) {
    return createHash('sha256').update(fs.readFileSync(file)).digest('hex');
}

const adapter = fs.readFileSync(candidate);
assert.equal(createHash('sha256').update(adapter).digest('hex'), candidateSha256);
const source = new TextDecoder('utf-8', { fatal: true }).decode(adapter);
assert.equal(hash(python), 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');
assert.equal(hash(process.execPath), 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484');
assert.equal(path.resolve(process.execPath).toLowerCase(), path.resolve(node).toLowerCase());

function deferred() {
    let resolve;
    const promise = new Promise(done => { resolve = done; });
    return { promise, resolve };
}

async function exercise(mode) {
    const writes = [];
    const failures = [];
    const endedRead = deferred();
    const module = { exports: {} };
    let guard, exit, parentCalls = 0, progress = '';
    vm.runInThisContext('(function(module,require){' + source + '\n})')(module, name => {
        if (name === 'node:path') return path;
        assert.equal(name, 'node:child_process');
        return { spawn(executable, args, settings) {
            assert.equal(executable, python);
            assert.deepEqual(args, ['-I', '-S', '-B',
                'K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py',
                '--milestone', 'BKL-046', '--operation', 'windows-pipe-fixture', '--guardian', '--identity-v2']);
            guard = spawn(python, ['-I', '-S', '-B', path.join(__dirname, 'testimone.py'),
                mode, String(process.pid)], settings);
            exit = once(guard, 'close');
            guard.stderr.on('data', data => {
                progress += data.toString('utf8').replace(/\r/g, '');
                if (progress.includes('READ_END_CLOSED\n')) endedRead.resolve();
            });
            const write = guard.stdin.write.bind(guard.stdin);
            guard.stdin.write = (bytes, callback) => {
                writes.push(JSON.parse(bytes).command);
                return write(bytes, error => {
                    if (error) failures.push(error);
                    callback(error);
                });
            };
            return guard;
        }};
    });

    // The test double is limited to the scientific parent. The custodian's
    // stdin, stdout and stderr are native ChildProcess pipes.
    const original = new EventEmitter();
    original.pid = 224;
    original.exitCode = null;
    original.signalCode = null;
    original.stdin = new PassThrough();
    original.stdout = new PassThrough();
    original.stderr = new PassThrough();
    const identity = new PassThrough();
    original.stdio = [original.stdin, original.stdout, original.stderr, identity];

    let timer;
    const trial = async () => {
        const entered = module.exports.startOriginal({
            identityProtocol: 'DSG_PARENT_IDENTITY_FD3_V2',
            python, milestone: 'BKL-046', operation: 'windows-pipe-fixture',
            start() {
                parentCalls++;
                const ready = mode === 'bind' ? endedRead.promise : Promise.resolve();
                ready.then(() => identity.end('224 1234\n'));
                return original;
            },
        });
        if (mode === 'bind') {
            await assert.rejects(entered, error => error.code === 'EPIPE' && failures[0] === error);
            assert.deepEqual(writes, ['BIND_ORIGINAL']);
        } else {
            const owner = await entered;
            original.exitCode = 0;
            if (mode === 'release') {
                await endedRead.promise;
                await assert.rejects(owner.release(), error => error.code === 'EPIPE' && failures[0] === error);
                await assert.rejects(owner.release(), error => failures[0] === error);
            } else {
                assert.equal((await owner.release()).status, 'LEASE_RELEASED');
                assert.deepEqual(await exit, [0, null]);
                assert.match(progress, /READ_BIND_ORIGINAL\nREAD_RELEASE\n/);
            }
            assert.deepEqual(writes, ['BIND_ORIGINAL', 'RELEASE']);
        }
        assert.equal(parentCalls, 1);
        if (mode === 'bind') assert.doesNotMatch(progress, /READ_BIND_ORIGINAL/);
        if (mode === 'release') assert.doesNotMatch(progress, /READ_RELEASE/);
        return { mode, writes, firstError: failures[0]?.code ?? null, retryWrites: 0 };
    };
    try {
        return await Promise.race([trial(), new Promise((_, reject) => {
            timer = setTimeout(() => reject(new Error('Fixture timed out: ' + mode + ' ' + progress)), 8000);
        })]);
    } finally {
        clearTimeout(timer);
        if (guard !== undefined && guard.exitCode === null && guard.signalCode === null) guard.kill();
        if (exit) await exit;
    }
}

async function main() {
    assert.equal(process.platform, 'win32');
    assert.equal(process.env.COMPUTERNAME?.toUpperCase(), 'DSG-SHARED');
    const checks = [];
    for (const mode of ['healthy', 'bind', 'release']) checks.push(await exercise(mode));
    console.log(JSON.stringify({ schema: 'BKL046_R18_R2_WINDOWS_PIPE_V1', candidateSha256, checks,
        canonicalRegistryAccesses: 0, nativeAdmissionRequested: false, pixInsightStarted: false }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
