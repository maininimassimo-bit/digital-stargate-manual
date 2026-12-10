import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash, generateKeyPairSync, randomBytes, sign} from 'node:crypto';
import {mkdtemp, readFile, realpath, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {createInterface} from 'node:readline';
import {fileURLToPath, pathToFileURL} from 'node:url';

const ROOT = fileURLToPath(new URL('./build-a/candidate', import.meta.url));
const SUBJECT = 'e3f4b0238c60b3483c2d2c492f7899e63346fab88f6831a2d209906661fdc608';
const EXE = '86a608b1bde19a8deb159e962cb977b898e3e9679e45ce6333c1fff00cb59e19';
const PREFIX = 'DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2';
const hash = raw => createHash('sha256').update(raw).digest('hex');
const encode = value => Buffer.from(JSON.stringify(value));

async function load() {
    const raw = await readFile(path.join(ROOT, 'subject.json'));
    assert.equal(hash(raw), SUBJECT);
    const subject = JSON.parse(raw);
    const runtime = path.normalize(path.join(ROOT, 'runtime'));
    for (const leaf of ['console.cjs', 'console_firmata.cjs', 'bkl051-sky-observer.cjs',
        'bkl051-sky-state-review.cjs', 'provider_enrollment.cjs', 'terminal_control.cjs']) {
        assert.equal(hash(await readFile(path.join(runtime, leaf))), subject.memberSha256['runtime/' + leaf]);
    }
    const require = createRequire(pathToFileURL(runtime + '/'));
    return {...require('./console.cjs'), ...require('./console_firmata.cjs'),
        ...require('./bkl051-sky-observer.cjs'), ...require('./bkl051-sky-state-review.cjs'),
        ...require('./provider_enrollment.cjs'), providerSha256: subject.providerSha256};
}

async function withWitness(marker, action) {
    const dir = await mkdtemp(path.join(await realpath(tmpdir()), 'bkl046-drizzle-console-'));
    const file = path.join(dir, 'marker.txt');
    await writeFile(file, marker, {flag: 'wx'});
    const executable = fileURLToPath(new URL('../BKL046-Drizzle-Provider-Console-Reale-20261210/DrizzleConsoleWitness.exe', import.meta.url));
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
            assert(!line.done && /^\d+\|\d+\|\d+\|\d+$/.test(line.value), 'Invalid witness identity');
            const [hwnd, pid, session, creationFiletime] = line.value.split('|');
            assert.equal(Number(pid), child.pid);
            return {hwnd, pid: Number(pid), session: Number(session), creationFiletime};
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

async function check(sky, session, engine, wrong, terminalControlLabel) {
    const context = {reservation: '649cace1-3343-4c89-8867-56af16c5a219',
        descriptorSha256: 'a'.repeat(64), bindingSha256: 'b'.repeat(64), generation: 'c'.repeat(64)};
    const receipt = encode({fixture: true, reservation: context.reservation});
    const expected = [PREFIX, context.reservation, context.descriptorSha256, context.bindingSha256,
        hash(receipt)].join(' ');
    const visible = wrong ? expected.slice(0, -1) + (expected.endsWith('0') ? '1' : '0') : expected;
    return withWitness(visible, async (first, original) => {
        assert.equal(first.session, session);
        const windows = (await sky.list_windows()).filter(window => String(window.id) === first.hwnd);
        assert.equal(windows.length, 1, 'Pinned witness not visible in tested session');
        const chosen = windows[0];
        assert.equal(chosen.title, 'BKL046 Drizzle - Testimone console');
        assert(/DrizzleConsoleWitness\.exe$/i.test(chosen.app));
        const inspectOriginal = async () => {
            const current = await original();
            assert.deepEqual(current, first);
            return {...current, app: chosen.app, context};
        };
        const owner = generateKeyPairSync('ed25519');
        const peer = generateKeyPairSync('ed25519');
        const deployment = generateKeyPairSync('ed25519');
        const publicDer = pair => pair.publicKey.export({type: 'spki', format: 'der'}).toString('base64');
        const expectedScope = {subjectSha256: SUBJECT, providerSha256: engine.providerSha256,
            directory: await realpath(tmpdir())};
        const body = {...expectedScope, schema: 'BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V2',
            operation: 'BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001', host: 'DSG-SHARED',
            sessionNonce: randomBytes(32).toString('hex'), expiresMs: Date.now() + 20000,
            witnessSession: session, witnessAppId: chosen.app, terminalControlLabel,
            ownerPublic: publicDer(owner), peerPublic: publicDer(peer)};
        const raw = encode({body, signature: sign(null, encode(body), deployment.privateKey).toString('base64')});
        const enrollment = engine.enrolled(raw, {providerEnrollmentSha256: hash(raw),
            deploymentPublicKey: deployment.publicKey}, expectedScope);
        let accessibilityEvidence;
        const readProbeState = engine.makeStateReader(({state, binding}) => {
            assert.equal(String(state.window.id), first.hwnd);
            assert.equal(state.window.title, chosen.title);
            accessibilityEvidence = Object.fromEntries(['document_text', 'selected_text', 'tree'].map(key => {
                const source = state.accessibility?.[key];
                const lines = typeof source === 'string' ? source.replaceAll('\r\n', '\n').split('\n') : [];
                return [key, {available: typeof source === 'string', lines: lines.length,
                    markerPrefixSeen: lines.some(line => line.includes(PREFIX)),
                    exactLineFound: lines.includes(visible), markerContained: lines.some(line => line.includes(visible)),
                    fixtureMarkerRows: lines.filter(line => line.includes(visible))
                        .map(line => line.replace(visible, '<MARCATORE-TESTIMONE>'))}];
            }));
            return {binding, engineIdle: true, imagesOpen: 0, unsavedDocumentsOpen: 0,
                activeDialogs: 0, visibleConsole: visible};
        }, {terminalControlLabel: engine.terminalControlFor(enrollment)});
        const observer = engine.createObserver({sky, inspectOriginal, readProbeState});
        const readTerminal = engine.createTerminalObserver({
            observe: observer.observe, inspectOriginal, readReceipt: async () => receipt,
        });
        const responder = engine.createPeer(enrollment, owner.publicKey, peer.privateKey, readTerminal);
        const request = engine.createRequest(enrollment, owner.privateKey, peer.publicKey, responder);
        const started = Date.now();
        const ticket = {started, expires: started + 12000, hwnd: first.hwnd, identity: first, context};
        let response;
        try {
            response = await request(ticket);
        } catch (error) {
            if (wrong && /console marker differs from the original receipt binding/.test(error.message)) {
                return {rejectedWrongMarker: true, accessibilityEvidence};
            }
            if (!/^CONSOLE_TEXT_NOT_IN_OBSERVED_ACCESSIBILITY$/.test(error.message)) throw error;
            return {acceptedSignedConsole: false, error: error.message, accessibilityEvidence};
        }
        assert(!wrong, 'Wrong marker accepted');
        assert.equal(response.text, expected);
        assert.equal(response.receiptSha256, hash(receipt));
        assert(/^[a-f0-9]{64}$/.test(response.frameSha256));
        await assert.rejects(request(ticket), /console request already consumed/);
        return {acceptedSignedConsole: true, boundReceiptHash: true, boundFrameHash: true,
            replayRejected: true, accessibilityEvidence, elapsedMs: Date.now() - started};
    });
}

export async function probe(sky, session) {
    assert.equal(sky.target, 'windows');
    assert(Number.isSafeInteger(session) && session > 0);
    const engine = await load();
    const label = 'Terminale testimone';
    const positive = await check(sky, session, engine, false, label);
    const negative = positive.acceptedSignedConsole ? await check(sky, session, engine, true, label) : null;
    const wrongControl = await check(sky, session, engine, false, 'Controllo diverso');
    return {schema: 'BKL046_DRIZZLE_SIGNED_LIVE_CONSOLE_FIXTURE_V2',
        candidateSha256: SUBJECT, fixtureExeSha256: EXE, session, positive, negative, wrongControl,
        signedTerminalControl: true,
        realGuiObservation: true, witnessesExitedNormally: true, ephemeralKeys: true,
        productionStateSimulated: true, admissionRequested: false, pixInsightStarted: false,
        scientificClosures: 0};
}
