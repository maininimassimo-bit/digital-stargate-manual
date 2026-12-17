'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

const original = 'O:/BKL051-F06-Padre-Custodia-Fisica-20261209/launcher';
const candidate = process.argv[2];
const draft = require('../BKL051-F06-Piano-PREPARE-20261209/bozza.json').draftFields;
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const fixture = fs.mkdtempSync(path.join(process.env.DSG_F06_TEST_ROOT, 'durata-'));
const write = (name, value, field, rawNumber) => {
    const encoded = JSON.stringify(value);
    const bytes = Buffer.from(rawNumber === undefined ? encoded :
        encoded.replace(`"${field}":240`, `"${field}":${rawNumber}`));
    const file = path.join(fixture, name);
    fs.writeFileSync(file, bytes, {flag: 'wx'});
    return {path: file, sha256: sha(bytes)};
};

async function main() {
    for (const name of ['run-entry.cjs', 'operator-sequence.cjs'])
        fs.copyFileSync(path.join(candidate, name), path.join(fixture, name));
    for (const name of ['preflight-runtime.cjs', 'coordinator-binding.cjs', 'binding-comune.cjs'])
        fs.copyFileSync(path.join(candidate, name), path.join(fixture, name));
    const {loadRun, runReviewed} = require(path.join(fixture, 'run-entry.cjs'));
    const {makeSequence} = require(path.join(fixture, 'operator-sequence.cjs'));
    const historic = require(path.join(original, 'run-entry.cjs'));
    const artifact = write('fixture.json', {fixture: true});
    const subject = '1'.repeat(64);
    const manifestFields = {loaderSha256: subject, sourcesManifestSha256: subject,
        pythonExecutableSha256: subject, pythonVersion: 'fixture', pythonExecutable: 'C:/fixture/python.exe'};
    const manifest = write('manifest.json', manifestFields);
    const binding = {bootstrapSourceSha256: artifact.sha256, bootstrapEntrySha256: artifact.sha256,
        bootstrapManifestSha256: manifest.sha256, ...manifestFields, expectedPythonVersion: 'fixture'};
    let serial = 0;
    function descriptor(seconds, planSeconds, approvalSeconds, wrongApprovalPlan = false, number = {}) {
        const id = serial++;
        const plan = write(`plan-${id}.json`, {...draft, maxRuntimeSeconds: planSeconds}, 'maxRuntimeSeconds', number.plan);
        const approval = write(`scope-${id}.json`, {maxRuntimeSeconds: approvalSeconds,
            planSha256: wrongApprovalPlan ? subject : plan.sha256}, 'maxRuntimeSeconds', number.approval);
        return write(`run-${id}.json`, {
            plan, approval, manifest, budgetSeconds: seconds,
            arb: artifact, bootstrap: artifact, bootstrapEntry: artifact,
            commonCurrentSha256: subject, commonSubjectSha256: subject, commonTrust: artifact,
            execution: fixture, grantLedger: fixture, nativeDiagnostic: path.join(fixture, 'not-created'),
            nodeSha256: subject, owner: artifact, rq: artifact, session: 1, subjectSha256: subject,
            trust: artifact, verifier: artifact, protocol: 'DSG_BKL051_F06_RUN_INGRESS_V1',
        }, 'budgetSeconds', number.descriptor);
    }
    assert.equal(draft.maxRuntimeSeconds, 240);
    const correct = descriptor(240, 240, 240);
    assert.throws(() => historic.loadRun(correct, binding, subject), /F06_RUN_DESCRIPTOR/);
    assert.equal(loadRun(correct, binding, subject).deployment.prepare.budgetSeconds, 240);
    for (const seconds of [0, -1, 239, 241, 241.5, '240', 3600, 3601])
        assert.throws(() => loadRun(descriptor(seconds, seconds, seconds), binding, subject), /F06_RUN_DESCRIPTOR/);
    for (const spelling of ['240.0', '2.4e2']) {
        for (const place of ['descriptor', 'plan', 'approval']) {
            const input = descriptor(240, 240, 240, false, {[place]: spelling});
            const expected = place === 'descriptor' ? /F06_RUN_DESCRIPTOR/ : /F06_RUN_PREPARE_BUDGET_BINDING/;
            assert.throws(() => loadRun(input, binding, subject), expected);
        }
    }
    for (const [place, field] of [['descriptor','budgetSeconds'],['plan','maxRuntimeSeconds'],['approval','maxRuntimeSeconds']]) {
        const duplicate = `241,"\\u${field.charCodeAt(0).toString(16).padStart(4,'0')}${field.slice(1)}":240`;
        assert.throws(() => loadRun(descriptor(240, 240, 240, false, {[place]:duplicate}), binding, subject),
            place === 'descriptor' ? /F06_RUN_DESCRIPTOR/ : /F06_RUN_PREPARE_BUDGET_BINDING/);
    }
    for (const input of [descriptor(240, 3600, 240), descriptor(240, 240, 241), descriptor(240, 240, 240, true)]) {
        let configured = false;
        await assert.rejects(runReviewed({record: input, binding, subjectSha256: subject,
            configure: () => { configured = true; }}), /F06_RUN_PREPARE_BUDGET_BINDING/);
        assert.equal(configured, false);
    }

    const sent = [];
    const run = makeSequence({send: command => {
        sent.push(command);
        const status = {failed: false, protocol: 'DSG_NATIVE_DARK_DRIVER_V1', prepareAttemptConsumed: false,
            preparation: null, supervisor: null, filesReleased: false};
        return {ok: command.command === 'STATUS', status};
    }, readDiagnostic: async () => null, pause: async () => {}, record: () => {}, inspectConsole: async () => false});
    const prepare = loadRun(correct, binding, subject).deployment.prepare;
    await assert.rejects(run(prepare), /COMMAND_FAILED:PREPARE/);
    assert.deepEqual(sent, [{command: 'STATUS'}, prepare]);
    await assert.rejects(run(prepare), /SEQUENCE_CONSUMED/);
    console.log(JSON.stringify({historic240Rejected: true, m51Budget: prepare.budgetSeconds,
        coherentButOutOfScopeBudgetsRejected: true, invalidBudgetsRejected: 8, nonIntegerSpellingsRejected: 6,
        duplicateKeysRejected: 3,
        inconsistentBindingsRejectedBeforeConfigure: 3,
        sequenceCommands: sent.map(value => value.command), retryRejected: true,
        nativeStartAttempted: false}));
}

main().catch(error => { console.error(error); process.exitCode = 1; });
