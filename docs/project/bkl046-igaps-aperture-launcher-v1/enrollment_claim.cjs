'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[0-9a-f]{12}$/;
const hex=/^[a-f0-9]{64}$/;

function claims(directory) {
  const identity=()=>{
    assert(path.isAbsolute(directory)&&fs.realpathSync.native(directory)===path.normalize(directory),
      'IGAPS_CLAIM_ROOT');
    const current=fs.lstatSync(directory,{bigint:true});
    assert(current.isDirectory()&&!current.isSymbolicLink(),'IGAPS_CLAIM_DIRECTORY');
    return [current.dev,current.ino];
  };
  const expected=identity();
  return function consume({requestId,subjectSha256,enrollmentSha256}) {
    assert(uuid.test(requestId)&&hex.test(subjectSha256)&&hex.test(enrollmentSha256),'IGAPS_CLAIM_BINDING');
    assert.deepEqual(identity(),expected,'IGAPS_CLAIM_ROOT_CHANGED');
    const target=path.join(directory,requestId+'.claim');
    const raw=Buffer.from(JSON.stringify({schema:'BKL046_IGAPS_ENROLLMENT_CONSUMED_V1',
      requestId,subjectSha256,enrollmentSha256}));
    let fd;
    try {
      fd=fs.openSync(target,'wx');
    } catch (error) {
      if (error.code==='EEXIST') return false;
      throw error;
    }
    try {
      fs.writeFileSync(fd,raw);
      fs.fsyncSync(fd);
    } finally {
      fs.closeSync(fd);
    }
    const stat=fs.lstatSync(target);
    assert.deepEqual(identity(),expected,'IGAPS_CLAIM_ROOT_CHANGED');
    assert(stat.isFile()&&!stat.isSymbolicLink()&&stat.nlink===1&&
      fs.readFileSync(target).equals(raw),'IGAPS_CLAIM_READBACK');
    return true;
  };
}
module.exports={claims};
