'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');
const vm = require('node:vm');
const reference = path.resolve(__dirname, '../BKL046-MARS-DECam-Sessione-V4-Integrata-20261210/collauda.cjs');
const launcher = path.join(__dirname, 'launcher.cjs');
for (const [file, pin] of [
    [reference, '4dbeeddf13ba1fce12b42e6007fc30ac7d7bfbe34a9287c3ed437eba247519f5'],
    [launcher, 'f0b37e054e7e5503ac41dc1fd2edd19411cc8631f2e4b21dd069ca151f9b7fef'],
]) {
    assert.equal(createHash('sha256').update(fs.readFileSync(file)).digest('hex'), pin);
}
const { runBoundWithAccess } = require(launcher);
let source = fs.readFileSync(reference, 'utf8').replace(/\r\n/g, '\n');

function replace(old, updated) {
    assert.equal(source.split(old).length, 2, 'Pinned launcher fixture changed');
    source = source.replace(old, updated);
}

replace('    const startOriginal=loadAdapter(inspectInstalled(python),(file,parameters,options)=>{',
    '    let accessProof;\n    const spawnGuardian=(file,parameters,options)=>{');
replace('        return child;\n    });\n    const deadline', '        return child;\n    };\n    const deadline');
replace('            runOperator:opts=>runBound({...opts,startOriginal}),', `            runOperator:opts=>runBoundWithAccess({
                ...opts,
                attachBound(child,collected,claim,proof){
                    assert.equal(proof.caller.pid,process.pid);
                    assert.equal(proof.originalParent.pid,child.pid);
                    assert.equal(proof.guardian.pid,collected.guardian_pid);
                    assert.equal(proof.accessMask,0x101000);
                    accessProof=proof;
                    return opts.attachBound(child,collected,claim);
                }
            },spawnGuardian),`);
replace('        return {mode,signCount,challengeCount,exitObserved,releaseCalls,released,releaseAfterParentExit:released,...result};',
    '        assert(accessProof);\n' +
    '        return {mode,signCount,challengeCount,exitObserved,releaseCalls,released,releaseAfterParentExit:released,' +
    'callerGuardianAndParentGrantsVerified:true,...result};');
replace('        console.log(JSON.stringify({cases,installedFd3AdapterWrapper:true,actualDpapiCurrentUser:true,',
    '        console.log(JSON.stringify({cases,scopedProcessAclGrant:true,installedFd3AdapterWrapper:true,actualDpapiCurrentUser:true,');
const run = vm.runInThisContext('(function(require,__dirname,runBoundWithAccess){' + source + '\n})',
    { filename: reference });
run(createRequire(reference), path.dirname(reference), runBoundWithAccess);
