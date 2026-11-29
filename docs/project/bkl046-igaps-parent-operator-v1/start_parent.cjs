'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {spawn} = require('node:child_process');

function pinned(file, digest, limit) {
  assert(path.isAbsolute(file) && fs.realpathSync.native(file) === path.normalize(file) &&
    typeof digest === 'string' && /^[a-f0-9]{64}$/.test(digest), 'IGAPS_START_PIN_SCOPE');
  const before = fs.lstatSync(file, {bigint: true});
  assert(before.isFile() && !before.isSymbolicLink() && before.nlink === 1n &&
    before.size > 0n && before.size <= BigInt(limit), 'IGAPS_START_FILE_TYPE');
  const equals = snapshot => ['dev', 'ino', 'size', 'mtimeNs', 'birthtimeNs', 'nlink']
    .every(key => before[key] === snapshot[key]);
  const fd = fs.openSync(file, 'r');
  try {
    assert(equals(fs.fstatSync(fd, {bigint: true})), 'IGAPS_START_FILE_MOVED');
    const bytes = fs.readFileSync(fd);
    assert(equals(fs.fstatSync(fd, {bigint: true})) && equals(fs.lstatSync(file, {bigint: true})) &&
      BigInt(bytes.length) === before.size, 'IGAPS_START_FILE_CHANGED');
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), digest, 'IGAPS_START_PIN');
    return bytes;
  } finally {
    fs.closeSync(fd);
  }
}

function makeParentStart({python, pythonSha256, entry, entrySha256, policy, policySha256, subjectSha256}) {
  assert(path.basename(entry) === 'parent_entry.py' && /^[a-f0-9]{64}$/.test(subjectSha256),
    'IGAPS_START_SUBJECT');
  let used = false;
  return function start() {
    assert(!used, 'IGAPS_START_USED');
    used = true;
    pinned(python, pythonSha256, 16 * 1024 * 1024);
    pinned(entry, entrySha256, 131072);
    const reviewed = JSON.parse(pinned(policy, policySha256, 65536));
    assert(reviewed.schema === 'BKL046_IGAPS_PRODUCTION_PARENT_POLICY_V1' &&
      reviewed.host === 'DSG-SHARED' && reviewed.subjectSha256 === subjectSha256 &&
      reviewed.pythonSha256 === pythonSha256, 'IGAPS_START_POLICY_BINDING');
    const child = spawn(python, ['-I', '-S', '-B', entry, 'serve', policy, policySha256], {
      windowsHide: true, stdio: ['pipe', 'pipe', 'pipe', 'pipe']
    });
    // Drain diagnostics so the child can never block on a full error pipe.
    child.stderr.resume();
    return child;
  };
}

module.exports = {makeParentStart};
