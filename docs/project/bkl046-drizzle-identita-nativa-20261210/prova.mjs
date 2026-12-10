import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash, generateKeyPairSync, randomBytes, sign} from 'node:crypto';
import {mkdtemp, readFile, realpath, unlink, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createInterface} from 'node:readline';
import {fileURLToPath, pathToFileURL} from 'node:url';

const ROOT = fileURLToPath(new URL('./build-a/candidate', import.meta.url));
const SUBJECT = '7dbb7b9e8f7d317b16aa4bea373467c8650f70fc13def152b84b605034b76fc0';
const NODE = 'C:/Program Files/DSG-MARS-v12-Signer/node.exe';
const NODE_PIN = 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const EXE = '280e88f7af9a40d24db603f15a8815f878c291e38e20e2420b9b769c33543850';
const PREFIX = 'DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2';
const hash = raw => createHash('sha256').update(raw).digest('hex');
const encode = value => Buffer.from(JSON.stringify(value));

async function load() {
    const raw = await readFile(path.join(ROOT, 'subject.json'));
    assert.equal(hash(raw), SUBJECT);
    const subject = JSON.parse(raw);
    const runtime = path.normalize(path.join(ROOT, 'runtime'));
    for (const leaf of ['console.cjs', 'console_firmata.cjs', 'bkl051-sky-observer.cjs',
        'bkl051-sky-state-review.cjs', 'provider_enrollment.cjs', 'terminal_control.cjs',
        'peer.cjs', 'readiness_wire.cjs', 'console_wire.cjs', 'witness_package.cjs',
        'witness_process.cjs', 'witness_ready.cjs', 'Bkl046Witness.exe', 'original_window.cjs']) {
        assert.equal(hash(await readFile(path.join(runtime, leaf))), subject.memberSha256['runtime/' + leaf]);
    }
    const require = createRequire(pathToFileURL(runtime + '/'));
    assert.equal(hash(await readFile(NODE)), NODE_PIN);
    return {...require('./peer.cjs'), ...require('./provider_enrollment.cjs'), subject, runtime};
}

function runOwner(program, args, input) {
    return new Promise((resolve, reject) => {
        const child = spawn(NODE, [program, ...args], {shell: false, windowsHide: true,
            stdio: ['pipe', 'pipe', 'pipe'], timeout: 12500});
        let stdout = '';
        let stderr = '';
        child.stdout.setEncoding('utf8').on('data', chunk => {stdout += chunk;});
        child.stderr.setEncoding('utf8').on('data', chunk => {stderr += chunk;});
        child.stdin.on('error', () => {});
        child.once('error', reject);
        child.once('close', (code, signal) => resolve({code, signal, stdout, stderr}));
        child.stdin.end(encode(input));
    });
}

async function withWitness(marker, action) {
    const dir = await mkdtemp(path.join(await realpath(tmpdir()), 'bkl046-drizzle-console-'));
    const file = path.join(dir, 'marker.txt');
    await writeFile(file, marker, {flag: 'wx'});
    const executable = fileURLToPath(new URL('./DrizzleConsoleWitness.exe', import.meta.url));
    assert.equal(hash(await readFile(executable)), EXE);
    const child = spawn(executable, [file], {shell: false, windowsHide: true, stdio: ['pipe', 'pipe', 'ignore']});
    const pipe = createInterface({input: child.stdout, crlfDelay: Infinity});
    const lines = pipe[Symbol.asyncIterator]();
    const ended = new Promise(resolve => {
        child.once('error', error => resolve({error}));
        child.once('exit', (code, signal) => resolve({code, signal}));
    });
    child.stdin.on('error', () => {});

    async function readIdentity(first = false) {
        if (!first) child.stdin.write('inspect\n');
        let timeout;
        try {
            const line = await Promise.race([lines.next(), ended.then(() => ({done: true})),
                new Promise((_, reject) => {
                    timeout = setTimeout(() => reject(new Error('Witness identity deadline')), 3500);
                })]);
            assert(!line.done && /^\d+\|\d+\|\d+\|\d+\|\d+$/.test(line.value), 'Invalid witness identity');
            const [hwnd, pid, session, creationFiletime, thread] = line.value.split('|');
            assert.equal(Number(pid), child.pid);
            return {hwnd: Number(hwnd), pid: Number(pid), session: Number(session),
                creationFiletime, thread: Number(thread)};
        } finally {
            clearTimeout(timeout);
        }
    }
    try {
        return await action(await readIdentity(true), readIdentity);
    } finally {
        if (child.exitCode === null && !child.stdin.destroyed) child.stdin.end('stop\n');
        const status = await ended;
        pipe.close();
        assert.deepEqual(status, {code: 0, signal: null}, 'Witness did not close normally');
    }
}

async function check(sky, session, engine, mismatch = null) {
    const scope = {reservation: '649cace1-3343-4c89-8867-56af16c5a219',
        descriptorSha256: 'a'.repeat(64), bindingSha256: 'b'.repeat(64), generation: 'c'.repeat(64),
        helperReadySha256: 'd'.repeat(64), handoffSha256: 'e'.repeat(64)};
    const receipt = encode({fixture: true, reservation: scope.reservation});
    const expected = [PREFIX, scope.reservation, scope.descriptorSha256, scope.bindingSha256,
        hash(receipt)].join(' ');
    const terminalControlLabel = 'Terminale testimone';
    return withWitness(expected, async (first, original) => {
        assert.equal(first.session, session);
        const windows = (await sky.list_windows()).filter(window => String(window.id) === String(first.hwnd));
        assert.equal(windows.length, 1, 'Pinned witness not visible in tested session');
        const chosen = windows[0];
        assert.equal(chosen.title, 'BKL046 Drizzle - Testimone console');
        assert(/DrizzleConsoleWitness\.exe$/i.test(chosen.app));
        const context = {...scope, childPid: first.pid, childCreationFiletime: first.creationFiletime,
            helperPid: first.pid === 1234 ? 1235 : 1234, helperCreationFiletime: first.creationFiletime};
        const inspectOriginal = async () => {
            const current = await original();
            assert.deepEqual(current, first);
            const identity = mismatch === 'thread' ? {...current, thread: current.thread + 1} : current;
            const observedContext = mismatch === 'generation' ? {...context, generation: 'f'.repeat(64)} : context;
            return {identity, context: observedContext, app: chosen.app};
        };
        const owner = generateKeyPairSync('ed25519');
        const peer = generateKeyPairSync('ed25519');
        const deployment = generateKeyPairSync('ed25519');
        const publicDer = pair => pair.publicKey.export({type: 'spki', format: 'der'}).toString('base64');
        const directory = await mkdtemp(path.join(await realpath(tmpdir()), 'bkl046-drizzle-peer-'));
        const expectedScope = {subjectSha256: SUBJECT, providerSha256: engine.subject.providerSha256, directory};
        const body = {...expectedScope, schema: 'BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V2',
            operation: 'BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001', host: 'DSG-SHARED',
            sessionNonce: randomBytes(32).toString('hex'), expiresMs: Date.now() + 20000,
            witnessSession: session, witnessAppId: 'process:' + path.join(engine.runtime, 'Bkl046Witness.exe'),
            terminalControlLabel,
            ownerPublic: publicDer(owner), peerPublic: publicDer(peer)};
        const raw = encode({body, signature: sign(null, encode(body), deployment.privateKey).toString('base64')});
        const approved = {providerEnrollmentSha256: hash(raw)};
        const enrollment = engine.enrolled(raw, {...approved, deploymentPublicKey: deployment.publicKey}, expectedScope);
        const trust = encode({DEPLOY: publicDer(deployment)});
        const providerEnrollmentFile = path.join(directory, 'provider-enrollment.json');
        await writeFile(path.join(directory, 'trust.json'), trust, {flag: 'wx'});
        await writeFile(providerEnrollmentFile, raw, {flag: 'wx'});
        const consolePolicy = {subjectSha256: SUBJECT, directory, sessionNonce: body.sessionNonce,
            ownerPublic: body.ownerPublic, peerPublic: body.peerPublic};
        const policy = {reviewDirectory: directory, providerEnrollmentFile, trustSha256: hash(trust),
            providerEnrollmentSha256: approved.providerEnrollmentSha256, subjectSha256: SUBJECT,
            providerSha256: engine.subject.providerSha256, console: consolePolicy};
        const reviewActualFrame = ({state, binding}) => {
            assert.equal(String(state.window.id), String(first.hwnd));
            assert.equal(state.window.title, chosen.title);
            return {binding, engineIdle: true, imagesOpen: 0, unsavedDocumentsOpen: 0,
            activeDialogs: 0, visibleConsole: expected};
        };
        const readinessProgram = fileURLToPath(new URL(
            '../BKL046-Drizzle-Provider-Scambio-Firmato-20261210/operatore-fixture.cjs', import.meta.url));
        const consoleProgram = path.join(engine.runtime, 'console_wire.cjs');
        const ownerPrivateFile = path.join(directory, 'fixture-owner.pem');
        const readiness = {policy, approved,
            key: owner.privateKey.export({type: 'pkcs8', format: 'der'}).toString('base64'),
            readinessSha256: engine.subject.memberSha256['runtime/readiness_wire.cjs']};
        const runReadiness = () => runOwner(readinessProgram, [engine.runtime, directory], readiness);
        const runConsole = ticket => runOwner(consoleProgram, [], {policy: {...consolePolicy, ownerPrivateFile}, ticket});
        const started = Date.now();
        const side = engine.serveInteractive({sky, enrollment, peerPrivate: peer.privateKey,
            inspectOriginal, reviewActualFrame, readReceipt: async () => receipt}).then(
            () => ({served: true}), error => ({served: false, error: error.message}));
        await writeFile(ownerPrivateFile, owner.privateKey.export({type: 'pkcs8', format: 'pem'}), {flag: 'wx'});
        try {
            const ready = await runReadiness();
            assert.equal(ready.code, 0, ready.stderr);
            assert.deepEqual(JSON.parse(ready.stdout), {ready: true, testOnly: true});
            const readinessMs = Date.now() - started;
            const issued = Date.now();
            const ticket = {started: issued, expires: issued + 3000, hwnd: String(first.hwnd), identity: first, context};
            const [client, provider] = await Promise.all([runConsole(ticket), side]);
            if (mismatch) {
                assert.equal(provider.served, false);
                assert.match(provider.error, mismatch === 'thread' ? /observed original window differs/ :
                    /observed reservation differs/);
                assert.equal(client.code, 3);
                assert.match(client.stderr, /console peer deadline/);
                return {signedReadinessAccepted: true, refusedByProvider: true, refusedByOwner: true,
                    mismatch};
            }
            assert.deepEqual(provider, {served: true});
            assert.equal(client.code, 0, client.stderr);
            const response = JSON.parse(client.stdout);
            assert.equal(response.text, expected);
            assert.equal(response.receiptSha256, hash(receipt));
            assert(/^[a-f0-9]{64}$/.test(response.frameSha256));
            const consoleMs = Date.now() - issued;
            const replay = await runConsole({...ticket, expires: Date.now() + 3000});
            assert.equal(replay.code, 3);
            assert.match(replay.stderr, /EEXIST/);
            return {signedReadinessAccepted: true, acceptedSignedConsole: true, boundReceiptHash: true,
                boundFrameHash: true, replayRejected: true, readinessMs, consoleMs};
        } finally {
            await unlink(ownerPrivateFile);
        }
    });
}

export async function probe(sky, session) {
    assert.equal(sky.target, 'windows');
    assert(Number.isSafeInteger(session) && session > 0);
    const engine = await load();
    const positive = await check(sky, session, engine);
    const wrongThread = await check(sky, session, engine, 'thread');
    const wrongGeneration = await check(sky, session, engine, 'generation');
    return {schema: 'BKL046_DRIZZLE_PEER_FULL_FLOW_FIXTURE_V1',
        candidateSha256: SUBJECT, fixtureExeSha256: EXE, session, positive, wrongThread, wrongGeneration,
        signedTerminalControl: true, preservedPeerEntryPoint: true, separateOwnerProcesses: true,
        realGuiObservation: true, witnessesExitedNormally: true, ephemeralKeys: true,
        productionStateSimulated: true, admissionRequested: false, pixInsightStarted: false,
        scientificClosures: 0};
}
