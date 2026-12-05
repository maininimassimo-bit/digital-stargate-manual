'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {verifyHandoff}=require('./postexit_handoff.cjs');
const [base,python,post,compare,deps,kit]=process.argv.slice(2);
const file=n=>fs.readFileSync(path.join(base,n));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const contextBytes=Buffer.from(JSON.stringify(JSON.parse(file('context.json'))));
const report=JSON.parse(file('proof.json'));
assert.equal(sha(contextBytes),report.contextSha256);
const entry=path.join(base,'postexit_cli.py');
const checked=verifyHandoff({
  runtime:{python,post,compare,deps,kit,entry,entrySha256:sha(fs.readFileSync(entry)),
           pythonSha256:sha(fs.readFileSync(python))},
  publicKey:file('peer-public.txt').toString('ascii'),
  contextBytes,signedExit:JSON.parse(file('envelope.json')),
  archivePath:path.join(base,'archivio-fixture','numerical.zip'),failurePresent:false
});
assert.deepEqual(checked.numeric,report);
fs.writeFileSync(path.join(base,'context-exact.json'),contextBytes,{flag:'wx'});
const result={signedContextPinVerified:true,computedReportIdentical:true,usedRecoveredExactBytes:true};
fs.writeFileSync(path.join(base,'riscontro-replica.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
