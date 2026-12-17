'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const [base,o,h,verified]=process.argv.slice(2);
const {createPublisher}=require(path.join(base,'publish_archive.cjs'));
const roots=[{role:'K_HOSTED_VM',path:o,resolved:fs.realpathSync.native(o)},
             {role:'H_PHYSICAL',path:h,resolved:fs.realpathSync.native(h)}];
const numeric=JSON.parse(fs.readFileSync(verified)).valid;
const {requestId,reservation}=numeric;
const result=createPublisher(roots)({
  ticket:{requestId,reservation,ticketSha256:'a'.repeat(64)},
  grant:{requestId,reservation},
  terminal:{requestId,reservation,numeric,archivePath:path.join(base,'postexit-input.zip')}
});
assert(result.readbackVerified&&result.copiesVerified===2&&result.releaseAuthorized===false);
assert.equal(result.archiveSha256,numeric.archiveSha256);
fs.writeFileSync(path.join(base,'riscontro-postexit-v2.json'),JSON.stringify({
  ...result,postExitProofFromPriorComparator:true,requestAndNativeExitSimulated:true
},null,2)+'\n',{flag:'wx'});