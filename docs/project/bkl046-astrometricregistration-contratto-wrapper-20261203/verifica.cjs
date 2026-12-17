'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');

const [installed, graph] = process.argv.slice(2);
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const sourceLeaf = 'src/scripts/AstrometricRegistration/AstrometricRegistrationEngine.js';
const graphBytes = fs.readFileSync(graph);
const graphPin = '1a4c193dd557cf7052d3a8fcf79df8c3ffc3801bd0328dbef85e987ea91eefc7';
assert.equal(digest(graphBytes),graphPin);
const source = fs.readFileSync(path.join(installed,sourceLeaf));
assert.equal(digest(source),'be6aef58f85ce86cd174bf6354529fc43a63acb598aae543f5cff7541284182a');
assert.equal(digest(source),JSON.parse(graphBytes).nodes[sourceLeaf].sha256);

const lines = source.toString('utf8').split(/\r?\n/);
function method(signature) {
    const matches=lines.flatMap((line,i) => line === signature ? [i] : []);
    assert.equal(matches.length,1,signature);
    const start=matches[0];
    assert.equal(lines[start+1],'   {');
    const end=lines.indexOf('   }',start+2);
    assert.ok(end>start,signature);
    return lines.slice(start,end+1).join('\n');
}
const matching=method('   RunMatching( callback )');
const metadata=method('   static MetadataOf( source, index, noDistortion )');
const decorate=method('   static Decorate( window, metadata )');
class RefSpline {}
class Abort extends Error {}
let events=[];
const image = (id, w, h, solution) => ({id, valid:true, image:{width:w,height:h}, solution});
const imageSources={
    isValid:item => item?.valid===true,
    text:item => item.id,
    number:(_,n) => n,
    listLength:n => n,
    same:(a,b) => a.id===b.id,
    read:(item,options) => {
        assert.equal(options.metadata,true);
        events.push(['read',item.id]);
        return {item,image:item.image,metadata:item.solution,Close:()=>events.push(['close',item.id])};
    },
};
const ctx=vm.createContext({
    ImageSources:imageSources, ReferSpline:RefSpline, ImageRegistrationAborted:Abort,
    ElapsedTime:class {}, FRMatrix:{identity:()=>'identity', describe:()=>''},
    ImageRegistrationProcess:{PreservingObservation:(window,fn) => {
        events.push(['preserveObservation',window.id]);
        fn();
    }},
    TITLE:'AstrometricRegistration',VERSION:'1.1.0',
    console:{writeln(){},flush(){}},format:()=>'',IR_error:msg=>events.push(['error',msg]),
},{codeGeneration:{strings:false,wasm:false}});

const astrometric = new vm.Script(
    'class MetadataAdapter {\n'+metadata+'\n}\n'+
    'var AstrometricRegistrationProcess=class {\n'+decorate+'\n'+matching+'\n};\n'+
    '({MetadataAdapter,AstrometricRegistrationProcess})',{filename:sourceLeaf}
).runInContext(ctx,{timeout:1000});
const Process=astrometric.AstrometricRegistrationProcess;

function solution(id, distort=false) {
    return {id, projection:true,ref_I_G_linear:true,ref_I_G:distort?new RefSpline():{},
        SaveKeywords:(win,begins)=>events.push(['WCSKeywords',id,win.id,begins]),
        SaveProperties:(win,tag)=>events.push(['WCSProperties',id,win.id,tag])};
}
function fixture(reference,targets,abortId=null) {
    const runner = new Process();
    return Object.assign(runner,{
        config:{referenceItem:reference,EnabledTargets:()=>targets}, results:[],
        engine:{Metadata:arr=>arr.map(x=>astrometric.MetadataAdapter.MetadataOf(x,0,[]))},
        CheckProject:()=>events.push(['checkProject']),
        CheckAbort:()=>{},IntegrationBegin:()=>events.push(['integrationBegin']),
        CachedMapping:(item,_,from,to,w,h,region)=>{
            events.push(['mapping',item.id,from.id,to.id,w,h,region.x1,region.y1]);
            if(item.id===abortId) throw new Abort('fixture abort');
            return {H:'reference-to-target',distortion:'fixture-distortion'};
        },
        IntegrationMeasure:()=>null,
        GenerateOutput:(source,w,h,H,distortion,region)=>{
            events.push(['generate',source.item.id,w,h,H,distortion,region.x1,region.y1]);
            return {};
        },
        FinishOutput:(output,source,H,options)=>{
            const id=source.item.id;
            options.decorate({id,regenerateAstrometricSolution:()=>events.push(['regenerate',id])});
            return {H,outputPath:'',outputViewId:id};
        },
        IntegrationAddFrame:item=>events.push(['integrationAdd',item.id]),
        IntegrationEnd:()=>events.push(['integrationEnd']),Summary:()=>events.push(['summary']),
    });
}

const reference=image('ref',128,80,solution('reference-WCS'));
const target=image('target',216,96,solution('target-WCS',true));
const invalid=image('invalid',216,96,null);
const cases=[];
function check(name, run) {
    events=[];
    run();
    cases.push({test:name,passed:true});
}

check('missingReferenceStopsBeforeRead',()=>{
    assert.throws(()=>fixture(null,[target]).RunMatching(null),/No reference image/);
    assert.deepEqual(events,[]);
});
check('missingTargetsStopsBeforeRead',()=>{
    assert.throws(()=>fixture(reference,[]).RunMatching(null),/No target images/);
    assert.deepEqual(events,[]);
});
check('invalidReferenceClosesSourceAndStopsRun',()=>{
    const runner=fixture(invalid,[target]);
    assert.throws(()=>runner.RunMatching(null),/no astrometric solution/);
    assert.deepEqual(events,[['checkProject'],['read','invalid'],['close','invalid']]);
    assert.equal(runner.integration,null);
});
check('referenceAmongTargetsUsesIdentity',()=>{
    const runner=fixture(reference,[reference]);
    runner.RunMatching(null);
    const gen=events.find(v=>v[0]==='generate');
    assert.deepEqual(gen,['generate','ref',128,80,'identity',null,128,80]);
    assert.ok(!events.some(v=>v[0]==='mapping'));
    assert.equal(runner.results[0].success,true);
});
check('nonIdentityUsesBothWcsOnReferenceGeometry',()=>{
    const runner=fixture(reference,[target]);
    runner.RunMatching(null);
    assert.deepEqual(events.find(v=>v[0]==='mapping'),
                     ['mapping','target','reference-WCS','target-WCS',128,80,128,80]);
    assert.deepEqual(events.find(v=>v[0]==='generate'),
                     ['generate','target',128,80,'reference-to-target','fixture-distortion',128,80]);
    assert.deepEqual(events.filter(v=>['preserveObservation','WCSKeywords','WCSProperties','regenerate']
                     .includes(v[0])),[['preserveObservation','target'],
                     ['WCSKeywords','reference-WCS','target',false],
                     ['WCSProperties','reference-WCS','target','AstrometricRegistration 1.1.0'],
                     ['regenerate','target']]);
});
check('missingTargetWcsRecordedAndLaterTargetRuns',()=>{
    const runner=fixture(reference,[invalid,target]);
    runner.RunMatching(null);
    assert.equal(runner.results[0].success,false);
    assert.match(runner.results[0].message,/no astrometric solution/);
    assert.equal(runner.results[1].success,true);
    assert.ok(events.some(v=>v[0]==='close' && v[1]==='invalid'));
    assert.ok(events.some(v=>v[0]==='generate' && v[1]==='target'));
});
check('abortPropagatesAndClosesBothImages',()=>{
    const runner=fixture(reference,[target],'target');
    assert.throws(()=>runner.RunMatching(null),/fixture abort/);
    assert.deepEqual(events.filter(v=>v[0]==='close'),[['close','target'],['close','ref']]);
    assert.ok(!events.some(v=>v[0]==='integrationEnd'));
    assert.equal(runner.integration,null);
});
check('missingLinearSolutionAndLinearOnlyWarningIndex',()=>{
    assert.throws(()=>astrometric.MetadataAdapter.MetadataOf(
        {item:target,metadata:{projection:true}},0,[]),/no valid astrometric solution/);
    const linear=[];
    astrometric.MetadataAdapter.MetadataOf({item:reference,metadata:reference.solution},0,linear);
    astrometric.MetadataAdapter.MetadataOf({item:target,metadata:target.solution},1,linear);
    assert.deepEqual(linear,[1]);
});

console.log(JSON.stringify({
    schema:'BKL046_ASTROMETRIC_REGISTRATION_WRAPPER_CONTRACT_V1', graphSha256:graphPin,
    sourceSha256:digest(source), cases, runtime:'Node fixture',
    genuineMethods:['RunMatching','MetadataOf','Decorate'],
    nativeWcsExecuted:false, resamplingExecuted:false, astronomicalImagesRead:false,
    pixInsightStarted:false, scientificClosures:0,
},null,2));