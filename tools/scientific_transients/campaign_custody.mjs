/** Local custody for the entire reviewed triplet, before any R4 request.
 * Requires one externally protected, rollback-protected local ledger and
 * authoritative pins. Never initialize on a missing or damaged ledger.
 */
import { DatabaseSync } from 'node:sqlite';
import { createHash } from 'node:crypto';
import { lstatSync, realpathSync } from 'node:fs';
import { isAbsolute, normalize } from 'node:path';
import { inspectReviews, inspectServiceScope } from './campaign_review_chain.mjs';

function requireState(ok) {
    if (!ok) throw new Error('S1_CUSTODY_INVALID');
}

function checkFile(path, identity) {
    requireState(isAbsolute(path) && normalize(path) === path && realpathSync.native(path) === path);
    const stat = lstatSync(path, {bigint:true});
    requireState(stat.isFile() && stat.nlink === 1n && stat.ino > 0n && stat.size > 0n
        && identity === [stat.dev,stat.ino,stat.birthtimeNs].join(':'));
}

// Deliberately no installer, recovery, deletion or release method.
export function consumeReviews(input) {
    return consume(input, false);
}

export function consumeServiceReviews(input) {
    return consume(input, true);
}

// Caller supplies a protected plan budget, never a request field.
export function consumeWindowedServiceReviews(input, requiredMs) {
    requireState(Number.isSafeInteger(requiredMs) && requiredMs > 0);
    return consume(input, true, requiredMs);
}

// Read the three independently validated OperatorPlan files in frame order.
// Only the first two execution timeouts precede the last launch.
export function consumePlannedServiceReviews(input, plans, overheadMs, policySha256) {
    requireState(Array.isArray(plans) && plans.length === 3
        && Number.isSafeInteger(overheadMs) && overheadMs > 0
        && typeof policySha256 === 'string' && /^[a-f0-9]{64}$/.test(policySha256));
    const copies = Array.from({length:3}, (_,i) => {
        const raw = plans[i];
        requireState(Buffer.isBuffer(raw) && raw.length > 0 && raw.length <= 1048576);
        return Buffer.from(raw);
    });
    return consume(input, true, 0, {copies,overheadMs,policySha256});
}

function planBudget({copies,overheadMs,policySha256}, subject, scope, ledgerRef, reviewed) {
    const sha = b => createHash('sha256').update(b).digest('hex');
    const pin = ['DSG_S1_WINDOW_V1',ledgerRef,reviewed.reviewRef,reviewed.subjectSha256,
        scope.activationSha256,overheadMs];
    requireState(sha(JSON.stringify(pin)) === policySha256);
    let ms = overheadMs;
    for (const [i,raw] of copies.entries()) {
        const frame = subject.frames[i];
        requireState(sha(raw) === frame.operatorPlanSha256);
        const plan = JSON.parse(raw.toString('utf8'));
        // The Python plan writer emits compact, sorted, ASCII JSON. Reject
        // duplicate fields and ambiguous number encodings even if repinned.
        const canonical = JSON.stringify(plan, (_,v) =>
            v && typeof v === 'object' && !Array.isArray(v)
                ? Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])) : v)
            .replace(/[\u007f-\uffff]/g, c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
        requireState(Buffer.from(canonical).equals(raw));
        const seconds = plan.timeoutSeconds;
        requireState(plan.protocol === 'DSG_TRANSIENT_OPERATOR_PLAN_V1'
            && plan.operationRef === frame.operationRef && plan.reservationRef === frame.reservationRef
            && plan.manifestSha256 === frame.manifestSha256
            && Number.isSafeInteger(seconds) && seconds >= 1 && seconds <= 900);
        if (i < 2) ms += seconds * 1000;
    }
    requireState(Number.isSafeInteger(ms));
    return ms;
}

function claimIds(checked, subject, scope) {
    const claims = [checked.reviewRef, checked.subjectSha256, subject.intentSha256,
        subject.selectionSha256, subject.handoffSha256, checked.ownerSha256,
        ...subject.frames.flatMap(frame => [frame.operationRef, frame.reservationRef])];
    if (scope) claims.push(scope.nonce, scope.contextSha256, scope.proofSetSha256, scope.activationSha256);
    requireState(new Set(claims).size === claims.length);
    return claims;
}

// Historical correlation on a protected, quiescent ledger. Never return a
// consumption receipt or use the caller's live clock to extend a window.
export function inspectServiceClaims({path, identity, ledgerRef, reviews, service}) {
    checkFile(path, identity);
    const db = new DatabaseSync(path, {readOnly:true});
    try {
        db.exec('PRAGMA trusted_schema=OFF; PRAGMA query_only=ON; BEGIN');
        checkFile(path, identity);
        const roots = db.prepare('SELECT protocol, ledger FROM metadata').all();
        requireState(roots.length === 1 && roots[0].protocol === 'DSG_S1_SERVICE_CONSUMPTION_V1'
            && roots[0].ledger === ledgerRef && db.prepare('PRAGMA journal_mode').get().journal_mode === 'delete');
        const inputs = {...reviews};
        const anchor = db.prepare('SELECT consumed FROM claims WHERE id=?').all(inputs.reviewRef);
        requireState(anchor.length === 1);
        const nowMs = anchor[0].consumed;
        const checked = inspectReviews({...inputs, nowMs});
        const scope = inspectServiceScope(inputs, service, ledgerRef, nowMs);
        const ids = claimIds(checked, JSON.parse(inputs.subjectRaw.toString('utf8')), scope);
        const rows = db.prepare(`SELECT id, review, owner, consumed FROM claims
            WHERE review=? OR owner=? OR id IN (${ids.map(() => '?').join(',')})`)
            .all(checked.reviewRef, checked.ownerSha256, ...ids);
        const remaining = new Set(ids);
        requireState(rows.length === ids.length && rows.every(row => remaining.delete(row.id)
            && row.review === checked.reviewRef && row.owner === checked.ownerSha256
            && row.consumed === nowMs));
        checkFile(path, identity);
        return Object.freeze({state:'MATCHED_HISTORICAL_CLAIMS', count:rows.length,
            implicitReplay:false, launchAuthorized:false, releaseAuthorized:false});
    } finally {
        db.close();
    }
}

function consume({path, identity, ledgerRef, reviews, clock, service}, serviceMode, requiredMs = 0, policy = null) {
    requireState(typeof ledgerRef === 'string' && /^[a-f0-9]{32}$/.test(ledgerRef));
    checkFile(path, identity);
    const db = new DatabaseSync(path);
    let result;
    try {
        db.exec('PRAGMA trusted_schema=OFF; PRAGMA synchronous=EXTRA; PRAGMA busy_timeout=3000;');
        requireState(db.prepare('PRAGMA journal_mode').get().journal_mode === 'delete'
            && db.prepare('PRAGMA synchronous').get().synchronous === 3);
        db.exec('BEGIN IMMEDIATE');
        checkFile(path, identity);
        const roots = db.prepare('SELECT protocol, ledger FROM metadata').all();
        const protocol = serviceMode ? 'DSG_S1_SERVICE_CONSUMPTION_V1' : 'DSG_S1_CONSUMPTION_V1';
        requireState(roots.length === 1 && roots[0].protocol === protocol
            && roots[0].ledger === ledgerRef);
        // Verify exactly the bytes from which claim keys will be derived.
        const inputs = {...reviews};
        for (const name of ['subjectRaw','trustRaw','arbRaw','rqRaw','ownerRaw']) {
            requireState(Buffer.isBuffer(inputs[name]));
            inputs[name] = Buffer.from(inputs[name]);
        }
        const nowMs = clock();
        const reviewed = inspectReviews({...inputs, nowMs});
        const subject = JSON.parse(inputs.subjectRaw.toString('utf8'));
        const scope = serviceMode ? inspectServiceScope(inputs, service, ledgerRef, nowMs) : null;
        const checked = scope ? {...reviewed, expiresMs:Math.min(scope.expiresMs,reviewed.expiresMs)} : reviewed;
        if (policy) requiredMs = planBudget(policy, subject, scope, ledgerRef, reviewed);
        requireState(checked.expiresMs - nowMs > requiredMs);
        const claims = claimIds(checked, subject, scope);
        const insert = db.prepare('INSERT INTO claims (id, review, owner, consumed) VALUES (?,?,?,?)');
        const lookup = db.prepare('SELECT review, owner, consumed FROM claims WHERE id=?');
        for (const id of claims) {
            requireState(lookup.all(id).length === 0);
            requireState(insert.run(id, checked.reviewRef, checked.ownerSha256, nowMs).changes === 1);
        }
        function verify() {
            checkFile(path, identity);
            for (const id of claims) {
                const rows = lookup.all(id);
                requireState(rows.length === 1 && rows[0].review === checked.reviewRef
                    && rows[0].owner === checked.ownerSha256 && rows[0].consumed === nowMs);
            }
            const at = clock();
            requireState(Number.isSafeInteger(at) && nowMs <= at && checked.expiresMs - at > requiredMs);
            return at;
        }
        const beforeCommit = verify();
        db.exec('COMMIT');
        requireState(verify() >= beforeCommit);
        const serviceReceipt = scope ? {serviceActivationSha256:scope.activationSha256} : {};
        if (policy) Object.assign(serviceReceipt, {windowPolicySha256:policy.policySha256,requiredMs});
        result = Object.freeze({...checked, ...serviceReceipt, consumedMs:nowMs, ledgerRef});
    } catch {
        if (db.isTransaction) db.exec('ROLLBACK');
        throw new Error('S1_CUSTODY_UNCONFIRMED_NO_RETRY');
    } finally {
        db.close();
    }
    return result;
}
