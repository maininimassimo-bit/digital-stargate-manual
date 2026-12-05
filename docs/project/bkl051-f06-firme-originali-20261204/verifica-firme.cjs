'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');

const roles = new Map([
    ['camera-attestation.original','camera'],
    ['session-1-acquisition.original','acquisition'],
    ['session-1-clock.original','clock'],
    ['session-2-acquisition.original','acquisition'],
    ['session-2-clock.original','clock'],
]);
const protocol = 'DSG_BKL051_F06_CAPTURE_EVIDENCE_V1';
const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value) && value !== '0'.repeat(64);
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const need = (condition, reason) => { if (!condition) throw Error(reason); };

function canonical(value) {
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    if (value !== null && typeof value === 'object') {
        return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join(',') + '}';
    }
    return JSON.stringify(value);
}

function parseCanonical(raw, code) {
    let value;
    try { value = JSON.parse(raw.toString('utf8')); } catch { throw Error(code); }
    need(Buffer.from(canonical(value)).equals(raw), code);
    return value;
}

function fields(record, expected, code) {
    need(record !== null && typeof record === 'object' && !Array.isArray(record), code);
    const keys = Object.keys(record).sort();
    need(keys.length === expected.length &&
        [...expected].sort().every((key, index) => keys[index] === key), code);
}

function key(encoded) {
    const der = Buffer.from(typeof encoded === 'string' ? encoded : '', 'base64');
    need(der.toString('base64') === encoded && der.length === 44, 'EVIDENCE_PUBLIC_KEY');
    let parsed;
    try { parsed = crypto.createPublicKey({key:der, format:'der', type:'spki'}); }
    catch { throw Error('EVIDENCE_PUBLIC_KEY'); }
    need(parsed.asymmetricKeyType === 'ed25519' &&
        parsed.export({format:'der', type:'spki'}).equals(der), 'EVIDENCE_PUBLIC_KEY');
    return parsed;
}

function statement(report, context, trustSha256, item, role) {
    return Buffer.from(canonical({
        protocol, context, trustSha256,
        planSha256:report.planSha256, telemetrySha256:report.telemetrySha256,
        file:item.file, bytes:item.bytes, sha256:item.sha256, role,
    }));
}

function verify({report, context, trustRaw, expectedTrustSha256, signaturesRaw}) {
    need(digest(context), 'EVIDENCE_CONTEXT');
    need(digest(expectedTrustSha256) && hash(trustRaw) === expectedTrustSha256, 'EVIDENCE_TRUST_PIN');
    const trust = parseCanonical(trustRaw, 'EVIDENCE_TRUST_ENCODING');
    fields(trust, ['protocol','context','publicKeys'], 'EVIDENCE_TRUST_FIELDS');
    need(trust.protocol === protocol && trust.context === context, 'EVIDENCE_TRUST_SCOPE');
    fields(trust.publicKeys, [...new Set(roles.values())], 'EVIDENCE_TRUST_ROLES');
    const keys = new Map(Object.entries(trust.publicKeys).map(([role, encoded]) => [role,key(encoded)]));
    need(report && typeof report === 'object' && report.schema === 'BKL051_F06_CAPTURE_SOURCE_BINDING_V1' &&
        digest(report.planSha256) && digest(report.telemetrySha256) &&
        Array.isArray(report.slots) && report.slots.length === 240 &&
        report.headerBridge && report.headerBridge.checkedHeaders === 240 &&
        Array.isArray(report.sourceFiles) && report.sourceFiles.length === roles.size, 'EVIDENCE_CAPTURE_REPORT');
    const attestation = parseCanonical(signaturesRaw, 'EVIDENCE_SIGNATURE_ENCODING');
    fields(attestation, ['signatures'], 'EVIDENCE_SIGNATURE_FIELDS');
    fields(attestation.signatures, [...roles.keys()], 'EVIDENCE_SIGNATURE_ROSTER');
    const seen = new Set();
    for (const item of report.sourceFiles) {
        const role = roles.get(item.file);
        need(role && !seen.has(item.file) && digest(item.sha256) &&
            Number.isSafeInteger(item.bytes) && item.bytes > 0, 'EVIDENCE_ORIGINAL_ROSTER');
        seen.add(item.file);
        const encoded = attestation.signatures[item.file];
        const signature = Buffer.from(typeof encoded === 'string' ? encoded : '', 'base64');
        need(signature.length === 64 && signature.toString('base64') === encoded, 'EVIDENCE_SIGNATURE_FORMAT');
        need(crypto.verify(null, statement(report,context,expectedTrustSha256,item,role),
            keys.get(role),signature), 'EVIDENCE_SIGNATURE_INVALID');
    }
    return {
        schema:'BKL051_F06_CAPTURE_EVIDENCE_SIGNATURE_CHECK_V1',
        context, trustSha256:expectedTrustSha256,
        verifiedSourceSignatures:seen.size, verifiedSlots:report.slots.length,
        verifiedCryptographicSignatures:true, physicalOriginProvenByVerifier:false,
        r4AdmissionRequested:false,
    };
}

function bounded(file, cap) {
    const info = fs.lstatSync(file);
    need(info.isFile() && info.nlink === 1 && info.size > 0 && info.size <= cap, 'EVIDENCE_FILE');
    const data = fs.readFileSync(file);
    need(data.length === info.size, 'EVIDENCE_FILE');
    return data;
}

function readReport() {
    const parts = [];
    let total = 0;
    const chunk = Buffer.alloc(8192);
    for (;;) {
        const size = fs.readSync(0,chunk,0,chunk.length,null);
        if (!size) break;
        total += size;
        need(total <= 262144, 'EVIDENCE_CAPTURE_REPORT_SIZE');
        parts.push(Buffer.from(chunk.subarray(0,size)));
    }
    return Buffer.concat(parts);
}
if (require.main === module) {
    try {
        const [context, trustFile, expectedTrustSha256, signaturesFile] = process.argv.slice(2);
        need(process.argv.length === 6, 'EVIDENCE_ARGUMENTS');
        const result = verify({
            report:JSON.parse(readReport()), context,
            trustRaw:bounded(trustFile,65536), expectedTrustSha256,
            signaturesRaw:bounded(signaturesFile,65536),
        });
        process.stdout.write(JSON.stringify(result)+'\n');
    } catch (error) {
        process.stderr.write(error.message+'\n');
        process.exitCode = 1;
    }
}

module.exports = {canonical, hash, statement, verify};


