'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {render} = require('./source_factory.cjs');
const files = ['native.js', 'bridge-entry.cjs', 'bridge-descriptor.json'];
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');

function identity(folder) {
  assert(path.isAbsolute(folder) && fs.realpathSync.native(folder) === folder,
    'IGAPS_STARTUP_DIRECTORY');
  const row = fs.lstatSync(folder, {bigint: true});
  assert(row.isDirectory() && !row.isSymbolicLink(), 'IGAPS_STARTUP_DIRECTORY');
  return {dev: row.dev, ino: row.ino, birthtimeNs: row.birthtimeNs};
}

function exclusive(file, raw) {
  fs.writeFileSync(file, raw, {flag: 'wx', flush: true});
  const stat = fs.lstatSync(file);
  assert(stat.isFile() && !stat.isSymbolicLink() && stat.nlink === 1 &&
    stat.size === raw.length && fs.readFileSync(file).equals(raw), 'IGAPS_STARTUP_WRITE_READBACK');
}

function stageStartup({source, layout, grant}) {
  assert(grant.status === 'ADMITTED' && grant.subjectSha256 === source.subjectSha256,
    'IGAPS_STARTUP_ADMISSION');
  const dispatch = identity(layout.dispatchRoot);
  const numerical = identity(layout.root);
  assert(!(dispatch.dev === numerical.dev && dispatch.ino === numerical.ino) &&
    path.relative(layout.dispatchRoot, layout.root).startsWith('..') &&
    path.relative(layout.root, layout.dispatchRoot).startsWith('..'), 'IGAPS_STARTUP_SHARED_ROOTS');
  const runDir = path.join(layout.dispatchRoot, grant.requestId);
  const binding = {requestId: grant.requestId, reservation: grant.reservation,
    subjectSha256: grant.subjectSha256, admissionBindingSha256: grant.bindingSha256};
  const renderBinding = {...binding, operation: grant.operation, inputManifestSha256: grant.inputManifestSha256,
    pid: grant.witness.originalParent.pid, creationFiletime: grant.witness.originalParent.creationFiletime};
  const generated = render({...source, binding: renderBinding, layout: {...layout, runDir}});
  fs.mkdirSync(runDir);
  const run = identity(runDir);
  fs.mkdirSync(path.join(runDir, 'claims'));
  const payloads = [generated.scriptBytes, generated.entryBytes, generated.descriptorBytes];
  for (const [index, name] of files.entries())
    exclusive(path.join(runDir, name), payloads[index]);
  const intent = Buffer.from(JSON.stringify({schema: 'BKL046_IGAPS_STARTUP_INTENT_V1', ...binding,
    files: Object.fromEntries(files.map((name, index) => [name, sha(payloads[index])]))}));
  exclusive(path.join(runDir, 'startup-intent.json'), intent);
  assert.deepEqual(identity(runDir), run, 'IGAPS_STARTUP_RUN_CHANGED');
  assert.deepEqual(identity(layout.dispatchRoot), dispatch, 'IGAPS_STARTUP_DISPATCH_CHANGED');
  assert.deepEqual(identity(layout.root), numerical, 'IGAPS_STARTUP_NUMERICAL_CHANGED');
  assert(!fs.existsSync(path.join(layout.root, grant.requestId)), 'IGAPS_STARTUP_RESULTS_PREEXIST');
  return {runDir, intentSha256: sha(intent)};
}
module.exports = {stageStartup};
