'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');

const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const WIDTH=2752, HEIGHT=2160, N=WIDTH*HEIGHT, SCALE=65535;
const PINS={
    '00-native_dark_statistics.js':'0603e624bac28deb5b597bda01ebb5d37d2ccb001d575dc4dec4dfc62a433357',
    '02-native_calibration_pair_statistics.jsh':'d621849911d073b2872d3e80a8f5febce2e916b9296a7f43350f769d7a89ee97'
};
const CASES={
    constantDifference:[ [1,1,0],[N/2-1,32769,32768],[N/2,65535,65534] ],
    oneAduAtEnd:[ [N-1,65534,65533],[1,65535,65533] ],
    oneAduAtStart:[ [1,65535,65533],[N-1,65534,65533] ],
    extremeSigned:[ [N/2,65535,0],[N/2,0,65535] ],
    extremeSignedReversed:[ [N/2,0,65535],[N/2,65535,0] ],
    rareFirstPedestal:[ [1,0,65535],[N/2-1,65535,0],[N/2,65534,0] ],
    rareLastPedestal:[ [N/2,65534,0],[N/2-1,65535,0],[1,0,65535] ],
    equalHighBoth:[ [N-1,65535,65535],[1,65534,65534] ]
};

function loadSources(directory) {
    const source=Object.entries(PINS).map(([name,pin])=>{
        const bytes=fs.readFileSync(path.join(directory,name));
        assert.equal(sha(bytes),pin);
        return bytes.toString('utf8');
    });
    const module={exports:{}};
    vm.compileFunction(source.join('\n')+'\nmodule.exports={compute:DSGCalibrationPairStatistics,Vector:Float64Array};',['module'])(module);
    return module.exports;
}

function segmentsFor(segments,first,end) {
    let pos=0;
    return segments.flatMap(([n,a,b])=>{
        const overlap=Math.min(end,pos+n)-Math.max(first,pos);
        pos+=n;
        return overlap>0 ? [[overlap,a,b]] : [];
    });
}

function expect(segments) {
    const keys=['LEFT','RIGHT','LEFT_MINUS_RIGHT'];
    const n=segments.reduce((total,row)=>total+row[0],0);
    return keys.map((axis,index)=>{
        const values=segments.map(([count,a,b])=>[BigInt(count),BigInt([a,b,a-b][index])]);
        const total=values.reduce((sum,[c,v])=>sum+c*v,0n);
        const squares=values.reduce((sum,[c,v])=>sum+c*v*v,0n);
        const variance=Number(BigInt(n)*squares-total*total)/Number(BigInt(n)*BigInt(n-1)*BigInt(SCALE)**2n);
        const mean=Number(total)/(n*SCALE);
        const tolerance=128*Number.EPSILON*Math.max(1/(SCALE*SCALE),Math.abs(variance));
        return {axis,mean,variance,tolerance,integerTotal:String(total),integerSquares:String(squares),
            min:Math.min(...values.map(([,v])=>Number(v)))/SCALE,
            max:Math.max(...values.map(([,v])=>Number(v)))/SCALE};
    });
}

function main(directory) {
    const {compute,Vector}=loadSources(directory);
    const left=new Vector(N),right=new Vector(N);
    const region={regionRef:'FINAL-ROW',x:0,y:HEIGHT-1,width:WIDTH,height:1};
    const results={};
    for (const [name,segments] of Object.entries(CASES)) {
        let start=0,monitors=0;
        for(const [length,a,b] of segments){
            left.fill(a/SCALE,start,start+length);
            right.fill(b/SCALE,start,start+length);
            start+=length;
        }
        assert.equal(start,N);
        const actual=compute(left,right,WIDTH,HEIGHT,[region],()=>{monitors++;});
        assert.equal(actual.scientificValidation,'NOT_VALIDATED');
        assert.equal(actual.fullPhysicalVariance,null);
        assert.equal(actual.significance,null);
        assert.ok(monitors>=Math.floor(N/4096));
        results[name]=actual.regions.map((row,j)=>{
            const expected=expect(j===0 ? segments : segmentsFor(segments,N-WIDTH,N));
            const variances=expected.map((value,i)=>{
                const error=Math.abs(row.sampleVariances[i]-value.variance);
                assert.equal(row.means[i],value.mean);
                assert.equal(row.minima[i],value.min);
                assert.equal(row.maxima[i],value.max);
                return {axis:value.axis,actualVariance:row.sampleVariances[i],
                    integerTotal:value.integerTotal,integerSquares:value.integerSquares,
                    errorOverBound:error/value.tolerance,withinBound:error<=value.tolerance};
            });
            return {region:row.regionRef,samples:row.samples,variances};
        });
    }
    const worst=Object.entries(results).flatMap(([caseName,rows])=>rows.flatMap(row=>
        row.variances.map(value=>({caseName,region:row.region,axis:value.axis,ratio:value.errorOverBound}))))
        .sort((a,b)=>b.ratio-a.ratio)[0];
    process.stdout.write(JSON.stringify({pins:PINS,actualRuntime:'Node with exact archived pure PJSR function',
        width:WIDTH,height:HEIGHT,results,worst,nativeExecutions:0,admissionRequested:false},null,2)+'\n');
}
main(process.argv[2]);
