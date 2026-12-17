'use strict';

const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const { createRequire } = require('node:module');
const { spawn, spawnSync } = require('node:child_process');
const { executeReplica } = require('./esegui-replica.cjs');

const archive = process.argv[2];
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const originalFixture = path.resolve(archive, 'BKL046-MARS-v12-collegamento-testimone-mandati-20261204', 'collauda.cjs');

function fixture(laboratoryKeys) {
    const raw = fs.readFileSync(originalFixture);
    const source = raw.toString('utf8');
    assert.equal(digest(raw), '0c70724276dadf8079f8420c2e3d299e88c8663b1339d5d40bf8d5d004bf62ab');
    const marker = 'const c = issue();';
    assert.equal(source.split(marker).length, 2, 'FIXTURE_BOUNDARY');
    const sourceKey = "const keys = Object.fromEntries(['arb', 'rq', 'issuer'].map(role => [role, crypto.generateKeyPairSync('ed25519')]));";
    const prefix = source.split(marker)[0];
    assert.equal(prefix.split(sourceKey).length, 2, 'FIXTURE_KEY_BOUNDARY');
    const body = prefix.replace(sourceKey, 'const keys = laboratoryKeys;') +
        '\nreturn { bridge, closePackets, exactWindow, fixtureReceipt, sign, base, hash, verify };\n';
    return new Function('require', 'process', 'laboratoryKeys', body)(createRequire(originalFixture),
        { argv: [null, null, archive, null] }, laboratoryKeys);
}

function makeKeys(serialized) {
    return Object.fromEntries(Object.entries(JSON.parse(serialized)).map(([role, encoded]) => {
        const privateKey = crypto.createPrivateKey({ key: Buffer.from(encoded, 'base64'), format: 'der', type: 'pkcs8' });
        return [role, { privateKey, publicKey: crypto.createPublicKey(privateKey) }];
    }));
}

function child(folder, scenario) {
    const test = fixture(makeKeys(fs.readFileSync(0, 'utf8')));
    let guards = 0;
    let readings = 0;
    try {
        const result = executeReplica({
            root: folder,
            bridge: test.bridge,
            packets: test.closePackets,
            window: test.exactWindow,
            now: () => (++readings === 2 && scenario === 'expire-after-attempt' ? 4000 : 2000),
            guard: () => (++guards !== 2 || scenario !== 'second-guard-fails'),
            close: () => {
                fs.writeFileSync(path.join(folder, 'close-callback.marker'), 'invoked\n', { flag: 'wx' });
                return scenario === 'nonzero-exit' ? { ...test.fixtureReceipt, exitCode: 7 } : test.fixtureReceipt;
            },
            checkpoint: point => { if (point === scenario) process.exit(73); }
        });
        console.log(JSON.stringify(result));
    } catch (error) {
        console.log(JSON.stringify({ reason: error.code === 'EEXIST' ? 'CREATE_NEW_COLLISION' : String(error.message).split('\n')[0] }));
        process.exitCode = 2;
    }
}

function reconcile(folder, keys) {
    const test = fixture(makeKeys(keys));
    const attemptRaw = fs.readFileSync(path.join(folder, 'attempt.json'));
    const exitRaw = fs.readFileSync(path.join(folder, 'same-handle-exit.json'));
    const grantRaw = test.sign('issuer', {
        ...test.base, mode: 'RECONCILE',
        attemptSha256: test.hash(attemptRaw), sameHandleExitSha256: test.hash(exitRaw)
    });
    const checked = test.verify({ ...test.closePackets, grantRaw, mode: 'RECONCILE',
        nowMs: 2000, attemptRaw, exitRaw });
    assert.equal(checked.mode, 'RECONCILE');
    assert.equal(checked.actionExecuted, false);
}

function childArgs(folder, scenario) {
    return [__filename, archive, 'child', folder, scenario];
}

function runChild(folder, scenario, keys) {
    const value = spawnSync(process.execPath, childArgs(folder, scenario), { encoding: 'utf8', timeout: 10000, input: keys });
    assert(!value.error && !value.stderr, 'CHILD_TRANSPORT');
    const row = value.stdout.trim() ? JSON.parse(value.stdout) : {};
    return { status: value.status, reason: row.reason ?? null };
}

function spawnChild(folder, keys) {
    return new Promise((resolve, reject) => {
        const worker = spawn(process.execPath, childArgs(folder, 'normal'), { stdio: ['pipe', 'pipe', 'pipe'] });
        worker.stdin.on('error', reject);
        worker.stdin.end(keys);
        const timer = setTimeout(() => {
            worker.kill();
            reject(new Error('REPLICA_CHILD_TIMEOUT'));
        }, 10000);
        worker.on('error', error => { clearTimeout(timer); reject(error); });
        let stdout = '', stderr = '';
        worker.stdout.on('data', chunk => { stdout += chunk.toString('utf8'); });
        worker.stderr.on('data', chunk => { stderr += chunk.toString('utf8'); });
        worker.on('close', status => {
            clearTimeout(timer);
            if (stderr) {
                reject(new Error(stderr));
                return;
            }
            try {
                const parsed = stdout.trim() ? JSON.parse(stdout) : {};
                resolve({ status, reason: parsed.reason ?? null });
            } catch (error) {
                reject(error);
            }
        });
    });
}

function census(folder) {
    return ['attempt.json', 'close-callback.marker', 'same-handle-exit.json'].map(
        name => fs.existsSync(path.join(folder, name)));
}

async function main() {
    const out = process.argv[4];
    const lab = path.resolve('O:\\', 'BKL046-MARS-v12-intent-experiment-' + crypto.randomBytes(6).toString('hex'));
    fs.mkdirSync(lab);
    const keys = JSON.stringify(Object.fromEntries(['arb', 'rq', 'issuer'].map(role => [
        role, crypto.generateKeyPairSync('ed25519').privateKey.export({ type: 'pkcs8', format: 'der' }).toString('base64')
    ])));
    const observations = {};
    for (const [scenario, code, initial, reopens, reason] of [
        ['normal', 0, [true, true, true], false, null],
        ['before-attempt', 73, [false, false, false], true, null],
        ['after-attempt', 73, [true, false, false], false, null],
        ['after-close', 73, [true, true, false], false, null],
        ['after-exit', 73, [true, true, true], false, null],
        ['second-guard-fails', 2, [true, false, false], false, 'REPLICA_LAST_GUARD'],
        ['expire-after-attempt', 2, [true, false, false], false, 'REPLICA_CLOSE_GRANT_EXPIRED_BEFORE_SEND'],
        ['nonzero-exit', 2, [true, true, false], false, 'CLOSE_PRIMITIVE_RECEIPT']
    ]) {
        const folder = path.join(lab, scenario);
        fs.mkdirSync(folder);
        assert.deepEqual(runChild(folder, scenario, keys), { status: code, reason }, scenario);
        assert.deepEqual(census(folder), initial, scenario);
        const retry = runChild(folder, 'normal', keys);
        assert.deepEqual(retry, reopens
            ? { status: 0, reason: null }
            : { status: 2, reason: 'REPLICA_ATTEMPT_ALREADY_PRESENT' }, scenario);
        assert.deepEqual(census(folder), reopens ? [true, true, true] : initial, 'RETRY_WRITES');
        if (initial[2] || reopens) reconcile(folder, keys);
        observations[scenario] = { attempt: initial[0], closeCallback: initial[1], exitWitness: initial[2],
            subsequentCallbackPermitted: reopens, signedReconcileCheck: initial[2] || reopens };
    }
    const race = path.join(lab, 'concurrent');
    fs.mkdirSync(race);
    const pair = await Promise.all([spawnChild(race, keys), spawnChild(race, keys)]);
    assert.deepEqual(pair.map(p => p.status).sort(), [0, 2]);
    assert(['CREATE_NEW_COLLISION', 'REPLICA_ATTEMPT_ALREADY_PRESENT'].includes(pair.find(p => p.status === 2).reason));
    assert.deepEqual(census(race), [true, true, true]);
    reconcile(race, keys);
    const report = {
        schema: 'BKL046_MARS_V12_DURABLE_CLOSE_INTENT_REPLICA_V1',
        cases: observations,
        concurrentExactlyOneCloseCallback: true,
        archiveScope: 'LOCAL_NTFS_REPLICA_ONLY',
        receiptSource: 'IN_MEMORY_SIGNED_FIXTURE_AND_SIMULATED_PRIMITIVE',
        canonicalRegistryWritten: false,
        nativeAdmissionRequested: false,
        pixInsightInputSent: false
    };
    fs.writeFileSync(out, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
    console.log(JSON.stringify(report));
    console.log('Replica: ' + lab);
}

if (process.argv[3] === 'child') child(process.argv[4], process.argv[5]);
else main().catch(error => { console.error(error); process.exitCode = 1; });