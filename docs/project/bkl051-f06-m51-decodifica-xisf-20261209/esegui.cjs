'use strict';

const assert=require('node:assert/strict'), crypto=require('node:crypto'),fs=require('node:fs');
const path=require('node:path'),vm=require('node:vm');
const [material,referenceFile]=process.argv.slice(2);
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
function exact(file,expected,size){
    const raw=fs.readFileSync(file);
    assert.equal(sha(raw),expected,file);
    if(size!==undefined)assert.equal(raw.length,size,file);
    return raw;
}
const reference=JSON.parse(exact(referenceFile,'bb0cdf2155e0965fa83c8fe8c36f7fda0c2fbe487d2b24a13a956cf8137d650d'));
const facts=name=>JSON.parse(exact(path.join(material,'material',name),reference.sourcePins[name]));
const custody=new Map(facts('custody.json').copies.map(row=>[row.inputRef,row]));
const envelope=new Map(facts('calibration-envelope.json').rows.map(row=>[row.inputRef,row.envelope]));
const core=exact(path.join(material,'native','native_dark_statistics.js'),'0603e624bac28deb5b597bda01ebb5d37d2ccb001d575dc4dec4dfc62a433357');
const pairModule=exact(path.join(material,'native','native_calibration_pair_statistics.jsh'),'137b63c99242010e7f4eb02d64e94a111484f1f3fdd48396d18a9f67ec628bf2');
const calculate=vm.compileFunction(core.toString('utf8')+'\n'+pairModule.toString('utf8')+'\nreturn DSGCalibrationPairStatistics;',[])();

function payload(ref){
    const row=custody.get(ref), header=envelope.get(ref), file=row.path;
    assert.equal(path.normalize(path.dirname(file)).toLowerCase(),path.normalize(path.join(material,'inputs')).toLowerCase());
    const raw=exact(file,row.sha256,row.byteLength);
    assert.equal(raw.subarray(0,8).toString('ascii'),'XISF0100');
    assert.equal(raw.readUInt32LE(12),0);
    assert.equal(16+raw.readUInt32LE(8),header.headerByteLength);
    assert.equal(sha(raw.subarray(0,header.headerByteLength)),header.headerSha256);
    assert.deepEqual(header.geometry,[2752,2160,1]);
    assert.equal(header.byteOrder,'little');
    assert.equal(header.sampleFormat,'UInt16');
    assert.equal(header.attachmentOffset+header.attachmentByteLength,raw.length);
    assert.equal(header.attachmentByteLength,2*2752*2160);
    return raw.subarray(header.attachmentOffset);
}

const width = 2752;
const height = 2160;
const nsamples = width * height;

function decode(bytes, mode) {
    const pixels = new Float64Array(nsamples);
    for (let i = 0; i < nsamples; i++) {
        const sample = mode === 'one-sample-offset' ? (i + 1) % nsamples : i;
        const adu = mode === 'big-endian' ? bytes.readUInt16BE(2 * sample) : bytes.readUInt16LE(2 * sample);
        pixels[i] = adu / (mode === 'divisor-65536' ? 65536 : 65535);
    }
    return pixels;
}

const observations = [];
for (const pair of reference.pairs) {
    const raw = pair.inputRefs.map(payload);
    const regions = pair.regions.slice(1).map(row => row.region);
    const measure = mode => calculate(...raw.map(bytes => decode(bytes, mode)), width, height, regions, () => {});
    const scenarios = {};
    for (const mode of ['big-endian','divisor-65536','one-sample-offset']){
        try {
            scenarios[mode] = {statistics: measure(mode)};
        } catch (error) {
            assert.equal(mode, 'divisor-65536');
            assert.equal(error.message, 'CAL_PAIR_NATIVE_SAMPLE_MAPPING');
            scenarios[mode] = {rejectedByJs: error.message};
        }
    }
    observations.push({pairRef: pair.pairRef, statistics: measure('nominal'), scenarios});
}
console.log(JSON.stringify({observations}));

