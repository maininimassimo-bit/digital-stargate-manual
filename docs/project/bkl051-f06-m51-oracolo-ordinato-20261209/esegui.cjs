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

const width=2752,height=2160;

function frame(ref){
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
    return Buffer.from(raw.subarray(header.attachmentOffset));
}

function evaluate(left,right,regions){
    const a=new Float64Array(width*height),b=new Float64Array(a.length);
    const difference=Buffer.alloc(a.length*4);
    for(let i=0;i<a.length;i++){
        const x=left.readUInt16LE(i*2),y=right.readUInt16LE(i*2);
        a[i]=x/65535;
        b[i]=y/65535;
        difference.writeInt32LE(x-y,i*4);
    }
    return {statistics:calculate(a,b,width,height,regions,()=>{}),
        orderedSha256:{left:sha(left),right:sha(right),leftMinusRight:sha(difference)}};
}

function swapRowsInsideRegion(source,region){
    const result=Buffer.from(source);
    const first=2*(region.y*width+region.x), second=first+2*width, count=2*region.width;
    source.copy(result,first,second,second+count);
    source.copy(result,second,first,first+count);
    assert(!result.equals(source),'Control permutation did not change pixels');
    return result;
}

const observations=[];
for(const pair of reference.pairs){
    const [left,right]=pair.inputRefs.map(frame);
    const regions=pair.regions.slice(1).map(row=>row.region);
    const topLeft=regions.find(region=>region.regionRef==='GRID-0-0');
    assert.deepEqual(topLeft,{height:256,regionRef:'GRID-0-0',width:256,x:0,y:0});
    const nominal=evaluate(left,right,regions);
    const permuted=evaluate(swapRowsInsideRegion(left,topLeft),swapRowsInsideRegion(right,topLeft),regions);
    assert.equal(nominal.statistics.regions.length,10);
    observations.push({pairRef:pair.pairRef,nominal,permuted});
}
console.log(JSON.stringify({observations,encoding:'row-major UInt16LE and signed difference Int32LE',
    nativeEntryInvoked:false,pixInsightStarted:false,admissionRequested:false}));
