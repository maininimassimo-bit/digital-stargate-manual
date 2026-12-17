'use strict';

const crypto = require('node:crypto');
const fs = require('node:fs');
const vm = require('node:vm');

let wall = 1000000, effects = 0, owner = 0, opened = 0, closed = 0;
class MockFile {
    static exists(name) { return fs.existsSync(name); }
    openForReading(name) {
        this.bytes = fs.readFileSync(name);
        opened += 1;
    }
    get size() { return this.bytes.length; }
    read(type, count) {
        if (type !== 15) throw Error('MOCK_BYTEARRAY_TYPE');
        return this.bytes.subarray(0, count);
    }
    close() {
        closed += 1;
        if (process.argv[3] === 'close-failure') throw Error('FIXTURE_FILE_CLOSE');
    }
}
const context = {
    Date: {now: () => wall},
    ElapsedTime: class {
        constructor() { this.start = wall; }
        get value() { return (wall - this.start) / 1000; }
    },
    System: {msleep: duration => { wall += duration; }},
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
    vm.runInNewContext(fs.readFileSync(process.argv[2], 'utf8'), context, {timeout: 2000});
} catch (exc) {
    error = exc.message;
}
process.stdout.write(JSON.stringify({effects, owner, opened, closed, error}));
