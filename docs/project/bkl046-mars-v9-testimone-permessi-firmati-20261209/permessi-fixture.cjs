'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const operation = 'BKL046_MARS_ZTF_ORIENTATION_ONLY';

function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object') return '{' + Object.keys(value).sort()
        .map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    return JSON.stringify(value);
}
const encode = value => Buffer.from(canonical(value));

function fixture(stage, { admission, claimSha256, sessionNonce, corruptRelease }) {
    const source = path.join(stage, 'probe', 'autorita-sonda.cjs');
    assert.equal(sha(fs.readFileSync(source)), 'fdc8cf7467293ca4c77a665034c53c3daa2d04bce7609f41917a1296c95b4960');
    assert(admission.operation === operation && typeof corruptRelease === 'boolean');
    const { openProbeAuthority } = require(source);
    const roles = ['arb', 'rq', 'deployment', 'operator'];
    const keys = Object.fromEntries(roles.map(role => [role, crypto.generateKeyPairSync('ed25519')]));
    const publicKeys = Object.fromEntries(roles.map(role => [role,
        keys[role].publicKey.export({ type: 'spki', format: 'der' }).toString('base64')]));
    const sign = (body, role) => encode({ body, signature: crypto.sign(null, encode(body), keys[role].privateKey).toString('base64') });
    const trustRaw = encode({ schema: 'ZTF_ORIENTATION_ROLE_TRUST_V1', ...publicKeys });
    const installed = Object.fromEntries(['launcherSha256', 'pixInsightSha256', 'r4ManifestSha256', 'frozenInputsSha256']
        .map(name => [name, sha(Buffer.from(`fixture:${name}`))]));
    const subjectRaw = encode({ schema: 'ZTF_ORIENTATION_SUBJECT_V1', operation, host: 'DSG-SHARED',
        qualification: 'READ_ONLY_ORIENTATION', ...installed });
    const subjectSha256 = sha(subjectRaw);
    const approval = { schema: 'ZTF_ORIENTATION_REVIEW_V1', operation, subjectSha256, decision: 'APPROVED' };
    const arbRaw = sign({ ...approval, role: 'ARB' }, 'arb');
    const rqRaw = sign({ ...approval, role: 'RQ', arbSha256: sha(arbRaw) }, 'rq');
    const now = Date.now();
    const times = { notBeforeMs: now-1000, expiresAtMs: now+30000 };
    const enrollmentRaw = sign({ schema: 'ZTF_ORIENTATION_ENROLLMENT_V1', operation, sessionNonce,
        subjectSha256, arbSha256: sha(arbRaw), rqSha256: sha(rqRaw), operatorPublic: publicKeys.operator, ...times }, 'deployment');
    const ownerRaw = sign({ schema: 'ZTF_ORIENTATION_OPERATOR_GRANT_V1', operation, sessionNonce,
        enrollmentSha256: sha(enrollmentRaw), maxStarts: 1, actions: ['ACQUIRE', 'START_ORIENTATION_PROBE',
            'CLOSE_ORIENTATION_PROBE', 'RELEASE_ORIENTATION_PROBE'], ...times }, 'operator');
    let prepared, closing, exitProof;
    let claimed = false, bound = false;
    const claimStore = {
        claim() { assert(!claimed); claimed = true; return { sessionNonce, recordSha256: claimSha256 }; },
        bind(_, claim, live) { assert(claimed && !bound && claim.recordSha256 === claimSha256 && live === admission); bound = true; },
        join(_, claim, live) { assert(bound && claim.recordSha256 === claimSha256 && live === admission); },
    };
    const options = { trustRaw, trustSha256: sha(trustRaw), subjectRaw, subjectSha256, arbRaw, rqRaw, enrollmentRaw,
        ownerRaw, installed, claimStore, readLive: () => admission, readPrepared: () => prepared,
        readCloseEvidence: () => closing, readExitEvidence: () => exitProof };
    const consumer = openProbeAuthority(options);
    const issuer = openProbeAuthority({ ...options, signInsideVault: raw => crypto.sign(null, raw, keys.operator.privateKey) });
    const claim = consumer.acquire();
    assert(consumer.bind() && issuer.join(claim));
    return {
        start(request) {
            prepared = request;
            const packet = issuer.issue(request);
            return consumer.consumeStart(consumer.start(request, packet), request);
        },
        close(request) {
            closing = request;
            const packet = issuer.issue(request);
            return consumer.close(request, packet);
        },
        consumeClose({ ticket, request }) { return consumer.consumeClose(ticket, request); },
        release({ request, proof }) {
            exitProof = proof;
            let packet = issuer.issue(request);
            if (corruptRelease) {
                const broken = JSON.parse(packet);
                broken.signature = Buffer.alloc(64).toString('base64');
                packet = encode(broken);
            }
            return { decision: consumer.release(proof, packet), packet: packet.toString('base64') };
        },
    };
}

async function main(stage) {
    let authority;
    for await (const line of readline.createInterface({ input: process.stdin })) {
        try {
            const { name, argument } = JSON.parse(line);
            if (name === 'configure') {
                assert(!authority);
                authority = fixture(stage, argument);
                console.log(JSON.stringify({ ok: true, result: true }));
                continue;
            }
            assert(['start', 'close', 'consumeClose', 'release'].includes(name));
            console.log(JSON.stringify({ ok: true, result: authority[name](argument) }));
        } catch (error) {
            console.log(JSON.stringify({ ok: false, error: error.message }));
            return;
        }
    }
}

main(process.argv[2]).catch(error => { console.error(error); process.exitCode = 1; });
