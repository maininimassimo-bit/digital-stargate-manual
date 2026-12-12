'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const vm = require('node:vm');

const sourceSha256 = '88d40a163b7751141eff48f2c3dc8bccbe275ea2a7818b5519b1e3884e5b6c4e';
const nodeExecutableSha256 = 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const sha256 = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const source = fs.readFileSync(process.argv[2]);
assert.equal(sha256(source), sourceSha256);
assert.equal(sha256(fs.readFileSync(process.execPath)), nodeExecutableSha256);

const pid = 750;
const session = 2;
const python = 'C:/fixture/python.exe';
const node = 'C:/fixture/node.exe';
const runtime = Buffer.from('node', 'utf8');
const interpreter = Buffer.from('python', 'utf8');
const coordinator = Buffer.from('test-only source bytes', 'utf8');
const healthy = {parentPid: pid, session, session0: 12, pixInsight: 0};

function loadFixture({host = 'DSG-SHARED', changedNode = false, changedPython = false,
                       installedError, childError, reply = healthy, malformed = false}) {
    const calls = [];
    const fakes = {
        'node:crypto': crypto,
        'node:fs': {readFileSync(path) {
            assert.ok(path === node || path === python);
            calls.push(path === node ? 'read-node' : 'read-python');
            if (path === node) return changedNode ? Buffer.from('wrong') : runtime;
            return changedPython ? Buffer.from('wrong') : interpreter;
        }},
        './coordinator-binding.cjs': {verifyInstalled() {
            calls.push('verify-installed');
            if (installedError) throw Error(installedError);
            return new Map([['coordinator.py', coordinator]]);
        }},
        'node:child_process': {execFileSync(exe, args, options) {
            calls.push('inventory-child');
            assert.equal(exe, python);
            assert.deepEqual(Array.from(args.slice(0, 4)), ['-I', '-S', '-B', '-c']);
            assert.equal(args.length, 8);
            assert.equal(args[5], 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py');
            assert.equal(args[6], sha256(coordinator));
            assert.equal(args[7], String(pid));
            for (const token of ['R4_SOURCE_CHANGED', 'PARENT_CHANGED', 'SESSION_ZERO_MISSING', 'DESKTOP_SESSION_CHANGED']) {
                assert.ok(args[4].includes(token));
            }
            assert.equal(options.timeout, 15000);
            assert.equal(options.maxBuffer, 16384);
            assert.equal(options.windowsHide, true);
            if (childError) throw Error(childError);
            return malformed ? '{' : JSON.stringify(reply);
        }},
    };
    const module = {exports: {}};
    vm.runInNewContext(source.toString('utf8'), {
        module, process: {pid, execPath: node, env: {COMPUTERNAME: host}},
        require(name) {
            assert.ok(Object.hasOwn(fakes, name));
            return fakes[name];
        },
    }, {timeout: 1000, filename: 'preflight-runtime.cjs'});
    return {preflight: module.exports.preflight, calls};
}

const runtimeCalls = ['read-node', 'read-python'];
const inventoryCalls = [...runtimeCalls, 'verify-installed', 'inventory-child'];
const cases = [
    ['correct inventory', {}, null, inventoryCalls],
    ['other host', {host: 'WIN-QOOF3903TQS'}, 'F06_RUN_RUNTIME', []],
    ['changed Node', {changedNode: true}, 'F06_RUN_RUNTIME', ['read-node']],
    ['changed Python', {changedPython: true}, 'F06_RUN_RUNTIME', runtimeCalls],
    ['altered installed coordinator', {installedError: 'INSTALLED_PIN_MISMATCH'}, 'INSTALLED_PIN_MISMATCH', [...runtimeCalls, 'verify-installed']],
    ['child unavailable', {childError: 'ETIMEDOUT'}, 'ETIMEDOUT', inventoryCalls],
    ['child rejected Python process identity', {childError: 'PARENT_CHANGED'}, 'PARENT_CHANGED', inventoryCalls],
    ['child rejected missing Windows session zero', {childError: 'SESSION_ZERO_MISSING'}, 'SESSION_ZERO_MISSING', inventoryCalls],
    ['invalid child JSON', {malformed: true}, 'SyntaxError', inventoryCalls],
    ['foreign parent reported', {reply: {...healthy, parentPid: 751}}, 'F06_RUN_PROCESS_INVENTORY', inventoryCalls],
    ['foreign desktop', {reply: {...healthy, session: 3}}, 'F06_RUN_PROCESS_INVENTORY', inventoryCalls],
    ['no session zero rows', {reply: {...healthy, session0: 0}}, 'F06_RUN_PROCESS_INVENTORY', inventoryCalls],
    ['session zero count supplied as text', {reply: {...healthy, session0: '12'}}, 'F06_RUN_PROCESS_INVENTORY', inventoryCalls],
    ['PixInsight already open', {reply: {...healthy, pixInsight: 1}}, 'F06_RUN_PROCESS_INVENTORY', inventoryCalls],
    ['PixInsight count missing', {reply: {parentPid: pid, session, session0: 12}}, 'F06_RUN_PROCESS_INVENTORY', inventoryCalls],
];

const results = cases.map(([name, config, expected, steps]) => {
    const {preflight, calls} = loadFixture(config);
    let actual = null;
    let valid;
    try {
        valid = preflight({
            python, pythonSha256: sha256(interpreter), nodeSha256: sha256(runtime), window: {session},
        });
    } catch (error) {
        actual = error.name === 'SyntaxError' ? error.name : error.message;
    }
    assert.equal(actual, expected, name);
    assert.deepEqual(calls, steps, name);
    if (expected === null) {
        assert.ok(Object.isFrozen(valid));
        assert.deepEqual({...valid}, {session, session0: 12, pixInsight: 0});
    } else {
        assert.equal(valid, undefined);
    }
    return {name, expected, calls};
});
const out = {
    schema: 'BKL051_F06_INSTALLED_RUNTIME_PREFLIGHT_FIXTURE_V1',
    sourceSha256, nodeExecutableSha256, results,
    windowsInventorySimulated: true, installedCoordinatorVerifierSimulated: true,
    productionPreflightPassed: false, canonicalAdmissionRequested: false, pixInsightStarted: false,
};
fs.writeFileSync(process.argv[3], JSON.stringify(out, null, 2) + '\n', {flag: 'wx'});
