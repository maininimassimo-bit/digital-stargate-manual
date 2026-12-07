"use strict";

function bindOrionPixelOperations(scope, views, objects, assertCustody) {
    const operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC";
    const width=3072,height=3080,count=width*height;
    const {baseline,model,working}=views;
    function need(ok,error) {
        if(!ok) throw Error(error);
    }
    need(scope.operation===operation && scope.field==="Orion" && typeof assertCustody==="function" &&
        objects.width===width && objects.height===height && objects.dnPerEncodedUnit===131072 &&
        objects.dnAtEncodedZero===-1024 && objects.modelUnits==="SIGNED_MODEL_IN_ENCODED_SAMPLE_UNITS",
        "ZTF_ORION_PIXELS_SCOPE");
    const refs=[baseline,model,working];
    need(refs.every(view=>view && !view.isNull && typeof view.id==="string" && view.id.length>0) &&
        new Set(refs.map(view=>view.id)).size===3 &&
        new Set([objects.baseline.objectId,objects.model.objectId,objects.working.objectId]).size===3,
        "ZTF_ORION_PIXELS_VIEW_ALIAS");
    const ids=refs.map(view=>view.id);
    function images(){
        const current=refs.map(view=>view.image);
        need(refs.every((view,index)=>!view.isNull && view.id===ids[index]) && new Set(current).size===3 &&
            current.every(image=>image && image.width===width && image.height===height &&
                image.numberOfChannels===1 && image.numberOfNominalChannels===1 && image.isReal===true &&
                image.bitsPerSample===32),
            "ZTF_ORION_PIXELS_VIEW_DRIFT");
        return current;
    }
    function guard(wanted, candidate){
        need(wanted===scope && candidate===objects.working && assertCustody(scope,objects)===true,
            "ZTF_ORION_PIXELS_CUSTODY");
        return images();
    }
    function readRow(image,y){
        need(Number.isSafeInteger(y) && y>=0 && y<height,"ZTF_ORION_PIXELS_ROW");
        const values=new Float64Array(width);
        values.fill(NaN);
        image.getSamples(values,0,y,width,y+1,0);
        return values;
    }
    const row=(index,y)=>readRow(images()[index],y);
    let used=false;
    return {
        readBaselineRow:y=>row(0,y),
        readModelRow:y=>row(1,y),
        readWorkingRow:y=>row(2,y),
        readCoverageRow:y=>Uint8Array.from(row(0,y),value=>Object.is(value,0)?0:1),
        applyOnlyToWorking(wanted,candidate){
            need(!used,"ZTF_ORION_PIXELS_REPLAY");
            used=true;
            guard(wanted,candidate);
            const samples=new Float64Array(count);
            const output=new Float32Array(count);
            let total=0;
            for(let y=0;y<height;y++){
                const [original,gradient,copy]=(y%64===0?guard(wanted,candidate):images()).map(image=>readRow(image,y));
                for(let x=0;x<width;x++){
                    const value=original[x],g=gradient[x];
                    need(Object.is(copy[x],value) && Number.isFinite(g),"ZTF_ORION_PIXELS_LINEAGE");
                    if(Object.is(value,0))continue;
                    need(value>0 && value<1,"ZTF_ORION_PIXELS_BASELINE_RANGE");
                    samples[total++]=g;
                }
            }
            need(total>0 && total===objects.coveredPixels,"ZTF_ORION_PIXELS_COVERAGE");
            const mid=samples.subarray(0,total).sort()[Math.floor(total/2)];
            for(let y=0;y<height;y++){
                const [original,gradient]=(y%64===0?guard(wanted,candidate):images()).map(image=>readRow(image,y));
                for(let x=0;x<width;x++){
                    if(Object.is(original[x],0))continue;
                    const corrected=Math.fround(original[x]-gradient[x]+mid);
                    need(corrected>0 && corrected<1,"ZTF_ORION_PIXELS_WOULD_CLIP");
                    output[y*width+x]=corrected;
                }
            }
            guard(wanted,candidate);
            working.beginProcess(UndoFlag.NoSwapFile);
            try {
                for(let y=0;y<height;y++){
                    const target=(y%64===0?guard(wanted,candidate):images())[2];
                    target.setSamples(output.subarray(y*width,(y+1)*width),0,y,width,y+1,0);
                }
            } finally {
                working.endProcess();
            }
            guard(wanted,candidate);
            return [mid];
        }
    };
}
