'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const vm = require('node:vm');

const sleeper = new Int32Array(new SharedArrayBuffer(4));
const ready = process.argv[3];
const fault = process.argv[4] === 'close-failure';
let effects = 0, owner = 0, abandoned = 0, read = 0, closed = 0;
class MockFile {
    static exists(name) { return fs.existsSync(name); }
    openForReading(name) {
        try {
            this.bytes = fs.readFileSync(name);
        } catch (error) {
            if (++abandoned === 1) fs.writeFileSync(ready, 'FIRST_DENIAL', {flag:'wx'});
            throw error;
        }
    }
    get size() { return this.bytes.length; }
    read(type, count) {
        if (type !== 15) throw Error('MOCK_BYTEARRAY_TYPE');
        read += 1;
        return this.bytes.subarray(0, count);
    }
    close() {
        closed += 1;
        if (fault) throw Error('FIXTURE_FILE_CLOSE');
    }
}
const context = {
    Date,
    ElapsedTime: class {
        constructor() { this.start = process.hrtime.bigint(); }
        get value() { return Number(process.hrtime.bigint()-this.start)/1e9; }
    },
    System: {msleep: delay => Atomics.wait(sleeper, 0, 0, delay)},
    File: MockFile,
    CryptographicHash: class {
        hash(bytes) {
            return {toHex: () => crypto.createHash('sha256').update(bytes).digest('hex')};
        }
    },
    ByteArray: {stringToUTF8: text => Buffer.from(text)},
    CoreApplication: {versionMajor: 1, versionMinor: 9, versionRelease: 6, versionBuild: 1719},
    console: {writeln: () => {}},
    sentinel: () => { effects += 1; },
    DSGCalibrationApiProbeOwner: () => { owner += 1; return {state: 'FIXTURE'}; },
};
let error = null;
try {
    vm.runInNewContext(fs.readFileSync(process.argv[2], 'utf8'), context, {timeout: 5000});
} catch (exc) {
    error = exc.message;
}
process.stdout.write(JSON.stringify({effects, owner, abandoned, read, closed, error}));
