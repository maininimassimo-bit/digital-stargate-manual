'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const [packageDir, scratch, python, expectedPythonPin] = process.argv.slice(2);
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const hash = file => digest(fs.readFileSync(file));
assert.equal(hash(python), expectedPythonPin);

const bootstrap = path.join(packageDir, 'bootstrap.py');
const manifestPath = path.join(packageDir, 'bootstrap-manifest.json');
const manifest = JSON.parse(fs.readFileSync(manifestPath));
const literal = spawnSync(python, ['-I', '-S', '-B', '-c', [
    'import ast,pathlib,sys',
    'tree=ast.parse(pathlib.Path(sys.argv[1]).read_bytes())',
    'node=next(x for x in tree.body if isinstance(x,ast.Assign) and [t.id for t in x.targets]==["ENTRY"])',
    'sys.stdout.buffer.write(ast.literal_eval(node.value).encode("ascii"))'
].join('\n'), bootstrap], {encoding:'utf8', windowsHide:true});
assert.equal(literal.status, 0, literal.stderr);
assert.equal(digest(literal.stdout), manifest.entrySha256);
assert.equal(hash(bootstrap), manifest.bootstrapSha256);

function invoke(file, pin) {
    return spawnSync(process.execPath, [path.join(__dirname, 'fd-bootstrap-fixture.cjs'),
        python, bootstrap, manifest.bootstrapSha256, file, pin, literal.stdout],
        { encoding:'utf8', windowsHide:true, timeout:25000 });
}

function expect(label, result, error, identity) {
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    const row = JSON.parse(result.stdout);
    assert.equal(row.signal, null);
    assert.ok(Number.isInteger(row.exit) && row.exit !== 0);
    assert.equal(row.stdout, '');
    assert.equal(row.identityBound, identity);
    assert.ok(row.stderr.includes(error), row.stderr);
    return { label, denied: true, reachedPythonParent: identity, expectedError: error };
}

const valid = expect('exact runtime and absent handoff', invoke(manifestPath, hash(manifestPath)),
    'F06_HANDOFF_FRAME', true);
const cases = [valid];
for (const [label, fields, reason] of [
    ['wrong Python version', {pythonVersion:'wrong'}, 'BOOTSTRAP_RUNTIME'],
    ['wrong Python path', {pythonExecutable:python + '.not-the-executable'}, 'BOOTSTRAP_RUNTIME'],
    ['wrong Python hash', {pythonExecutableSha256:'f'.repeat(64)}, 'BOOTSTRAP_PIN_MISMATCH']
]) {
    const file = path.join(scratch, label.replaceAll(' ', '-') + '-' + crypto.randomUUID() + '.json');
    fs.writeFileSync(file, JSON.stringify({...manifest, ...fields}), {flag:'wx'});
    cases.push(expect(label, invoke(file, hash(file)), reason, false));
}
assert.deepEqual(fs.readdirSync(path.join(scratch, 'output-collaudo')), []);
console.log(JSON.stringify({cases, pythonSha256:expectedPythonPin, bootstrapManifestSha256:hash(manifestPath),
    coordinatorSpawned:false, admissionRequested:false, pixInsightStarted:false}, null, 2));
