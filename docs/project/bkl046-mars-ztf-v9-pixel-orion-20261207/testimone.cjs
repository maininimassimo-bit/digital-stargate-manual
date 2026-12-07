"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const vm=require("node:vm");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const sha=data=>crypto.createHash("sha256").update(data).digest("hex");
const env=vm.createContext({UndoFlag:{NoSwapFile:17}});
vm.runInContext(fs.readFileSync(path.join(__dirname,"pixel_orion.js"),"utf8"),env);
const width=3072,height=3080,count=width*height;
const source=new Float32Array(fs.readFileSync(input.baseline).buffer);
const fixedModel=new Float32Array(fs.readFileSync(input.model).buffer);
const expected=fs.readFileSync(input.expected);
assert.equal(source.length,count);
assert.equal(fixedModel.length,count);

class Image {
    constructor(samples,kind,state){
        Object.assign(this,{samples,kind,state,width,height,numberOfChannels:1,
           numberOfNominalChannels:1,isReal:true,bitsPerSample:32});
    }
    getSamples(out,x0,y0,x1,y1,ch){
        assert.equal(ch,0);
        assert.equal(x0,0);
        assert.equal(x1,width);
        assert.equal(y1,y0+1);
        const row=this.samples.subarray(y0*width,y1*width);
        out.set(row);
    }
    setSamples(input,x0,y0,x1,y1,ch){
        assert.equal(this.kind,"working");
        assert.equal(this.state.begins,1);
        assert.equal(this.state.ends,0);
        assert.equal(x0,0);
        assert.equal(x1,width);
        assert.equal(y1,y0+1);
        assert.equal(ch,0);
        this.samples.set(input,y0*width);
        this.state.rows++;
    }
}
const scope={operation:"BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC",field:"Orion",reservation:"fixture"};
const objects={width,height,dnPerEncodedUnit:131072,dnAtEncodedZero:-1024,modelUnits:"SIGNED_MODEL_IN_ENCODED_SAMPLE_UNITS",
    coveredPixels:input.covered,baseline:{objectId:"original"},model:{objectId:"model"},working:{objectId:"working"}};
const focus=source.findIndex(value=>value!==0);
function attempt(mode){
    const working=new Float32Array(source);
    const model=new Float32Array(fixedModel);
    const state={begins:0,ends:0,rows:0};
    if(mode==="clipping")model[focus]=2;
    if(mode==="copyDiffers")working[focus]+=0.125;
    const baselineView={id:"baseline",image:new Image(source,"baseline",state)};
    const modelView={id:"model",image:new Image(model,"model",state)};
    const workingView={id:mode==="aliasedView"?"baseline":"working",image:new Image(working,"working",state),
        beginProcess(flags){assert.equal(flags,17);state.begins++;},
        endProcess(){state.ends++;}};
    const sourceSha=sha(Buffer.from(source.buffer));
    const modelSha=sha(Buffer.from(model.buffer));
    let reason=null,median=null;
    try{
        const ops=env.bindOrionPixelOperations(scope,{baseline:baselineView,model:modelView,working:workingView},objects,
            ()=>mode!=="authorityLost" || state.rows<64);
        median=ops.applyOnlyToWorking(scope,objects.working)[0];
        assert.throws(()=>ops.applyOnlyToWorking(scope,objects.working),/ZTF_ORION_PIXELS_REPLAY/);
    }catch(error){reason=error.message;}
    assert.equal(sha(Buffer.from(source.buffer)),sourceSha);
    assert.equal(sha(Buffer.from(model.buffer)),modelSha);
    const results={ordinary:null,aliasedView:"ZTF_ORION_PIXELS_VIEW_ALIAS",
        clipping:"ZTF_ORION_PIXELS_WOULD_CLIP",copyDiffers:"ZTF_ORION_PIXELS_LINEAGE",
        authorityLost:"ZTF_ORION_PIXELS_CUSTODY"};
    assert.equal(reason,results[mode],mode);
    if(mode==="ordinary"){
        assert.equal(median,input.median);
        assert.deepEqual(Buffer.from(working.buffer),expected);
        assert.equal(state.rows,height);
        assert.equal(state.begins,state.ends);
    }else if(mode==="authorityLost"){
        assert.equal(state.rows,64);
        assert.equal(state.begins,state.ends);
    }else{
        assert.equal(state.rows,0);
        assert.equal(state.begins,0);
    }
    return {case:mode,reason,rowsWritten:state.rows,sourceAndModelUntouched:true};
}
const cases=["ordinary","aliasedView","clipping","copyDiffers","authorityLost"].map(attempt);
console.log(JSON.stringify({cases,pixels:count,covered:input.covered,binaryReadbackMatches:true,
    pjsrImageApiSimulated:true,nativeAdmission:false,pixInsightStarted:false,scientificClosures:0}));
