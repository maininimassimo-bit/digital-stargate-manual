'use strict';

const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const repo = 'maininimassimo-bit/digital-stargate-manual';
const ownerLogin = 'maininimassimo-bit';
const ownerId = 304545711;
const repoId = 1299488083;
const issue = 'https://api.github.com/repos/' + repo + '/issues/659';
const directory = 'docs/project/bkl051-f06-trust';
const verifierSha256 = '504fc17fb14f0a0f5b6fb73be98bfe1971c4cd26ece607919306942745004185';
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const marker = /^DSG BKL051 F06 TRUST V1 ([0-9a-f]{40}) ([0-9a-f]{64})$/;

function identify(comment, id) {
    assert.equal(comment.id, id, 'F06_GITHUB_COMMENT_ID');
    assert.equal(comment.issue_url, issue, 'F06_GITHUB_COMMENT_PR');
    assert.equal(comment.user?.id, ownerId, 'F06_GITHUB_COMMENT_OWNER_ID');
    assert.equal(comment.user?.login, ownerLogin, 'F06_GITHUB_COMMENT_OWNER_LOGIN');
    assert.equal(comment.author_association, 'OWNER', 'F06_GITHUB_COMMENT_OWNER_ROLE');
    assert.equal(typeof comment.body, 'string', 'F06_GITHUB_COMMENT_BODY');
    const lines = comment.body.split(/\r?\n/).filter(line => marker.test(line));
    assert.equal(lines.length, 1, 'F06_GITHUB_ATTESTATION_MARKER');
    const [,commit, attestationSha256] = marker.exec(lines[0]);
    return {commit,attestationSha256};
}

function fromGitHub(api, file, commit) {
    const leaf = directory + '/' + file;
    const record = api('contents/' + leaf + '?ref=' + commit);
    assert.deepEqual([record.type, record.path, record.encoding], ['file', leaf, 'base64'], 'F06_GITHUB_CONTENT_SOURCE');
    assert(Number.isSafeInteger(record.size) && record.size > 0 && record.size <= 65536, 'F06_GITHUB_CONTENT_SIZE');
    const raw = Buffer.from(record.content.replace(/\s/g,''), 'base64');
    assert.equal(raw.length, record.size, 'F06_GITHUB_CONTENT_BYTES');
    return raw;
}

function acquire(api, id, check, options) {
    assert(Number.isSafeInteger(id) && id > 0, 'F06_GITHUB_ID_ARGUMENT');
    const pull = api('pulls/659');
    assert.deepEqual([pull.number, pull.base?.repo?.id, pull.base?.repo?.owner?.id],
                     [659, repoId, ownerId], 'F06_GITHUB_REPO_IDENTITY');
    const comment = api('issues/comments/' + id);
    const {commit, attestationSha256} = identify(comment, id);
    const resolved = api('commits/' + commit);
    assert.equal(resolved.sha, commit, 'F06_GITHUB_COMMIT_PIN');
    const attestationRaw = fromGitHub(api, 'attestation.json', commit);
    assert.equal(sha(attestationRaw), attestationSha256, 'F06_GITHUB_ATTESTATION_PIN');
    const trustRaw = fromGitHub(api, 'trust.json', commit);
    const trustSha256 = sha(trustRaw);
    const verified = check({...options, attestationRaw:Buffer.from(attestationRaw), trustRaw:Buffer.from(trustRaw),
                            authenticatedAttestationSha256: attestationSha256});
    assert.deepEqual([verified.status, verified.attestationSha256, verified.trustSha256,
                      verified.reviewOrGrantIssued, verified.admissionRequested],
        ['VERIFIED_INPUT_FOR_NEW_FREEZE', attestationSha256, trustSha256, false, false], 'F06_GITHUB_RECEIPT_SCOPE');
    const second = api('issues/comments/' + id);
    assert.deepEqual(identify(second,id), {commit,attestationSha256}, 'F06_GITHUB_ATTESTATION_CHANGED');
    assert.equal(second.updated_at, comment.updated_at, 'F06_GITHUB_ATTESTATION_EDITED');
    return {protocol:'DSG_BKL051_F06_FREEZE_INPUT_V1',
        receipt:{...verified, commentId:id, commentUpdatedAt:comment.updated_at, commit,
                 verificationOnly:true, gateWritten:false},
        publicInputs:{attestationBase64:attestationRaw.toString('base64'), trustBase64:trustRaw.toString('base64')}};
}

function main() {
    const [comment, candidateDir, materialPath, verifierFile, ...extra] = process.argv.slice(2);
    assert(comment && candidateDir && materialPath && verifierFile && extra.length === 0, 'F06_GITHUB_ARGUMENTS');
    const verifierPath = path.resolve(verifierFile);
    const bytes = fs.readFileSync(verifierPath);
    assert.equal(sha(bytes), verifierSha256, 'F06_GITHUB_VERIFIER_PIN');
    const module = {exports:{}};
    const compile = require('node:vm').compileFunction;
    compile(bytes.toString('utf8'), ['require','module'], {filename:verifierPath})(id => {
        assert(['node:crypto','node:fs','node:path','node:vm'].includes(id), 'F06_GITHUB_VERIFIER_IMPORT');
        return require(id);
    },module);
    const api = suffix => JSON.parse(execFileSync('gh',['api','repos/'+repo+'/'+suffix],
        {encoding:'utf8',timeout:20000,maxBuffer:2*1024*1024}));
    const handoff = acquire(api, Number(comment), module.exports.verify, {
        candidateDir:path.resolve(candidateDir), materialPath:path.resolve(materialPath), nowMs:Date.now()
    });
    console.log(JSON.stringify(handoff));
}

module.exports={acquire};
if (require.main === module) {
    try { main(); }
    catch (error) {
        console.error(error.message);
        process.exitCode = 1;
    }
}
