'use strict';

const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');

const sourceSha256 = '88d40a163b7751141eff48f2c3dc8bccbe275ea2a7818b5519b1e3884e5b6c4e';
const nodeSha256 = 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const pythonSha256 = 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d';
const sha256 = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const [modulePath, python, output] = process.argv.slice(2);
const source = fs.readFileSync(modulePath);
assert.equal(sha256(source), sourceSha256);
assert.equal(sha256(fs.readFileSync(process.execPath)), nodeSha256);
assert.equal(sha256(fs.readFileSync(python)), pythonSha256);

const moduleFixture = {exports: {}};
let embedded;
const fakeModules = {
    'node:crypto': crypto,
    'node:fs': {readFileSync(file) {
        assert.ok([python, process.execPath].includes(file));
        return fs.readFileSync(file);
    }},
    './coordinator-binding.cjs': {verifyInstalled: () => new Map([['coordinator.py', Buffer.from('mock')]])},
    'node:child_process': {execFileSync(exe, args) {
        assert.equal(exe, python);
        assert.deepEqual(Array.from(args.slice(0, 4)), ['-I', '-S', '-B', '-c']);
        embedded = args[4];
        return JSON.stringify({parentPid: process.pid, session: 2, session0: 1, pixInsight: 0});
    }},
};
vm.runInNewContext(source.toString('utf8'), {
    module: moduleFixture,
    process: {pid: process.pid, execPath: process.execPath, env: {COMPUTERNAME: 'DSG-SHARED'}},
    require(name) {
        assert.ok(Object.hasOwn(fakeModules, name));
        return fakeModules[name];
    },
}, {timeout: 1000});
moduleFixture.exports.preflight({python, nodeSha256, pythonSha256, window: {session: 2}});
assert.equal(typeof embedded, 'string');

const template = [
    'import os',
    'me, parent = os.getpid(), os.getppid()',
    'def inventory():',
    '    rows = {me: ("python.exe", parent), parent: ("node.exe", 0)}',
    '    #INVENTORY',
    '    return rows',
    'def wts():',
    '    rows = {me: ("python.exe", 2), parent: ("node.exe", 2), 0: ("services.exe", 0)}',
    '    #WTS',
    '    return rows',
].join('\n');

const scenarios = [
    {name: 'consistent process and desktop', pass: true},
    {name: 'coordinator hash differs', pinMismatch: true, marker: 'R4_SOURCE_CHANGED',
     inventory: 'raise AssertionError("MUST_NOT_RUN")'},
    {name: 'launcher PID differs', parentMismatch: true, marker: 'PARENT_CHANGED'},
    {name: 'inventory parent differs', inventory: 'rows[me] = ("python.exe", 0)', marker: 'PARENT_CHANGED'},
    {name: 'service absent', wts: 'del rows[0]', marker: 'SESSION_ZERO_MISSING'},
    {name: 'service in wrong session', wts: 'rows[0] = ("services.exe", 2)', marker: 'SESSION_ZERO_MISSING'},
    {name: 'child in session zero', wts: 'rows[me] = ("python.exe", 0)', marker: 'DESKTOP_SESSION_CHANGED'},
    {name: 'parent in another desktop', wts: 'rows[parent] = ("node.exe", 3)', marker: 'DESKTOP_SESSION_CHANGED'},
    {name: 'parent missing from WTS snapshot', wts: 'del rows[parent]', marker: 'KeyError'},
    {name: 'PixInsight already exists', inventory: 'rows[0] = ("pixinsight.exe", parent)', pass: true, pixInsight: 1},
    {name: 'coordinator rejects conflicting inventories', inventory: 'raise RuntimeError("PROCESS_INVENTORIES_DIFFER")', marker: 'PROCESS_INVENTORIES_DIFFER'},
];
const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'bkl051-python-inventory-'));
try {
    const results = scenarios.map((scenario, i) => {
        const fixture = path.join(directory, 'coordinator-' + i + '.py');
        const bytes = Buffer.from(template
            .replace('#INVENTORY', scenario.inventory ?? 'pass')
            .replace('#WTS', scenario.wts ?? 'pass'), 'utf8');
        fs.writeFileSync(fixture, bytes, {flag: 'wx'});
        const digest = scenario.pinMismatch ? '0'.repeat(64) : sha256(bytes);
        const result = cp.spawnSync(python, ['-I','-S','-B','-c',embedded,fixture,digest,
            String(scenario.parentMismatch ? 0 : process.pid)],
        {encoding: 'utf8', windowsHide: true, timeout: 5000, maxBuffer: 16384});
        assert.ifError(result.error);
        if (scenario.pass) {
            assert.equal(result.status, 0, result.stderr);
            assert.deepEqual(JSON.parse(result.stdout), {
                parentPid: process.pid, session: 2, session0: 1, pixInsight: scenario.pixInsight ?? 0,
            });
            return {name: scenario.name, exit: result.status, pixInsightCount: scenario.pixInsight ?? 0};
        }
        assert.equal(result.status, 1, result.stderr);
        assert.equal(result.stdout, '');
        assert.ok(result.stderr.includes(scenario.marker), result.stderr);
        assert.ok(!result.stderr.includes('MUST_NOT_RUN'), result.stderr);
        return {name: scenario.name, exit: result.status, rejection: scenario.marker};
    });
    const data = {
        schema: 'BKL051_F06_EMBEDDED_PYTHON_PREFLIGHT_FIXTURE_V1',
        nodeSha256, pythonSha256, sourceSha256, embeddedSha256: sha256(Buffer.from(embedded, 'utf8')),
        results, actualNodeToPythonProcessBinding: true, inventoryAndCoordinatorSimulated: true,
        productionPreflightPassed: false, canonicalAdmissionRequested: false, pixInsightStarted: false,
    };
    fs.writeFileSync(output, JSON.stringify(data, null, 2) + '\n', {flag: 'wx'});
} finally {
    fs.rmSync(directory, {recursive: true});
}
