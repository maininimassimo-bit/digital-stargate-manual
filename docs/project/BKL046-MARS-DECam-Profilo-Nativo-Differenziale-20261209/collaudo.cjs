'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {execFileSync}=require('node:child_process');
const here=__dirname;
const library=fs.readFileSync(path.join(here,'finali','libreria.js'));
const manifest=JSON.parse(fs.readFileSync(path.join(here,'finali','manifest.json')));
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(sha(library),manifest.librarySha256);
const frozen=JSON.parse(execFileSync(process.argv[2],['-B','-S',path.join(here,'fixture.py')]));
const fragment=fs.readFileSync(path.join(here,'..','BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203','decam-fragment.xspd'));
const before=Buffer.from('Factory export for the simulated API');
const after=Buffer.from('Verified export for the simulated API');
const profiles=['BKL046_DECAM_PROFILE_BEFORE_V1','BKL046_DECAM_PROFILE_AFTER_V1','BKL046_DECAM_PROFILE_CONFIRM_V1'];

function run(mode,error,frameCount){
    const data=structuredClone(frozen);
    if(mode==='premature')data.inputs.original.binding.catalogSha256='0'.repeat(64);
    const files=new Map([[data.directory+'decam-fragment.xspd',fragment]]);
    const io={exists:p=>files.has(p),size:p=>(files.get(p)||[]).length,read:p=>files.get(p),hashBytes:sha};
    let catalogue=[],merged=false,pending,opens=0,closes=0,science=0,live=true;
    const frames=[];
    const context=vm.createContext({
        Gaia:class {
            static DataRelease_3_SP=9;
            executeGlobal(){
                if(this.command==='configure')catalogue=this.databaseFilePaths;
                else{
                    assert.equal(this.command,'get-info');
                    this.databaseFilePaths=mode==='wrongGaia'?catalogue.map(([p])=>[p+'x']):catalogue;
                    this.isValid=true;
                    this.databaseHasMeanSpectrumData=true;
                }
                return true;
            }
        },
        FilterManager:class {
            static Task_ExportXML=1;
            static Task_MergeXML=2;
            executeGlobal(){
                if(this.task===1)files.set(this.path,merged?after:before);
                else{
                    assert.equal(this.task,2);
                    assert.equal(this.path,data.directory+'decam-fragment.xspd');
                    merged=true;
                }
                return true;
            }
        }
    });
    vm.runInContext(library.toString('utf8'),context);
    const wire={
        send(raw){
            const row=JSON.parse(raw);
            assert.equal(row.schema,profiles[frames.length]);
            assert.equal(row.reservation,data.plan.scope.reservation);
            assert.equal(row.nonce,data.plan.nonce);
            assert.equal(row.descriptorSha256,data.plan.descriptorSha256);
            frames.push(row.schema);
            let proof=true;
            if(row.schema===profiles[0]){
                assert.equal(row.fragment.sha256,sha(fragment));
                assert.equal(row.configuredGaiaSha256,data.profile.configuredGaiaSha256);
            }else if(row.schema===profiles[1]){
                assert.equal(row.after.sha256,sha(after));
                proof={...data.profile.settings.spectralBinding,baselineCatalogSha256:sha(before),
                    readbackCatalogSha256:mode==='wrongReadback'?'0'.repeat(64):sha(after)};
            }else{
                assert.equal(row.readbackCatalogSha256,sha(after));
                assert.equal(row.settingsSha256,data.profile.settingsSha256);
                proof=mode!=='noConfirmation';
            }
            if(mode==='lostAdmission') live=false;
            pending=context.decamProfileCanonical({
                proof,requestSha256:mode==='wrongReply'?'0'.repeat(64):sha(raw)
            });
        },
        receiveAcceptance(){return pending;},
        close(){closes++;}
    };
    context.decamPjsrFileIO=()=>io;
    context.createDifferentialRuntime=()=>({assertAdmitted:()=>live,requestIO:{hashAscii:sha}});
    context.openDecamPjsrPipe=endpoint=>{assert.equal(endpoint,data.endpoint);opens++;return wire;};
    context.createDifferentialNativeOperations=(plan,{inputs})=>{
        assert.deepEqual(frames,profiles);
        for(const arm of Object.keys(plan.stages)){
            assert.equal(inputs[arm].binding.catalogSha256,sha(after));
            assert.equal(inputs[arm].binding.filterExports.baselineCatalogSha256,sha(before));
            assert.equal(inputs[arm].binding.filterExports.readbackCatalogSha256,sha(after));
        }
        return {hashAscii:sha};
    };
    context.bindDifferentialPipe=(_plan,seen)=>{assert.equal(seen,wire);return {};};
    context.createDifferentialProducer=()=>({advance(){science++;return 'MODEL_READ_BACK';}});
    if(error)assert.throws(()=>context.runDecamDifferentialEntry(data),error);
    else assert.equal(context.runDecamDifferentialEntry(data).length,3);
    assert.deepEqual([frames.length,opens,closes,science],[frameCount,1,1,error?0:3]);
    return {mode,profileFrames:frames.length,scientificStagesReached:science,oneSharedPipe:opens===1&&closes===1};
}

const cases=[
    ['valid',null,3],['premature',/DECAM_DIFFERENTIAL_PROFILE_SPECIFICATION/,0],
    ['wrongGaia',/DECAM_GAIA_WRONG_ROSTER/,0],['wrongReply',/DECAM_PROFILE_CLIENT_ACK/,1],
    ['lostAdmission',/DECAM_PROFILE_CLIENT_ACK/,1],['wrongReadback',/DECAM_WORKING_XSPD_READBACK/,2],
    ['noConfirmation',/DECAM_DIFFERENTIAL_PROFILE_CONFIRMATION/,3],
].map(row=>run(...row));
console.log(JSON.stringify({cases,librarySha256:manifest.librarySha256,gaiaAndFilterManagerSimulated:true,
    nativeScience:false,pixInsightStarted:false,admissionRequested:false},null,2));
