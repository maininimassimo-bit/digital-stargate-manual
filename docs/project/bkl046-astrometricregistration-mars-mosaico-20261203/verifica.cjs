'use strict';

const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');
const util=require('node:util');

const [installed, graph] = process.argv.slice(2);
const digest = value => crypto.createHash('sha256').update(value).digest('hex');
const sourceLeaf='src/scripts/AstrometricRegistration/AstrometricRegistrationEngine.js';
const graphBytes=fs.readFileSync(graph);
const graphPin='1a4c193dd557cf7052d3a8fcf79df8c3ffc3801bd0328dbef85e987ea91eefc7';
assert.equal(digest(graphBytes),graphPin);
const source=fs.readFileSync(path.join(installed,sourceLeaf));
assert.equal(digest(source),'be6aef58f85ce86cd174bf6354529fc43a63acb598aae543f5cff7541284182a');
assert.equal(digest(source),JSON.parse(graphBytes).nodes[sourceLeaf].sha256);

const lines=source.toString('utf8').split(/\r?\n/);
function section(signature, closing) {
    const matches=lines.flatMap((line,index)=>line===signature?[index]:[]);
    assert.equal(matches.length,1,signature);
    const start=matches[0];
    const end=lines.indexOf(closing,start+2);
    assert.ok(end>start,signature);
    return lines.slice(start,end+1).join('\n');
}
const signatures=[
    '   static Spectra()','   static Channels( group )','   static CheckAvailability( reference = null )',
    '   static HasFluxCalibration( item )','   static VerifyReferences( item, channels, directory, allowMARSMosaics, reference = null )',
    '   static SetReference( M, reference )',
];
const preflight='         if ( stageGroups != null && config.mosaicGradientCorrection && gradientReference == null )';

const flag='PCL:SPFC:ScaleFactors';
let events, files, views, settings;
class SPFC {
    constructor() {
        this.defaultQECurveName='test-QE';
        this.spectra=[['test-R','R']];
        this.defaultRedFilterName='test-R';
        this.isValid=settings.spectraValid;
    }
    executeGlobal() {events.push(['SPFC',this.command]);return true;}
}
class MGC {
    constructor() {
        this.autoScaleFactors=true;
        this.inputFilePath='';
        this.allowMARSMosaics=false;
        this.edgeCorrection=false;
        this.isValid=true;
    }
    executeGlobal() {
        events.push(['MGC',this.command,this]);
        if (this.command==='set-default-database-files') {
            this.marsDatabaseFiles=settings.marsConfigured?['fixture-dr2']:[]; 
            return true;
        }
        this.isValid=!settings.badReferences.has(this.inputViewId ?? this.inputFilePath);
        return this.isValid;
    }
}
class Gaia {
    executeGlobal() {
        events.push(['Gaia',this.command,this.dataRelease]);
        this.isValid=settings.gaiaConfigured;
        return true;
    }
}
class Format {
    constructor(ext) {this.isNull=ext==='';this.canStoreImageProperties=ext==='.xisf';}
}
class FileInstance {
    open(name) {this.name=name;this.imageProperties=files.get(name);return files.has(name);}
    close() {events.push(['close',this.name]);}
}
const File={
    systemTempDirectory:'fixture-temp',
    extractExtension:name=>path.extname(name),
    uniqueFileName:()=>{events.push(['allocate']);return 'fixture-model.xisf';},
    exists:()=>true,
    remove:name=>events.push(['remove',name]),
};
const context=vm.createContext({
    Array,File,FileFormat:Format,FileFormatInstance:FileInstance,
    ImageSources:{isView:item=>'viewId' in item,text:item=>item.viewId??item.path},
    View:{viewById:id=>views.get(id)},SpectrophotometricFluxCalibration:SPFC,
    MultiscaleGradientCorrection:MGC,Gaia,format:util.format,
    console:{writeln:message=>events.push(['console',message]),flush(){}},
},{codeGeneration:{strings:false,wasm:false}});
const code='var AstrometricGradientCorrection=class {\n'+
           signatures.map(s=>section(s,'   }')).join('\n')+
           '\n};\nvar verifyMosaic=function({stageGroups,config,gradientReference,items,corrected,callback,number}){\n'+
           section(preflight,'         }')+'\n};';
new vm.Script(code,{filename:sourceLeaf}).runInContext(context,{timeout:1000});
const Engine=context.AstrometricGradientCorrection;

const calibrated={path:'calibrated.xisf'}, missing={path:'uncalibrated.xisf'};
const reference={viewId:'reference'};
const params=(changes={})=>({stageGroups:[{filter:null,label:'fixture',members:[0,1]}],
    config:{mosaicGradientCorrection:true,allowMARSMosaics:false},gradientReference:null,
    items:[calibrated,missing],corrected:null,callback:null,number:i=>i+1,...changes});
const runMosaic=changes=>context.verifyMosaic.call({CheckAbort(){}},params(changes));
const cases=[];
function check(test, expect) {
    Engine.spectra=null;
    events=[];
    files=new Map([['calibrated.xisf',[{id:flag}]],['uncalibrated.xisf',[]],
                   ['broken.xisf',[[flag,[1]]]],['corrected.xisf',[[flag,[1]]]]]);
    views=new Map([['reference',{isNull:false,hasProperty:key=>key===flag}]]);
    settings={spectraValid:true,marsConfigured:true,gaiaConfigured:true,badReferences:new Set()};
    expect();
    cases.push({test,passed:true});
}

check('availabilityChecksSpfcMarsAndGaia',()=>{
    Engine.CheckAvailability();
    assert.deepEqual(events.map(a=>a.slice(0,2)),
        [['SPFC','get-spectra'],['MGC','set-default-database-files'],['Gaia','get-info']]);
    assert.equal(events.at(-1)[2],4);
});
check('missingSpfcSpectraStopsBeforeMars',()=>{
    settings.spectraValid=false;
    assert.throws(()=>Engine.CheckAvailability(),/Unable to read the spectra database/);
    assert.equal(events.length,1);
});
check('missingMarsDatabaseStopsWhenNoUserReference',()=>{
    settings.marsConfigured=false;
    assert.throws(()=>Engine.CheckAvailability(),/No MARS database files/);
    assert.ok(!events.some(a=>a[0]==='Gaia'));
});
check('userReferenceSkipsMarsListButStillRequiresGaia',()=>{
    settings.marsConfigured=false;
    settings.gaiaConfigured=false;
    assert.throws(()=>Engine.CheckAvailability(reference),/Gaia DR3\/SP database is not configured/);
    assert.deepEqual(events.map(a=>a[0]),['SPFC','Gaia']);
});
check('missingCalibrationReturnsFalseAndDoesNotRunModel',()=>{
    assert.equal(Engine.VerifyReferences(missing,['L'],'fixture-temp',false),false);
    assert.deepEqual(events,[['close','uncalibrated.xisf']]);
});
check('marsModelUsesFixedFactorsAndExplicitFallback',()=>{
    assert.equal(Engine.VerifyReferences(calibrated,['R','G','B'],'fixture-temp',true),true);
    const mgc=events.find(a=>a[0]==='MGC')[2];
    assert.equal(mgc.autoScaleFactors,false);
    assert.equal(mgc.enforceFieldLimits,false);
    assert.equal(mgc.allowMARSMosaics,true);
    assert.equal(mgc.useMARSDatabase,true);
    assert.equal(mgc.marsDatabaseFiles.length,0);
    assert.deepEqual([mgc.redMARSFilter,mgc.greenMARSFilter,mgc.blueMARSFilter],['R','G','B']);
    assert.deepEqual(events.at(-1),['remove','fixture-model.xisf']);
});
check('userImageReferenceUsesCorrectViewOrFileBinding',()=>{
    for(const ref of [reference,{path:'reference.xisf'}]) {
        assert.equal(Engine.VerifyReferences(calibrated,['L'],'fixture-temp',false,ref),true);
        const mgc=events.filter(a=>a[0]==='MGC').at(-1)[2];
        assert.equal(mgc.useMARSDatabase,false);
        assert.equal(mgc.referenceImageId,ref.viewId??'');
        assert.equal(mgc.referenceFilePath,ref.path??'');
    }
});
check('invalidModelThrowsAndCleansTemporaryFile',()=>{
    settings.badReferences.add('broken.xisf');
    assert.throws(()=>Engine.VerifyReferences({path:'broken.xisf'},['L'],'fixture-temp',false),
                  /MARS reference data check failed/);
    assert.deepEqual(events.at(-1),['remove','fixture-model.xisf']);
});
check('mosaicReportsPartialFluxCalibration',()=>{
    runMosaic({});
    const texts=events.filter(a=>a[0]==='console').map(a=>a[1]);
    assert.ok(texts.some(msg=>msg.includes('1 of 2 images verified') &&
                              msg.includes('the others are not flux calibrated')));
});
check('mosaicFailsOnUnusableMarsReference',()=>{
    settings.badReferences.add('broken.xisf');
    assert.throws(()=>runMosaic({items:[calibrated,{path:'broken.xisf'}]}),
                  /image 2 of the mosaic fixture.*broken\.xisf.*fallback/);
    assert.deepEqual(events.at(-1),['remove','fixture-model.xisf']);
});
check('mosaicChecksCorrectedCopyAndSkipsMarsPreflightWithUserReference',()=>{
    runMosaic({corrected:['corrected.xisf',null]});
    assert.ok(events.some(a=>a[0]==='MGC' && a[2].inputFilePath==='corrected.xisf'));
    events=[];
    runMosaic({gradientReference:reference});
    assert.deepEqual(events,[]);
});
check('unknownMosaicFilterStopsBeforeModel',()=>{
    assert.throws(()=>runMosaic({stageGroups:[{filter:{kind:'unknown',label:'X'},members:[0,1]}]}),
                  /not a MARS channel/);
    assert.ok(!events.some(a=>a[0]==='MGC'));
});

console.log(JSON.stringify({schema:'BKL046_ASTROMETRIC_MARS_MOSAIC_PRECHECK_CONTRACT_V1',
    graphSha256:graphPin,sourceSha256:digest(source),cases,
    genuineMethods:signatures.map(s=>s.trim().split('(')[0].split(' ').at(-1)),
    genuineMosaicPrecheckBlock:true,
    detectorDataRead:false,marsDatabaseRead:false,nativeMgcExecuted:false,
    mosaicComposed:false,pixInsightStarted:false,scientificClosures:0},null,2));