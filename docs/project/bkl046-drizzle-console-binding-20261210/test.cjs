'use strict';
const assert = require('node:assert/strict');
const {createHash, generateKeyPairSync, sign} = require('node:crypto');
const {makeStateReader} = require('./bkl051-sky-state-review.cjs');
const {enrolled, terminalControlFor} = require('./provider_enrollment.cjs');

const digest = value => createHash('sha256').update(value).digest('hex');
const publicDer = pair => pair.publicKey.export({type: 'spki', format: 'der'}).toString('base64');
const deployment = generateKeyPairSync('ed25519');
const owner = generateKeyPairSync('ed25519');
const peer = generateKeyPairSync('ed25519');
const now = 100000;
const expected = {subjectSha256: 'a'.repeat(64), providerSha256: 'b'.repeat(64), directory: __dirname};
const label = 'Terminale testimone';
const body = {
    ...expected, schema: 'BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V2',
    operation: 'BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001', host: 'DSG-SHARED',
    sessionNonce: 'c'.repeat(64), expiresMs: now + 50000, witnessAppId: 'witness-app',
    witnessSession: 2, ownerPublic: publicDer(owner), peerPublic: publicDer(peer),
    terminalControlLabel: label,
};
const encode = value => Buffer.from(JSON.stringify(value));
const packet = value => ({body: value, signature: sign(null, encode(value), deployment.privateKey).toString('base64')});
function open(value, pin) {
    const raw = encode(value);
    return enrolled(raw, {providerEnrollmentSha256: pin ?? digest(raw),
        deploymentPublicKey: deployment.publicKey}, expected, now);
}

const enrollment = open(packet(body));
assert.equal(terminalControlFor(enrollment), label);
assert(Object.isFrozen(enrollment));
assert.throws(() => terminalControlFor({...enrollment}), /verified provider enrollment required/);
assert.throws(() => open(packet({...body, schema: body.schema.replace('V2', 'V1')})), /scope differs/);
assert.throws(() => open(packet({...body, terminalControlLabel: undefined})), /signed terminal control label invalid/);
assert.throws(() => open(packet({...body, terminalControlLabel: 'A Value: B'})), /signed terminal control label invalid/);
const original = packet(body);
const changed = {...original, body: {...body, terminalControlLabel: 'Altro'}};
assert.throws(() => open(changed, digest(encode(original))), /digest differs/);
assert.throws(() => open(changed), /signature invalid/);

const marker = ['DSG_BKL046_DRIZZLE_LAYOUT_TERMINAL_V2', '649cace1-3343-4c89-8867-56af16c5a219',
    expected.subjectSha256, expected.providerSha256, 'd'.repeat(64)].join(' ');
const row = (index, name, value) => '\t\t' + index + ' text field (Modifica) ' + name + ' Value: ' + value + ' ID: 1234';
const screenshot = {url: 'data:image/png;base64,AA=='};
const read = makeStateReader(({binding}) => ({
    binding, engineIdle: true, imagesOpen: 0, unsavedDocumentsOpen: 0, activeDialogs: 0, visibleConsole: marker,
}), {terminalControlLabel: terminalControlFor(enrollment)});
const state = accessibility => ({window: {id: 42}, accessibility, screenshots: [screenshot]});

async function main() {
    const validRow = row(1, label, marker);
    const positive = await read(state({tree: validRow}));
    assert.equal(positive.console.toString(), marker);
    assert.equal(positive.reviewed.binding.frameSha256, digest(Buffer.from([0])));
    assert.equal(positive.reviewed.binding.accessibilitySha256, digest(encode({tree: validRow})));
    assert.equal((await read(state({document_text: marker}))).console.toString(), marker);
    for (const tree of [
        row(1, 'Altro', marker),
        validRow + '\n' + row(2, label, 'nessun marcatore'),
        validRow + '\n' + row(2, 'Altro', marker),
        row(1, label, 'prefisso ' + marker),
        row(1, label, marker + ' suffisso'),
        '\t\t1 text field (Modifica) Altro Value: ' + label + ' Value: ' + marker + ' ID: 1234',
    ]) await assert.rejects(read(state({tree})), /CONSOLE_TEXT_NOT_IN_OBSERVED_ACCESSIBILITY/);
    const unsignedRead = makeStateReader(({binding}) => ({
        binding, engineIdle: true, imagesOpen: 0, unsavedDocumentsOpen: 0, activeDialogs: 0, visibleConsole: marker,
    }));
    await assert.rejects(unsignedRead(state({tree: validRow})), /CONSOLE_TEXT_NOT_IN_OBSERVED_ACCESSIBILITY/);
    console.log(JSON.stringify({signedEnrollment: true, historicalRejected: true, modifiedRejected: true,
        unsignedCopyRejected: true, originalDocumentTextPreserved: true,
        screenshotAndAccessibilityBound: true, alternateAndAmbiguousRowsRejected: 6,
        fallbackWithoutSignedControlRejected: true, admissionRequested: false, pixInsightStarted: false}));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
