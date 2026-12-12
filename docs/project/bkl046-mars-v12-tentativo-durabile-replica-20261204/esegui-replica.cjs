'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

function checkedReplica(root) {
    const full = path.resolve(root);
    assert(/^O:\\BKL046-MARS-v12-intent-experiment-[0-9a-f]{12}\\[a-z-]+$/i.test(full), 'REPLICA_ROOT');
    assert.equal(fs.realpathSync.native(full).toLowerCase(), full.toLowerCase(), 'REPLICA_REDIRECTION');
    const info = fs.lstatSync(full);
    assert(info.isDirectory() && !info.isSymbolicLink(), 'REPLICA_DIRECTORY');
    return full;
}

function readBack(fd, expected) {
    const stat = fs.fstatSync(fd);
    assert(stat.isFile() && stat.nlink === 1 && stat.size === expected.length &&
           stat.size <= 16384, 'REPLICA_FILE_IDENTITY');
    const bytes = Buffer.alloc(stat.size);
    assert.equal(fs.readSync(fd, bytes, 0, bytes.length, 0), bytes.length, 'REPLICA_SHORT_READ');
    assert(bytes.equals(expected), 'REPLICA_BYTES');
    return bytes;
}

function publish(root, leaf, raw) {
    assert(Buffer.isBuffer(raw) && 0 < raw.length && raw.length <= 16384, 'REPLICA_PACKET_SIZE');
    assert.equal(checkedReplica(root), root, 'REPLICA_ROOT_CHANGED');
    const fd = fs.openSync(path.join(root, leaf), 'wx+');
    try {
        fs.writeFileSync(fd, raw);
        fs.fsyncSync(fd);
        readBack(fd, raw);
        return fd;
    } catch (error) {
        fs.closeSync(fd);
        throw error;
    }
}

function executeReplica({ root, bridge, packets, window, now, guard, close, checkpoint }) {
    root = checkedReplica(root);
    const attemptLeaf = 'attempt.json', exitLeaf = 'same-handle-exit.json';
    assert(!fs.existsSync(path.join(root, attemptLeaf)), 'REPLICA_ATTEMPT_ALREADY_PRESENT');
    assert(!fs.existsSync(path.join(root, exitLeaf)), 'REPLICA_EXIT_UNEXPECTED');
    assert.equal(guard(), true, 'REPLICA_INITIAL_GUARD');
    const intent = bridge.prepare(packets, window, now(), crypto.randomBytes(16).toString('hex'));
    checkpoint('before-attempt');
    const attempt = publish(root, attemptLeaf, intent.attemptRaw);
    try {
        checkpoint('after-attempt');
        assert.equal(guard(), true, 'REPLICA_LAST_GUARD');
        assert(now() < intent.closeExpiresMs, 'REPLICA_CLOSE_GRANT_EXPIRED_BEFORE_SEND');
        readBack(attempt, intent.attemptRaw);
        const receipt = close();
        checkpoint('after-close');
        const result = bridge.complete(intent.token, readBack(attempt, intent.attemptRaw), receipt);
        const exit = publish(root, exitLeaf, result.exitRaw);
        try {
            checkpoint('after-exit');
            readBack(exit, result.exitRaw);
            return {
                attemptSha256: crypto.createHash('sha256').update(intent.attemptRaw).digest('hex'),
                exitSha256: result.sameHandleExitSha256
            };
        } finally {
            fs.closeSync(exit);
        }
    } finally {
        fs.closeSync(attempt);
    }
}

module.exports = { executeReplica };