'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const entryPath = process.argv[2], fixture = process.argv[3];
const marker = '(function(){try {\r\n';
const source = fs.readFileSync(entryPath, 'utf8');
const offset = source.indexOf(marker) + marker.length;
const end = source.indexOf('\r\n})();', offset) + '\r\n})();'.length;
const guard = source.slice(offset, end);
if (!guard.includes('CAL_API_EFFECTS_PERMIT_PIN') || end <= offset) throw Error('FIXTURE_GUARD_SPAN');

const sleeper = new Int32Array(new SharedArrayBuffer(4));
const sleep = n => Atomics.wait(sleeper, 0, 0, n);
const deadline = Date.now()+60000;
let observed = 0;
class File {
    static exists(name) { return fs.existsSync(name); }
    openForReading(name) { this.raw = fs.readFileSync(name); }
    get size() { return this.raw.length; }
    read(type, count) {
        if (type !== 15) throw Error('FIXTURE_BYTE_ARRAY');
        return this.raw.subarray(0, count);
    }
    close() {}
}
const context = {
    Date, File,
    ElapsedTime: class {
        constructor() { this.start = process.hrtime.bigint(); }
        get value() { return Number(process.hrtime.bigint()-this.start)/1e9; }
    },
    System: {msleep:sleep},
    CryptographicHash: class {
        hash(raw) { return {toHex:()=>crypto.createHash('sha256').update(raw).digest('hex')}; }
    },
    witness: () => { observed += 1; },
};
let failure = null;
try {
    vm.runInNewContext(guard+'\nwitness();',context,{timeout:35000});
} catch(error) {
    failure = error.message;
}
const staged=path.join(fixture,'witness-proof.tmp');
fs.writeFileSync(staged,JSON.stringify({pid:process.pid, observed, failure}),{flag:'wx'});
fs.renameSync(staged,path.join(fixture,'witness-proof.json'));
while (!fs.existsSync(path.join(fixture,'witness-stop'))) {
    if (Date.now() >= deadline) throw Error('FIXTURE_SAFETY_TIMEOUT');
    sleep(10);
}
fs.writeFileSync(path.join(fixture,'witness-done'),'DONE',{flag:'wx'});
