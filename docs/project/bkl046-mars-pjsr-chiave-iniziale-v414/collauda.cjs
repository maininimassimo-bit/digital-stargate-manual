'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {promisify} = require('node:util');
const exec = promisify(require('node:child_process').execFile);

const root = path.dirname(__dirname);
const registry = 'K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1\\state\\active.json';
const assembly = path.join(__dirname, 'bootstrap.cjs');
const digest = raw => crypto.createHash('sha256').update(raw).digest('hex');
const purpose = 'require(process.argv[1]).initialize(process.argv[2],process.argv[3],process.argv[4])';

async function main(python, sid, report) {
    const initial = fs.readFileSync(registry);
    assert.equal(digest(initial), '8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a');
    assert.equal(digest(fs.readFileSync(assembly)), 'b5502e9b3506488ed86812df6700b33265a2ff57b42b28365e0895be5860cd05');
    const real = fs.realpathSync.native(__dirname);
    assert.equal(path.dirname(real).toLowerCase(), root.toLowerCase());
    const scratch = fs.mkdtempSync(path.join(real, 'fixture-'));
    const target = path.join(scratch, 'bootstrap.dpapi.json');
    const abandoned = path.join(scratch, '.sealed-' + '0'.repeat(32) + '.tmp');
    const beforeCommit = Buffer.from('synthetic unpublished staging content');
    fs.writeFileSync(abandoned, beforeCommit, {flag: 'wx', flush: true});
    async function child(principal = sid) {
        const expression = 'const r=' + purpose + ';process.stdout.write(JSON.stringify(r));';
        const {stdout} = await exec(process.execPath, ['-e', expression, assembly, scratch, python, principal],
                                    {windowsHide: true, timeout: 20000, maxBuffer: 16384});
        return JSON.parse(stdout);
    }

    try {
        const contenders = await Promise.all([child(), child()]);
        assert.equal(contenders.filter(row => row.created).length, 1);
        assert.equal(contenders[0].publicSha256, contenders[1].publicSha256);
        assert.equal(contenders[0].bundleSha256, contenders[1].bundleSha256);
        const first = fs.readFileSync(target);
        assert.equal(digest(first), contenders[0].bundleSha256);
        assert.deepEqual(fs.readFileSync(abandoned), beforeCommit);
        const reopened = await child();
        assert.equal(reopened.created, false);
        assert.equal(reopened.publicSha256, contenders[0].publicSha256);
        assert.equal(reopened.bundleSha256, contenders[0].bundleSha256);
        const wrong = sid.replace(/-\d+$/, '-4294960000');
        await assert.rejects(() => child(wrong), /PJSR_BOOTSTRAP_RECORD/);
        assert.deepEqual(fs.readFileSync(target), first);
        const changed = JSON.parse(first);
        const blob = Buffer.from(changed.cipher, 'base64');
        blob[blob.length-1] ^= 1;
        changed.cipher = blob.toString('base64');
        changed.cipherSha256 = digest(blob);
        const damaged = Buffer.from(JSON.stringify(changed) + '\n');
        fs.writeFileSync(target, damaged, {flush: true});
        await assert.rejects(() => child(), /PJSR_KEY_DPAPI|PJSR_KEY_CHILD/);
        assert.deepEqual(fs.readFileSync(target), damaged);
        assert.deepEqual(fs.readdirSync(scratch).sort(), [path.basename(abandoned), path.basename(target)].sort());
        assert.deepEqual(fs.readFileSync(registry), initial);
        assert.equal(fs.existsSync('C:\\Program Files\\DSG-MARS-PJSR-1719-Control'), false);
    } finally {
        if (fs.existsSync(target)) fs.unlinkSync(target);
        fs.unlinkSync(abandoned);
        fs.rmdirSync(scratch);
    }
    const result = {
        schema: 'BKL046_MARS_PJSR_BOOTSTRAP_FIXTURE_V1',
        sameHostRealDpapi: true,
        publicationWonByOneProcess: true,
        bothProcessesVerifiedSameBundle: true,
        independentReopenVerified: true,
        unpublishedStagingIgnored: true,
        wrongSidRejected: true,
        tamperedCipherWithNewHashRejected: true,
        existingInvalidBundlePreserved: true,
        fixtureFilesRemoved: true,
        effectiveScmTokenTested: false,
        signedProductionMaterialIssued: false,
        canonicalUnchanged: true,
        pixInsightStarted: false,
    };
    fs.writeFileSync(report, JSON.stringify(result, null, 2) + '\n', {flag: 'wx', flush: true});
    console.log(JSON.stringify(result));
}

main(...process.argv.slice(2)).catch(error => {
    console.error(error.message);
    process.exitCode = 1;
});
