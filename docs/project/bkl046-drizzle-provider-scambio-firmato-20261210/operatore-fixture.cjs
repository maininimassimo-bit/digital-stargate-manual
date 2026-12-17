'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');

async function main() {
    const [runtime, workspace] = process.argv.slice(2);
    assert.equal(process.argv.length, 4);
    assert(path.isAbsolute(runtime) && path.isAbsolute(workspace));
    const local = Buffer.from(fs.readFileSync(0));
    assert(local.length < 32768);
    const {policy, approved, key, readinessSha256} = JSON.parse(local);
    assert.equal(policy.console.directory, workspace);
    assert.equal(policy.reviewDirectory, workspace);
    assert.equal(policy.providerEnrollmentFile, path.join(workspace, 'provider-enrollment.json'));
    const channel = path.join(runtime, 'readiness_wire.cjs');
    const digest = crypto.createHash('sha256').update(fs.readFileSync(channel)).digest('hex');
    assert.equal(digest, readinessSha256);
    const {fromProtectedPolicy, checkReady} = require(channel);
    const enrollment = fromProtectedPolicy(policy, approved, fs.readFileSync);
    const owner = crypto.createPrivateKey({key: Buffer.from(key, 'base64'), format: 'der', type: 'pkcs8'});
    const ready = await checkReady(enrollment, owner);
    process.stdout.write(JSON.stringify({ready: ready === true, testOnly: true}));
}

main().catch(error => {
    process.stderr.write(error.message);
    process.exitCode = 1;
});
