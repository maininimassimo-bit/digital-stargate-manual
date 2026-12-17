'use strict';

const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');

const repo = 'maininimassimo-bit/digital-stargate-manual';
const repoId = 1299488083;
const ownerId = 304545711;
const ownerLogin = 'maininimassimo-bit';
const issue = `https://api.github.com/repos/${repo}/issues/659`;
const marker = /^DSG BKL051 F06 TRUST V1 ([0-9a-f]{40}) ([0-9a-f]{64})$/;
const prefix = 'DSG BKL051 F06 TRUST V1';

function discover(pull, pages) {
    assert.deepEqual([pull.number, pull.base?.repo?.id, pull.base?.repo?.owner?.id],
        [659, repoId, ownerId], 'F06_DISCOVERY_REPO_IDENTITY');
    assert(Array.isArray(pages) && pages.every(Array.isArray), 'F06_DISCOVERY_PAGES');

    const matches = new Map();
    const malformed = new Set();
    const seen = new Map();
    let unchangedOwnerComments = 0;
    for (const comment of pages.flat()) {
        if (comment.issue_url !== issue || comment.user?.id !== ownerId ||
                comment.user?.login !== ownerLogin || comment.author_association !== 'OWNER') continue;
        assert(Number.isSafeInteger(comment.id) && comment.id > 0 && typeof comment.body === 'string',
            'F06_DISCOVERY_COMMENT');
        const content = [comment.body, comment.updated_at];
        if (seen.has(comment.id)) {
            assert.deepEqual(seen.get(comment.id), content, 'F06_DISCOVERY_COMMENT_CHANGED_IN_PAGINATION');
            continue;
        }
        seen.set(comment.id, content);
        const lines = comment.body.split(/\r?\n/).filter(line => line.trimStart().startsWith(prefix));
        if (lines.length === 0) {
            unchangedOwnerComments++;
            continue;
        }
        const match = lines.length === 1 ? marker.exec(lines[0]) : null;
        if (!match) {
            malformed.add(comment.id);
            continue;
        }
        const [, commit, attestationSha256] = match;
        const key = `${commit}/${attestationSha256}`;
        const last = matches.get(key);
        if (!last || comment.id > last.commentId) {
            matches.set(key, { commentId: comment.id, commit, attestationSha256 });
        }
    }
    const result = { protocol: 'DSG_BKL051_F06_ATTESTATION_DISCOVERY_V1', eligibleOwnerComments: seen.size,
        ownerCommentsWithoutF06Marker: unchangedOwnerComments,
        malformedOwnerMarkerComments: [...malformed].sort((a, b) => a - b), admissionRequested: false, staged: false };
    if (matches.size === 0) return { ...result, status: malformed.size > 0 ? 'OWNER_F06_MARKER_MALFORMED' : 'WAITING_FOR_OWNER_F06_MARKER' };
    if (matches.size > 1) return { ...result, status: 'MULTIPLE_OWNER_F06_ATTESTATIONS',
        commentIds: [...matches.values()].map(item => item.commentId).sort((a, b) => a - b) };
    return { ...result, status: 'CANDIDATE_TO_VERIFY', candidate: [...matches.values()][0] };
}

function main() {
    assert.equal(process.argv.length, 2, 'F06_DISCOVERY_ARGUMENTS');
    const options = { encoding: 'utf8', timeout: 30000, maxBuffer: 8 * 1024 * 1024 };
    const endpoint = suffix => `repos/${repo}/${suffix}`;
    const pull = JSON.parse(execFileSync('gh', ['api', endpoint('pulls/659')], options));
    const comments = JSON.parse(execFileSync('gh', ['api', '--paginate', '--slurp',
        endpoint('issues/659/comments?per_page=100')], options));
    console.log(JSON.stringify(discover(pull, comments)));
}

module.exports = { discover };
if (require.main === module) {
    try { main(); }
    catch (error) { console.error(error.message); process.exitCode = 1; }
}
