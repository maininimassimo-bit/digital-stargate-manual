"use strict";

function applyNativeOrionWorkingCopy(scope, paths, baseline, model, supervisor, readFilePin) {
    const operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC";
    const width=3072,height=3080,count=width*height;
    const context=Object.freeze({...scope});
    const root=paths.root;
    function need(ok,error) {
        if(!ok) throw Error(error);
    }
    function admit(){
        need(supervisor.assertLive(context)===true,"ZTF_ORION_WORKING_ADMISSION");
    }
    function ask(action,details){
        admit();
        return supervisor.request(action,context,details);
    }
    function samePin(first,second){
        return first && second && first.objectId===second.objectId && first.sha256===second.sha256 &&
            first.byteLength===second.byteLength;
    }
    need(scope.operation===operation && scope.field==="Orion" && typeof root==="string" &&
        root.startsWith("O:/") && root.endsWith("/"+scope.reservation) &&
        paths.baseline===root+"/stage-1-calibrated.xisf" && paths.model===root+"/stage-1-model.xisf" &&
        paths.output===root+"/stage-1-treated.xisf" && typeof readFilePin==="function" &&
        baseline.objectId!==model.objectId,"ZTF_ORION_WORKING_SCOPE");
    need(ask("reserve",{baseline,model,path:paths.output})===true,"ZTF_ORION_WORKING_RESERVE");

    const prior=new Set(Array.from(ImageWindow.windows,window=>window.mainView.id));
    const owned=[];
    function closeOwned(){
        let failure=null;
        while(owned.length>0){
            const window=owned.pop();
            try{
                if(!window.isNull)window.forceClose();
            }catch(error){
                if(failure===null)failure=error;
            }
        }
        if(failure!==null)throw failure;
    }
    function openCopy(file,suffix){
        admit();
        const expected="BKL046_"+scope.reservation.replace(/-/g,"")+"_"+suffix;
        const returned=ImageWindow.open(file,expected,"no-normalize non-interactive verbosity 0",true);
        need(Array.isArray(returned),"ZTF_ORION_WORKING_OPEN");
        for(const candidate of returned) {
            if(candidate && !candidate.isNull && candidate.mainView && !prior.has(candidate.mainView.id)){
                prior.add(candidate.mainView.id);
                owned.push(candidate);
            }
        }
        need(returned.length===1 && returned[0]===owned[owned.length-1] &&
            returned[0].mainView.id===expected,"ZTF_ORION_WORKING_VIEW");
        return returned[0];
    }
    try {
        const source=openCopy(paths.baseline,"baseline");
        const signed=openCopy(paths.model,"model");
        const working=openCopy(paths.baseline,"working");
        const objects={width,height,dnPerEncodedUnit:131072,dnAtEncodedZero:-1024,
            modelUnits:"SIGNED_MODEL_IN_ENCODED_SAMPLE_UNITS",coveredPixels:paths.coveredPixels,
            baseline,model,working:{objectId:working.mainView.id}};
        const ops=bindOrionPixelOperations(context,
            {baseline:source.mainView,model:signed.mainView,working:working.mainView},objects,
            ()=>supervisor.assertLive(context)===true);
        const median=ops.applyOnlyToWorking(context,objects.working)[0];
        admit();
        need(!File.exists(paths.output),"ZTF_ORION_WORKING_COLLISION");
        need(working.saveAs(paths.output,false,false,true,true,"non-interactive")===true,
            "ZTF_ORION_WORKING_SAVE");
        admit();
        const file=readFilePin(paths.output,80*1024*1024);
        const protectedFile=ask("hold",{file});
        need(protectedFile && protectedFile.artifact && protectedFile.artifact.sha256===file.sha256 &&
            protectedFile.artifact.byteLength===file.byteLength && protectedFile.pixels===count &&
            protectedFile.covered===paths.coveredPixels && protectedFile.medianEncoded===median,
            "ZTF_ORION_WORKING_PARENT_READBACK");
        const reopened=openCopy(paths.output,"reread");
        const output=reopened.mainView.image,original=working.mainView.image;
        need(output.width===width && output.height===height && output.bitsPerSample===32 &&
            output.numberOfChannels===1 && output.isReal===true,"ZTF_ORION_WORKING_REOPEN");
        for(let y=0;y<height;y++){
            if(y%64===0)admit();
            const actual=new Float64Array(width),reference=new Float64Array(width);
            actual.fill(NaN);
            reference.fill(NaN);
            output.getSamples(actual,0,y,width,y+1,0);
            original.getSamples(reference,0,y,width,y+1,0);
            for(let x=0;x<width;x++)
                need(Number.isFinite(actual[x]) && Object.is(actual[x],reference[x]),"ZTF_ORION_WORKING_PIXEL_REREAD");
        }
        closeOwned();
        const accepted=ask("readback",{artifact:protectedFile.artifact,pixels:count,medianEncoded:median});
        need(accepted && accepted.field==="Orion" && samePin(accepted.source,baseline) &&
            samePin(accepted.artifact,protectedFile.artifact),"ZTF_ORION_WORKING_PUBLICATION");
        return accepted;
    }catch(error){
        try{closeOwned();}catch(_){}
        throw error;
    }
}
