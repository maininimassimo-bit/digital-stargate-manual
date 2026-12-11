'use strict';

const crypto = require('node:crypto');
const consumed = new WeakSet();
const bounded = 4096;
const reservationFormat = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const decimal = /^[1-9][0-9]{0,19}$/;
const identity = /^[a-f0-9]{32}$/;

function need(condition, reason) {
    if (!condition) throw Error('R4_LAUNCH_HANDOFF_' + reason);
}

function checkPin(pin) {
    need(Array.isArray(pin) && pin.length === 2 && typeof pin[0] === 'string' && decimal.test(pin[0]) &&
         typeof pin[1] === 'string' && identity.test(pin[1]), 'LOCK_PIN_REQUIRED');
}

async function deliver({guard, child, ready, bound, operation, lockPin}) {
    checkPin(lockPin);
    const pipe = child.stdio?.[4], ack = child.stdio?.[5];
    need(pipe && ack && pipe !== ack && pipe.writable && ack.readable &&
         !child.stdio.slice(0,4).includes(pipe) && !child.stdio.slice(0,4).includes(ack) &&
         child.exitCode === null && child.signalCode === null && guard.exitCode === null &&
         guard.signalCode === null && !consumed.has(child), 'ORIGINAL_PIPES');
    consumed.add(child);
    try {
        need(typeof operation === 'string' && identity.test(operation) &&
             typeof ready.reservation === 'string' && reservationFormat.test(ready.reservation) &&
             Array.isArray(ready.guardian) && ready.guardian.length === 2 && ready.guardian[0] === guard.pid &&
             typeof ready.guardian[1] === 'string' && decimal.test(ready.guardian[1]) &&
             Array.isArray(ready.lock) && ready.lock.length === 2 &&
             ready.lock[0] === lockPin[0] && ready.lock[1] === lockPin[1], 'CUSTODIAN_SCOPE');
        need(bound.launchCustody && typeof bound.launchCustody === 'object', 'JOB_HANDOFF_REQUIRED');
        const {jobCustody:job, ...packet} = bound.launchCustody;
        need(job && Object.keys(job).sort().join(',') === 'budget,handle,protocol,revocation' &&
             job.protocol === 'DSG_PI_TEMPORARY_JOB_HANDLE_V2' &&
             typeof job.handle === 'string' && decimal.test(job.handle) &&
             BigInt(job.handle) < ((1n << 64n) - 1n) && typeof job.revocation==='string' &&
             decimal.test(job.revocation) && BigInt(job.revocation)<((1n<<64n)-1n), 'TEMPORARY_JOB_SCOPE');
        const exact = (a,b) => Array.isArray(a) && a.length === 2 && a[0] === b[0] && a[1] === b[1];
        need(packet && packet.protocol === 'DSG_PI_ORIGINAL_LAUNCH_CUSTODY_V1' &&
             packet.reservation === ready.reservation && packet.operation === operation &&
             exact(packet.parent,[child.pid,bound.creationFiletime]) && exact(packet.guardian,ready.guardian) &&
             exact(packet.lock,lockPin), 'ORIGINAL_PACKET');
        need(job.budget && typeof job.budget === 'object' && !Array.isArray(job.budget), 'BUDGET_PACKET');
        const orderedBudget = Object.fromEntries(Object.keys(job.budget).sort().map(key => [key,job.budget[key]]));
        const orderedJob={budget:orderedBudget,handle:job.handle,protocol:job.protocol,revocation:job.revocation};
        const jobSha256 = crypto.createHash('sha256').update(JSON.stringify(orderedJob)).digest('hex');
        const frame = Buffer.from(JSON.stringify({
            protocol:'DSG_PI_LAUNCH_JOB_HANDOFF_V1',
            expected:{operation,reservation:ready.reservation,guardian:ready.guardian,lock:lockPin},
            packet, job
        })+'\n','ascii');
        need(frame.length <= bounded, 'FRAME_BOUND');

        await new Promise((resolve,reject) => {
            let chunks = Buffer.alloc(0), settled = false;
            const timer = setTimeout(() => finish(Error('R4_LAUNCH_HANDOFF_ACK_TIMEOUT')), 10000);
            const finish = error => {
                if (settled) return;
                settled = true;
                clearTimeout(timer);
                ack.off('data', onData);
                ack.off('end', onEnd);
                if (error) reject(error); else resolve();
            };
            const onData = bytes => {
                if (!Buffer.isBuffer(bytes) || chunks.length + bytes.length > bounded) {
                    finish(Error('R4_LAUNCH_HANDOFF_ACK_BOUND'));
                    return;
                }
                chunks = Buffer.concat([chunks, bytes]);
            };
            const onEnd = () => {
                try {
                    const text = chunks.toString('latin1');
                    need(text.endsWith('\n') && text.indexOf('\n') === text.length - 1, 'ACK_FRAME');
                    const result = JSON.parse(text);
                    need(Object.keys(result).sort().join(',') === 'jobSha256,jobValidated,operation,reservation,status' &&
                         result.jobSha256 === jobSha256 &&
                         result.jobValidated === true &&
                         result.status === 'LAUNCH_CUSTODY_ACCEPTED' && result.reservation === ready.reservation &&
                         result.operation === operation && child.stdio[4] === pipe && child.stdio[5] === ack &&
                         child.exitCode === null && guard.exitCode === null &&
                         child.signalCode === null && guard.signalCode === null, 'ACK_SCOPE');
                    finish();
                } catch (error) { finish(error); }
            };
            ack.on('data', onData);
            ack.once('end', onEnd);
            ack.once('error', finish);
            pipe.once('error', finish);
            pipe.end(frame);
        });
    } catch (error) {
        if (!pipe.writableEnded) {
            pipe.once('error', () => {});
            pipe.end();
        }
        throw error;
    }
}

module.exports={checkPin,deliver};
