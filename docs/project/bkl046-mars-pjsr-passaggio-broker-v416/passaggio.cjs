'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');

const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const PIN = /^[a-f0-9]{64}$/;
const IDENTITY = /^[0-9]+:[0-9]+:[0-9]+$/;
const SERVICE_SID = 'S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139';
const CONTROL = 'C:\\Program Files\\DSG-MARS-PJSR-1719-Control';
const win = path.win32;
const authorityPath = path.join(path.dirname(__dirname), 'BKL046-MARS-PJSR-autorita-terminale-v378', 'autorita.cjs');

function need(condition, reason) {
    if (!condition) throw Error(reason);
}

const source = fs.readFileSync(authorityPath);
need(hash(source) === '433977a098e0e73ac41360d2e5a51652396c3c20698c2faba59d585208676502', 'PJSR_HANDOFF_AUTH_MODULE');
const authority = new Module(authorityPath, module);
authority.filename = authorityPath;
authority._compile(source.toString('utf8'), authorityPath);
const {canonical, openAuthority, operation} = authority.exports;
const encode = value => Buffer.from(canonical(value));

function decode(raw, limit) {
    need(Buffer.isBuffer(raw) && 0 < raw.length && raw.length <= limit, 'PJSR_HANDOFF_SIZE');
    return JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(raw));
}

function b64(symbol) {
    need(typeof symbol === 'string', 'PJSR_HANDOFF_ENCODING');
    const blob = Buffer.from(symbol, 'base64');
    need(blob.length > 0 && blob.toString('base64') === symbol, 'PJSR_HANDOFF_ENCODING');
    return blob;
}

function prepare(input) {
    const {basis, bootstrapRaw, review, launcherRaw, profileRaw} = input;
    for (const name of ['bundleSha256', 'brokerPublicSha256', 'trustSha256', 'subjectSha256', 'launcherSha256',
        'profileSha256', 'workloadSha256', 'nodeSha256', 'pythonSha256']) {
        need(typeof basis[name] === 'string' && PIN.test(basis[name]), 'PJSR_HANDOFF_PIN');
    }
    for (const name of ['registryDirectoryIdentity', 'claimDirectoryIdentity']) {
        need(typeof basis[name] === 'string' && IDENTITY.test(basis[name]), 'PJSR_HANDOFF_DIRECTORY');
    }
    need(typeof basis.operatorSid === 'string' && /^S-1-5-21-(?:[0-9]+-){3}[0-9]+$/.test(basis.operatorSid),
         'PJSR_HANDOFF_OPERATOR');
    need(basis.nodeSha256 === 'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484' &&
         basis.pythonSha256 === 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d',
         'PJSR_HANDOFF_RUNTIME');
    need(Buffer.isBuffer(bootstrapRaw) && hash(bootstrapRaw) === basis.bundleSha256, 'PJSR_HANDOFF_BOOTSTRAP_PIN');
    const bundle = decode(bootstrapRaw, 50000);
    need(bundle.schema === 'BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1' && bundle.serviceSid === SERVICE_SID &&
         Object.keys(bundle).join(',') === 'schema,serviceSid,publicDer,publicSha256,cipher,cipherSha256' &&
         Buffer.from(JSON.stringify(bundle) + '\n').equals(bootstrapRaw), 'PJSR_HANDOFF_BOOTSTRAP_SCHEMA');
    const publicDer = b64(bundle.publicDer);
    const cipher = b64(bundle.cipher);
    need(cipher.length <= 32768 && hash(cipher) === bundle.cipherSha256, 'PJSR_HANDOFF_BLOB_PIN');
    need(hash(publicDer) === bundle.publicSha256 && bundle.publicSha256 === basis.brokerPublicSha256 &&
         crypto.createPublicKey({key: publicDer, type: 'spki', format: 'der'}).asymmetricKeyType === 'ed25519',
         'PJSR_HANDOFF_BROKER_PIN');
    const launcher = decode(launcherRaw, 65536);
    decode(profileRaw, 65536);
    need(hash(launcherRaw) === basis.launcherSha256 && hash(profileRaw) === basis.profileSha256 &&
         launcherRaw.equals(encode(launcher)) && launcher.host === 'DSG-SHARED' &&
         launcher.operation === operation && launcher.schema === 'BKL046_MARS_PJSR_LAUNCHER_MANIFEST_V2',
         'PJSR_HANDOFF_LAUNCHER_OR_PROFILE');
    for (const name of ['trustRaw', 'subjectRaw', 'arbRaw', 'rqRaw', 'enrollmentRaw']) {
        decode(review[name], 65536);
    }
    const prohibited = () => { throw Error('PJSR_HANDOFF_NO_CLAIM'); };
    openAuthority({
        ...review,
        trustSha256: basis.trustSha256, subjectSha256: basis.subjectSha256,
        launcherSha256: basis.launcherSha256, profileSha256: basis.profileSha256,
        claimStore: {claim: prohibited}, readLease: prohibited, readTerminal: prohibited, verifyExit: prohibited,
    });
    const enrollment = decode(review.enrollmentRaw, 65536).body;
    const python = win.join(CONTROL, 'runtime', 'python', 'python.exe');
    const node = win.join(CONTROL, 'runtime', 'node', 'node.exe');
    const workerPolicy = encode({
        schema: 'BKL046_MARS_PJSR_WORKER_POLICY_V1', serviceSid: SERVICE_SID,
        operatorSid: basis.operatorSid, python, node, nodeSha256: basis.nodeSha256,
        trustSha256: basis.trustSha256, subjectSha256: basis.subjectSha256,
        launcherSha256: basis.launcherSha256, profileSha256: basis.profileSha256,
        brokerPublicSha256: basis.brokerPublicSha256, keyBlobSha256: bundle.cipherSha256,
        claimDirectoryIdentity: basis.claimDirectoryIdentity, registryDirectoryIdentity: basis.registryDirectoryIdentity,
    });
    const serviceConfiguration = encode({
        schema: 'BKL046_MARS_PJSR_WINDOWS_SERVICE_V1', serviceSid: SERVICE_SID, python,
        pythonSha256: basis.pythonSha256, workloadSha256: basis.workloadSha256, workerPolicySha256: hash(workerPolicy),
    });
    const clientConfiguration = encode({
        trustSha256: basis.trustSha256, subjectSha256: basis.subjectSha256,
        launcherSha256: basis.launcherSha256, profileSha256: basis.profileSha256,
        brokerPublicSha256: basis.brokerPublicSha256, serviceConfigurationSha256: hash(serviceConfiguration),
        request: enrollment.request, nonce: enrollment.nonce,
    });
    return new Map([
        ['worker-config.json', workerPolicy],
        ['service/service-config.json', serviceConfiguration],
        ['configuration.json', clientConfiguration],
        ['broker.pub.der', publicDer],
        ['broker-key.dpapi', cipher],
    ]);
}

module.exports = {prepare, encode, SERVICE_SID};
