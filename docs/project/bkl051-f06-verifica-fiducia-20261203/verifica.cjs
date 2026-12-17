'use strict';

const assert = require('node:assert/strict');
const { createHash, generateKeyPairSync } = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');

const authorityPin = '854434619113780fedf52d38c7b8ecedc92ef876e5376ca827d6365282936e4e';
const roles = ['arbPublic', 'ownerPublic', 'rqPublic', 'supervisorPublic'];
const protocol = 'DSG_BKL051_F06_TRUST_V2';
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const validPin = value => /^[a-f0-9]{64}$/.test(value);
const sortedJson = object => Buffer.from(JSON.stringify(
    Object.fromEntries(Object.entries(object).sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0))));

async function openParser(modulePath) {
    if (sha(await fs.readFile(modulePath)) !== authorityPin) throw Error('AUTHORITY_MODULE_PIN');
    return require(modulePath).readTrust;
}

function checkTrust(readTrust, raw, expected, fixtures) {
    const record = readTrust(raw, expected);
    if (fixtures.documents.includes(expected)) throw Error('REVIEW_OR_TEST_DOCUMENT');
    for (const role of roles) {
        const fingerprint = sha(Buffer.from(record[role], 'base64'));
        if (fixtures.publicKeyFingerprints.includes(fingerprint)) throw Error('REVIEW_OR_TEST_KEY');
    }
    return { parserSha256: authorityPin, trustSha256: expected, distinctPublicKeys: roles.length,
             canonicalBytesChecked: true, knownFixtureKeysExcluded: true, attestationVerifiedByThisTool: false };
}

async function makeInventory(readTrust, indexFile) {
    const rows = JSON.parse(await fs.readFile(indexFile, 'utf8'));
    assert.equal(rows.length, 6);
    const documents = new Set();
    const publicKeys = new Set();
    let firstRecord, firstBytes;
    for (const { filename, sha256 } of rows) {
        assert.match(path.basename(filename), /^(TEST-ONLY-ephemeral-public|REVIEW-ONLY-public-keys)\.json$/);
        assert.ok(validPin(sha256));
        const raw = await fs.readFile(filename);
        const record = readTrust(raw, sha256);
        if (!firstRecord) [firstRecord, firstBytes] = [record, raw];
        documents.add(sha256);
        for (const role of roles) publicKeys.add(sha(Buffer.from(record[role], 'base64')));
    }
    assert.equal(documents.size, 6);
    const inventory = { schema: 'BKL051_F06_KNOWN_PUBLIC_FIXTURES_V1',
                        documents: [...documents].sort(), publicKeyFingerprints: [...publicKeys].sort() };
    return { inventory, firstRecord, firstBytes };
}

async function exercise(readTrust, indexFile, inventoryFile) {
    const { inventory, firstRecord, firstBytes } = await makeInventory(readTrust, indexFile);
    const fresh = { protocol };
    for (const role of roles) {
        fresh[role] = generateKeyPairSync('ed25519').publicKey.export({ format: 'der', type: 'spki' }).toString('base64');
    }
    const clean = sortedJson(fresh);
    const accept = checkTrust(readTrust, clean, sha(clean), inventory);
    assert.equal(accept.attestationVerifiedByThisTool, false);
    assert.throws(() => checkTrust(readTrust, clean, 'a'.repeat(64), inventory), /F06_AUTHORITY_TRUST_PIN/);
    const noncanonical = Buffer.concat([clean, Buffer.from('\n')]);
    assert.throws(() => checkTrust(readTrust, noncanonical, sha(noncanonical), inventory), /F06_AUTHORITY_CANONICAL/);
    const duplicate = sortedJson({ ...fresh, rqPublic: fresh.arbPublic });
    assert.throws(() => checkTrust(readTrust, duplicate, sha(duplicate), inventory), /F06_AUTHORITY_TRUST_ROLES/);
    assert.throws(() => checkTrust(readTrust, firstBytes, sha(firstBytes), inventory), /REVIEW_OR_TEST_DOCUMENT/);
    const reused = sortedJson({ ...fresh, rqPublic: firstRecord.supervisorPublic });
    assert.throws(() => checkTrust(readTrust, reused, sha(reused), inventory), /REVIEW_OR_TEST_KEY/);
    await fs.writeFile(inventoryFile, JSON.stringify(inventory, null, 2) + '\n', { flag: 'wx' });
    return { schema: 'BKL051_F06_TRUST_INTAKE_FIXTURE_V1', parserSha256: authorityPin,
             cases: ['freshSyntheticPublicKeys', 'wrongPin', 'noncanonical', 'duplicateRoles',
                     'knownFixtureDocument', 'reusedFixtureKeyUnderAnotherRole'],
             inventoriedDocuments: inventory.documents.length, inventoriedKeys: inventory.publicKeyFingerprints.length,
             productionTrustAttested: false, admissionRequested: false, pixInsightStarted: false };
}

async function main(mode, authorityFile, ...args) {
    const readTrust = await openParser(authorityFile);
    let result;
    if (mode === 'fixture') {
        result = await exercise(...[readTrust, ...args]);
    } else if (mode === 'intake') {
        const [trustFile, expected, inventoryFile, inventoryPin] = args;
        if (!validPin(expected) || !validPin(inventoryPin)) throw Error('PIN_FORMAT');
        const inventoryRaw = await fs.readFile(inventoryFile);
        if (sha(inventoryRaw) !== inventoryPin) throw Error('FIXTURE_INVENTORY_PIN');
        const inventory = JSON.parse(inventoryRaw);
        if (inventory.schema !== 'BKL051_F06_KNOWN_PUBLIC_FIXTURES_V1') throw Error('FIXTURE_INVENTORY_SCHEMA');
        result = checkTrust(readTrust, await fs.readFile(trustFile), expected, inventory);
    } else {
        throw Error('MODE');
    }
    process.stdout.write(JSON.stringify(result, null, 2) + '\n');
}

main(...process.argv.slice(2)).catch(error => {
    console.error(error instanceof assert.AssertionError ? 'FIXTURE_ASSERTION' : (error.code || error.message));
    process.exitCode = 1;
});
