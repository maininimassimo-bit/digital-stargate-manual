'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const crypto=require('node:crypto');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'testimone-terminale.js'),'utf8').replace(/^#engine v8\r?\n/,'');
const operation='BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001';
const marker='DSG_BKL046_PJSR_TERMINAL_V2 '+operation+' '+crypto.randomUUID()+' '+'e'.repeat(32)+' '+'b'.repeat(32)+' '+'a'.repeat(64)+' OPEN_IMAGES=0';
const endpoint='\\\\.\\pipe\\BKL046-MARS-PIPE-'+'d'.repeat(32);

function fixture(windows,{failedWrite=false}={}) {
    const events=[];
    let i=0;
    class File {
        openForReadWrite(got){assert.equal(got,endpoint);events.push('open');}
        write(frame){assert.equal(frame,'test frame');events.push('write');if(failedWrite)throw Error('fixture write failed');}
        flush(){events.push('pipe flush');}
        close(){events.push('pipe close');}
    }
    const sandbox={File,ByteArray:{stringToUTF8:text=>text},ImageWindow:{get windows(){return windows[i++];}},
        msleep:n=>{assert.equal(n,1500);events.push('transport hold');},
        console:{writeln:line=>{assert.equal(line,marker);events.push('marker');},flush:()=>events.push('console flush')}};
    return {events,run:()=>vm.runInNewContext(source+'\n;dsgPjsrWitness('+[endpoint,'test frame',marker].map(JSON.stringify).join(',')+');',sandbox)};
}
const good=fixture([[],[]]);
good.run();
assert.deepEqual(good.events,['open','write','pipe flush','transport hold','pipe close','marker','console flush']);
for(const [windows,error,opened] of [
    [[['open']],'PJSR_WITNESS_IMAGES_BEFORE',false],
    [[[],['open']],'PJSR_WITNESS_IMAGES_AFTER',true],
    [[null],'PJSR_WITNESS_WINDOWS_UNKNOWN',false]
]){
    const f=fixture(windows);
    assert.throws(f.run,new RegExp(error));
    assert.equal(f.events.includes('open'),opened);
    assert(!f.events.includes('marker'));
}
const damaged=fixture([[],[]],{failedWrite:true});
assert.throws(damaged.run,/fixture write failed/);
assert(damaged.events.includes('pipe close')&&!damaged.events.includes('marker'));
const row={schema:'BKL046_MARS_PJSR_TERMINAL_SCRIPT_FIXTURE_V1',engine:'Node with PJSR API doubles',
   markerOnlyAfterClosedPipeAndSecondZeroImageCheck:true,existingAndNewImageRejected:true,
   missingWindowInventoryRejected:true,writeFailureDoesNotEmitMarker:true,pixInsightStarted:false};
fs.writeFileSync(process.argv[2],JSON.stringify(row,null,2)+'\n',{flag:'wx',flush:true});
