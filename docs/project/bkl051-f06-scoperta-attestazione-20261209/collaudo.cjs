'use strict';

const assert = require('node:assert/strict');
const { discover } = require('./individua.cjs');
const { acquire } = require('../BKL051-F06-Consegna-Fiducia-20261209/acquisisci.cjs');
const { createHash } = require('node:crypto');

const issue = 'https://api.github.com/repos/maininimassimo-bit/digital-stargate-manual/issues/659';
const repo = { id: 1299488083, owner: { id: 304545711 } };
const pull = { number: 659, base: { repo } };
const statement = Buffer.from('public fixture statement');
const trust = Buffer.from('public fixture trust');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const commit = 'a'.repeat(40);
const leaf = 'docs/project/bkl051-f06-trust';
const line = `DSG BKL051 F06 TRUST V1 ${commit} ${sha(statement)}`;
const owner = (id, body, extra = {}) => ({ id, body, issue_url: issue, author_association: 'OWNER',
    user: { id: repo.owner.id, login: 'maininimassimo-bit' }, updated_at: '2026-12-09T12:00:00Z', ...extra });
const real = owner(5, `Autorizzazione F06\r\n${line}`);
const wrongOwner = owner(4, line, { user: { id: 9, login: 'maininimassimo-bit' } });
const wrongIssue = owner(3, line, { issue_url: issue.replace('659', '658') });
const wrongRole = owner(6, line, { author_association: 'COLLABORATOR' });
const mars = owner(1, 'DSG BKL046 MARS TRUST');
const malformed = owner(2, line + '\n' + line);

assert.equal(discover(pull, [[mars, wrongOwner, wrongIssue, wrongRole]]).status, 'WAITING_FOR_OWNER_F06_MARKER');
assert.equal(discover(pull, [[malformed]]).status, 'OWNER_F06_MARKER_MALFORMED');
const selected = discover(pull, [[mars, malformed, wrongOwner], [real, wrongIssue, wrongRole], [real]]);
assert.equal(selected.status, 'CANDIDATE_TO_VERIFY');
assert.equal(selected.eligibleOwnerComments, 3);
assert.deepEqual(selected.candidate, { commentId: 5, commit, attestationSha256: sha(statement) });
assert.deepEqual(selected.malformedOwnerMarkerComments, [2]);
assert.equal(discover(pull, [[real], [owner(7, line)]]).candidate.commentId, 7);
assert.equal(discover(pull, [[real], [owner(8, line.replace(commit, 'b'.repeat(40)))]]).status,
    'MULTIPLE_OWNER_F06_ATTESTATIONS');
assert.throws(() => discover(pull, [[real], [{ ...real, body: 'edited' }]]), /COMMENT_CHANGED_IN_PAGINATION/);
assert.throws(() => discover({ ...pull, base: { repo: { ...repo, id: 0 } } }, [[real]]), /REPO_IDENTITY/);

const record = (name, raw) => ({ path: `${leaf}/${name}`, type: 'file', encoding: 'base64',
    size: raw.length, content: raw.toString('base64') });
const api = suffix => {
    if (suffix === 'pulls/659') return pull;
    if (suffix === 'issues/comments/5') return real;
    if (suffix === `commits/${commit}`) return { sha: commit };
    if (suffix === `contents/${leaf}/attestation.json?ref=${commit}`) return record('attestation.json', statement);
    if (suffix === `contents/${leaf}/trust.json?ref=${commit}`) return record('trust.json', trust);
    throw new Error('Unexpected API request');
};
const result = acquire(api, selected.candidate.commentId, input => {
    assert(input.attestationRaw.equals(statement) && input.trustRaw.equals(trust));
    return { status: 'VERIFIED_INPUT_FOR_NEW_FREEZE', attestationSha256: sha(statement),
        trustSha256: sha(trust), reviewOrGrantIssued: false, admissionRequested: false };
}, {});
assert.equal(result.receipt.commentId, selected.candidate.commentId);
console.log(JSON.stringify({ paginationAndAuthorChecked: true, marsIgnored: true, malformedReported: true,
    correctedMarkerCanProceed: true, distinctCandidatesReported: true, editedPaginationRejected: true,
    candidateHandedToExistingAcquisition: true, nativeTrial: false, staged: false }));
