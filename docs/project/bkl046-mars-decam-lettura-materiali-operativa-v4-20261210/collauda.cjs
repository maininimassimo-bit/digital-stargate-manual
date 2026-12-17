'use strict';

const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { createRequire } = require('node:module');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const fixture = path.resolve(__dirname, '../BKL046-MARS-DECam-Sessione-V4-Integrata-20261210/collauda.cjs');
const material = path.join(__dirname, 'materiale-operativo.cjs');
for (const [file, digest] of [
    [fixture, '4dbeeddf13ba1fce12b42e6007fc30ac7d7bfbe34a9287c3ed437eba247519f5'],
    [material, 'c3db153b64c467c68b6c9c9276e52f533e9a57a697a9bce8b30ff2b4304431cf'],
]) {
    assert.equal(createHash('sha256').update(fs.readFileSync(file)).digest('hex'), digest);
}
const { bindPreparedStart } = require(material);
let source = fs.readFileSync(fixture, 'utf8').replace(/\r\n/g, '\n');

function replace(from, to) {
    assert.equal(source.split(from).length, 2, 'Pinned fixture interface differs');
    source = source.replace(from, to);
}

replace('                let previous;\n                return makeReviewedIssuer', `                let previous, observedStart;
                function readPreparedStart(){
                    if(!observedStart){
                        const material = { chain:f.inputs, trustRoot:workspace, workRoot:windowRoot(), scope, readLease };
                        const badTime=bindPreparedStart({...material,readLease:()=>{
                            const live=readLease();
                            return {...live,originalParentFiletime:(BigInt(live.originalParentFiletime)+1n).toString()};
                        }});
                        assert.throws(badTime,/DECAM_START_MATERIAL_PARENT_TIME/);
                        assert.throws(badTime,/DECAM_START_MATERIAL_FENCED/);
                        const badRequest=bindPreparedStart({...material,scope:{...scope,request:scope.request+'-different'}});
                        assert.throws(badRequest,/DECAM_PREPARED_BOUND_ENTRY/);
                        observedStart=bindPreparedStart(material);
                    }
                    return observedStart();
                }
                return makeReviewedIssuer`);
replace('                    readPreparedStart:()=>observePreparedStart({root:windowRoot(),scope:{...scope,...readLease()},\n' +
    '                        program,leaseLive:live}),', '                    readPreparedStart,');
replace('        console.log(JSON.stringify({cases,installedFd3AdapterWrapper:true,actualDpapiCurrentUser:true,',
    '        console.log(JSON.stringify({cases,actualStartMaterialReader:true,wrongParentFiletimeRefused:true,' +
    'foreignRequestRefused:true,installedFd3AdapterWrapper:true,actualDpapiCurrentUser:true,');

const run = vm.runInThisContext('(function(require,__dirname,bindPreparedStart){' + source + '\n})',
    { filename: fixture });
run(createRequire(fixture), path.dirname(fixture), bindPreparedStart);
