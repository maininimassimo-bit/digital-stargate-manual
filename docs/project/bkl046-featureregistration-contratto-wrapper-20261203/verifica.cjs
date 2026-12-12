'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');

const [installed, graph] = process.argv.slice(2);
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const sourceLeaf = 'src/scripts/FeatureRegistration/FeatureRegistrationEngine.js';
const graphBytes = fs.readFileSync(graph);
const graphPin = '1a4c193dd557cf7052d3a8fcf79df8c3ffc3801bd0328dbef85e987ea91eefc7';
assert.equal(digest(graphBytes),graphPin);
const source = fs.readFileSync(path.join(installed,sourceLeaf));
assert.equal(digest(source),'064b7edfdac9bd6b19656da4371a720f4dcfb35a814efa36ab0be7f82ffe8f75');
assert.equal(digest(source),JSON.parse(graphBytes).nodes[sourceLeaf].sha256);

const model = Object.freeze({Similarity:1,Affine:2,Projective:3});
const nativeDefaults = Object.freeze({
    detector:4,model:model.Projective,binning:2,maxFeatures:900,ratioTest:0.76,
    tolerance:1.75,defectClipping:true,allowReflection:false,refinement:true,
    patchSize:64,distortionModel:true,distortionSmoothness:0.12345678,layerDetection:false,
});
const calls = [];
let response;
class NativeRegistration {
    constructor() { Object.assign(this,nativeDefaults); }
    setReference(image) { calls.push(['setReference',image]); }
    register(image) { calls.push(['register',image]); return response; }
}
class Vector {
    constructor(size) { this.values = Array(size); }
    at(index,value) { this.values[index] = value; }
}
class Spline {
    initialize(reference,target,smoothness,weights,...flags) {
        this.args = {reference,target,smoothness,weights:weights.values,flags};
    }
}
const format = (template,...args) => {
    let i=0;
    const rendered = template.replace(/%d|%\.3f/g, token => {
        const value = args[i++];
        return token === '%d' ? String(value) : Number(value).toFixed(3);
    });
    assert.equal(i,args.length);
    return rendered;
};
const ctx = vm.createContext({
    FeatureRegistration:NativeRegistration, FeatureRegistrationModel:model,
    FRMatrix:{fromMatrix:m => m.flat()}, RecursivePointSurfaceSpline:Spline, Vector, format,
}, {codeGeneration:{strings:false,wasm:false}});
new vm.Script(source.toString('utf8'),{filename:sourceLeaf}).runInContext(ctx,{timeout:1000});
const Wrapper = ctx.FeatureRegistrationEngine;

function raw(changes={}) {
    const n = changes.controlPointsUsed ?? 16;
    return Object.assign({
        valid:true,message:'',H:[[1,0,2],[0,1,-1],[0,0,1]],inliers:8,mirrored:false,
        hasDistortion:true,controlPointsUsed:n,controlPointsMeasured:n,
        referencePoints:Array(n*2).fill(1),targetPoints:Array(n*2).fill(2),pointQuality:Array(n).fill(20),
        referenceFeatures:21,targetFeatures:20,consistentMatches:10,
        growthPairs:0,iterations:1,distortionRMSError:0.31,rmsError:0.27,model:model.Projective
    },changes);
}
const cases=[];
function passed(test, assertions) {
    assertions();
    cases.push({test,passed:true});
}

const engine = new Wrapper({binning:3,allowReflection:true,refine:false,distortion:false});
passed('parametersForwarded',() => {
    assert.equal(engine.registration.binning,3);
    assert.equal(engine.registration.allowReflection,true);
    assert.equal(engine.registration.refinement,false);
    assert.equal(engine.registration.distortionModel,false);
    assert.equal(engine.registration.detector,nativeDefaults.detector);
    assert.equal(engine.registration.distortionSmoothness,0.123457);
});
passed('referenceAndTargetHandedOffSeparately',() => {
    response=raw({hasDistortion:false});
    engine.SetReference('reference');
    const result=engine.Register('target');
    assert.deepEqual(calls,[['setReference','reference'],['register','target']]);
    assert.deepEqual(result.H,[1,0,2,0,1,-1,0,0,1]);
    assert.equal(result.quality,8);
});
passed('invalidResultDoesNotConstructSpline',() => {
    const result=engine.Result(raw({valid:false, message:'fixture failed'}));
    assert.equal(result.success,false);
    assert.equal(result.message,'fixture failed');
    assert.equal(result.spline,null);
    assert.equal(result.controlPoints,null);
});
passed('splineGate15And16',() => {
    const below=engine.Result(raw({controlPointsUsed:15}));
    const at=engine.Result(raw({controlPointsUsed:16,pointQuality:[1,...Array(15).fill(20)]}));
    assert.equal(below.spline,null);
    assert.ok(at.spline instanceof Spline);
    assert.equal(at.spline.args.reference.length,32);
    assert.equal(at.spline.args.weights[0],0.1);
    assert.equal(at.spline.args.weights[1],0.4);
});
passed('splineDisabledOrMissingDistortion',() => {
    assert.equal(engine.Result(raw(),{spline:false}).spline,null);
    assert.equal(engine.Result(raw({hasDistortion:false})).spline,null);
});
passed('effectiveModelReported',() => {
    const result=engine.Result(raw({model:model.Affine}));
    assert.equal(result.modelNote,'affine model');
    assert.ok(result.description.includes('affine model'));
});
passed('layerSmoothnessAndReportedOverride',() => {
    const layers=new Wrapper({layerDetection:true,distortionSmoothness:0.6});
    assert.equal(layers.distortionSmoothness,0);
    assert.equal(layers.Result(raw()).spline.args.smoothness,0);
    assert.equal(layers.Result(raw({distortionSmoothness:0.2})).spline.args.smoothness,0.2);
});
console.log(JSON.stringify({
    schema:'BKL046_FEATURE_REGISTRATION_WRAPPER_CONTRACT_V1', graphSha256:graphPin,
    sourceSha256:digest(source), cases, runtime:'Node fixture',
    nativeDetectorExecuted:false, nativeSplineExecuted:false, astronomicalImagesRead:false,
    pixInsightStarted:false, scientificClosures:0,
},null,2));