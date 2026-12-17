'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');

const [scratch,profileFile]=process.argv.slice(2);
const worker=path.join(scratch,'journal-worker.py');
const root=path.dirname(scratch);
assert(path.basename(scratch).startsWith('replica-') && path.dirname(profileFile)===scratch,
    'WORKER_TEST_ROOT');
const helper=path.join(root,'registro-emissione.cjs');
const source=fs.readFileSync(helper);
assert.equal(crypto.createHash('sha256').update(source).digest('hex'),'af11b4d140ed4376a71dd9c263e568e38878851641c2bfb07fe753e4c817b2e7');
const journal=require(helper);
const run=journal.captureWorker(worker);
fs.writeFileSync(worker,'raise RuntimeError("unverified replacement executed")\n');
const context=JSON.parse(fs.readFileSync(profileFile,'utf8'));
const reply=run(context.journal,'read','rqSid');
assert.equal(reply.volume,context.journal.workerIdentity.volume);
assert.equal(reply.inode,context.journal.workerIdentity.inode);
assert(Buffer.from(reply.bytes,'base64').length>0);
assert.throws(()=>journal.captureWorker(worker),/RQ_JOURNAL_WORKER_PIN/);
process.stdout.write(JSON.stringify({verifiedBytesExecuted:true,replacementRefusedOnFreshRead:true}));
