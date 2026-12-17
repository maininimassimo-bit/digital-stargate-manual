import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash, generateKeyPairSync, randomBytes, sign} from 'node:crypto';
import {mkdtemp, readFile, realpath, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const ROOT = 'O:/BKL046-Drizzle-pacchetto-rilascio-v5/build-a/candidate';
const SUBJECT = '204065407e021ab5ae3a302df9a5e0157a8db6fb35227fa0ebcdf8d9ea63a6b2';
const NODE = 'C:/Program Files/DSG-MARS-v12-Signer/node.exe';
const NODE_PIN = 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484';
const OPERATION = 'BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001';
const hash = raw => createHash('sha256').update(raw).digest('hex');
const encode = value => Buffer.from(JSON.stringify(value));
const publicKey = key => key.export({type: 'spki', format: 'der'}).toString('base64');

async function load() {
    const raw = await readFile(path.join(ROOT, 'subject.json'));
    assert.equal(hash(raw), SUBJECT);
    const subject = JSON.parse(raw);
    assert.equal(subject.operation, OPERATION);
    const runtime = path.normalize(path.join(ROOT, 'runtime'));
    for (const leaf of ['provider_enrollment.cjs', 'readiness_wire.cjs', 'witness_package.cjs',
        'witness_process.cjs', 'witness_ready.cjs', 'peer.cjs', 'Bkl046Witness.exe']) {
        assert.equal(hash(await readFile(path.join(runtime, leaf))), subject.memberSha256['runtime/' + leaf]);
    }
    assert.equal(hash(await readFile(NODE)), NODE_PIN);
    const require = createRequire(pathToFileURL(runtime + '/'));
    return {subject, runtime, ...require('./provider_enrollment.cjs'), ...require('./readiness_wire.cjs'),
        ...require('./witness_package.cjs'), ...require('./witness_process.cjs'), ...require('./witness_ready.cjs')};
}

function runOwner(runtime, folder, input) {
    const program = fileURLToPath(new URL('./operatore-fixture.cjs', import.meta.url));
    const child = spawn(NODE, [program, runtime, folder],
        {shell: false, windowsHide: true, stdio: ['pipe', 'pipe', 'pipe'], timeout: 10000});
    let stdout = '';
    let stderr = '';
    child.stdout.setEncoding('utf8').on('data', chunk => { stdout += chunk; });
    child.stderr.setEncoding('utf8').on('data', chunk => { stderr += chunk; });
    child.stdin.on('error', () => {});
    child.stdin.end(encode(input));
    return new Promise((resolve, reject) => {
        child.once('error', reject);
        child.once('close', (code, signal) => resolve({code, signal, stdout, stderr}));
    });
}

async function exercise(sky, session, engine, wrongSession) {
    const directory = await mkdtemp(path.join(await realpath(tmpdir()), 'bkl046-drizzle-ready-'));
    const {subject, runtime} = engine;
    const deployment = generateKeyPairSync('ed25519');
    const owner = generateKeyPairSync('ed25519');
    const peer = generateKeyPairSync('ed25519');
    const body = {schema: 'BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V1',
        subjectSha256: SUBJECT, providerSha256: subject.providerSha256,
        operation: OPERATION, host: 'DSG-SHARED', directory,
        sessionNonce: randomBytes(32).toString('hex'), expiresMs: Date.now() + 18000,
        ownerPublic: publicKey(owner.publicKey), peerPublic: publicKey(peer.publicKey),
        witnessSession: session + Number(wrongSession),
        witnessAppId: 'process:' + path.join(runtime, 'Bkl046Witness.exe')};
    const raw = encode({body, signature: sign(null, encode(body), deployment.privateKey).toString('base64')});
    const trust = encode({DEPLOY: publicKey(deployment.publicKey)});
    const providerEnrollmentFile = path.join(directory, 'provider-enrollment.json');
    await writeFile(path.join(directory, 'trust.json'), trust, {flag: 'wx'});
    await writeFile(providerEnrollmentFile, raw, {flag: 'wx'});
    const approved = {providerEnrollmentSha256: hash(raw)};
    const policy = {reviewDirectory: directory, providerEnrollmentFile,
        providerEnrollmentSha256: approved.providerEnrollmentSha256, trustSha256: hash(trust),
        subjectSha256: SUBJECT, providerSha256: subject.providerSha256,
        console: {subjectSha256: SUBJECT, directory, sessionNonce: body.sessionNonce,
            ownerPublic: body.ownerPublic, peerPublic: body.peerPublic}};
    const enrolled = engine.enrolled(raw, {...approved, deploymentPublicKey: deployment.publicKey}, body);
    const witness = engine.packageWitness(enrolled);
    const args = {policy, approved,
        key: owner.privateKey.export({type: 'pkcs8', format: 'der'}).toString('base64'),
        readinessSha256: subject.memberSha256['runtime/readiness_wire.cjs']};

    const started = Date.now();
    const [operator, provider] = await Promise.allSettled([
        runOwner(runtime, directory, args),
        engine.serveReady(enrolled, peer.privateKey, () => engine.withReadinessWitness(witness,
            inspect => engine.observeReadinessWitness(sky, inspect)), body.expiresMs),
    ]);
    assert.equal(operator.status, 'fulfilled');
    const exchangeMs = Date.now() - started;
    if (wrongSession) {
        assert(provider.status === 'rejected' && /witness identity differs/.test(provider.reason.message),
            'Signed wrong-session provider was not rejected');
        assert(operator.value.code !== 0 && /interactive provider did not respond/.test(operator.value.stderr));
        return {case: 'wrong-signed-session', providerRejected: true, ownerRejected: true,
            falseReadiness: false};
    }
    if (provider.status === 'rejected') throw provider.reason;
    assert.deepEqual(JSON.parse(operator.value.stdout), {ready: true, testOnly: true});
    assert.equal(operator.value.code, 0);
    const replay = await runOwner(runtime, directory, args);
    assert(replay.code !== 0 && /EEXIST/.test(replay.stderr), 'Readiness request was replayable');
    return {case: 'live-witness', exchangeMs, signedReadinessAccepted: true,
        witnessExitedNormally: true, replayRejected: true, distinctOwnerProcess: true};
}

export async function probe(sky, session) {
    assert.equal(sky.target, 'windows');
    assert(Number.isSafeInteger(session) && session > 0);
    const engine = await load();
    const positive = await exercise(sky, session, engine, false);
    const negative = await exercise(sky, session, engine, true);
    return {schema: 'BKL046_DRIZZLE_SIGNED_LIVE_PROVIDER_FIXTURE_V1',
        candidateSha256: SUBJECT, session, positive, negative, ephemeralKeys: true,
        productionProviderEnrolled: false, admissionRequested: false, pixInsightStarted: false,
        scientificClosures: 0};
}
