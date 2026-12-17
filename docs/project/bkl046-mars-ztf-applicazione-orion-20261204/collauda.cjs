"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {applyCheckedOrion} = require("./applica.js");

const sha = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const receiptFile = path.join(process.argv[2],"riscontro.json");
const rawReceipt = fs.readFileSync(receiptFile);
const expectedReceipt = "41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e";
assert.equal(sha(rawReceipt),expectedReceipt);
const orion = JSON.parse(rawReceipt).fields.Orion;

function pixels(src, width, height) {
    let point = 0;
    for (; point < src.length; point += 80)
        if (src.toString("ascii",point,point+8).trim() === "END") break;
    assert.ok(point < 144000);
    const offset = (Math.floor(point/2880)+1)*2880;
    const values = new Float32Array(width*height);
    for (let i=0;i<values.length;i++) values[i] = src.readFloatBE(offset+4*i);
    return values;
}

function fixture(base, width, height, kind, expectedCovered) {
    const modelData = new Float32Array(base.length), working = base.slice(), mask = new Uint8Array(base.length);
    let covered = 0;
    for (let i=0;i<base.length;i++) {
        if (base[i] !== 0) { mask[i]=1; covered++; }
        modelData[i] = (i%113-56)/131072;
    }
    if (expectedCovered !== undefined) assert.equal(covered,expectedCovered);
    const first = mask.indexOf(1), uncovered = mask.indexOf(0);
    if (kind === "precorrupted") working[first] += .001;
    if (kind === "badMask") mask[uncovered] = 1;
    if (kind === "nanModel") modelData[first] = NaN;
    if (kind === "clipping") modelData[first] = 2;
    const object = (objectId, key) => ({objectId,sha256:sha(key),byteLength:4*base.length,width,height});
    const baseline = object("baseline","fit"), model = object("model","fit-model");
    const spec = {width,height,baseline,model,working:kind === "alias" ? baseline : object("working","copy"),
        modelUnits:kind === "wrongUnits" ? "DN" : "SIGNED_MODEL_IN_ENCODED_SAMPLE_UNITS",
        dnPerEncodedUnit:131072,dnAtEncodedZero:-1024,coveredPixels:covered};
    let applied = 0, published = 0, saved = 0;
    const row = (array, y) => array.subarray(y*width,(y+1)*width);
    const io = {
        assertCurrentAdmission(){return kind !== "noAdmission" && !(kind === "lost" && applied>0) && !(kind === "lostAfterSave" && saved>0);},
        heldBaseline(){return baseline;},
        heldModel(){return kind === "modelSubstitution" && applied ? object("replacement","fit-model") : model;},
        assertOriginalLineage(){return kind !== "wrongLineage";},
        readBaselineRow(y){return row(base,y);},
        readWorkingRow(y){return row(working,y);},
        readModelRow(y){return row(modelData,y);},
        readCoverageRow(y){return row(mask,y);},
        applyOnlyToWorking() {
            applied++;
            const valid = Array.from({length:113}, () => 0);
            for (let i=0;i<base.length;i++) if (mask[i]) valid[i%113]++;
            let c=0, selected=0;
            while(c+valid[selected]<=Math.floor(covered/2)) c+=valid[selected++];
            const median=Math.fround((selected-56)/131072);
            for (let i=0;i<base.length;i++) if (mask[i])
                working[i]=base[i]-modelData[i]+median;
            if (kind === "outputDrift") working[first] += .001;
            if (kind === "maskDrift") working[uncovered] = -0;
            return [kind === "medianDrift" ? median+.001 : median];
        },
        assertWorkingWcs(){return kind !== "wcsDrift";},
        saveWorkingCandidate(){
            saved++;
            return object(kind === "badStagedId" ? "other" : "working","result");
        },
        verifySavedWorking(binding,pin,expected){
            if (kind === "savedReadbackDiffers") return false;
            const reloaded = working.slice();
            return reloaded.every((value,i)=>Object.is(value,expected[i]));
        },
        publishWorking(binding,pin){published++;return pin;}
    };
    return { run:()=>applyCheckedOrion({field:kind === "m20"?"M20":"Orion"},spec,io),
        counts:()=>[applied,published] };
}

const input = fs.readFileSync(path.join(process.argv[2],orion.output.name));
assert.equal(sha(input),orion.output.sha256);
const [h,w]=orion.shape;
const full=fixture(pixels(input,w,h),w,h,"valid",orion.comparedPixels-orion.zeroSentinels);
const fullResult=full.run();
assert.deepEqual(full.counts(),[1,1]);
assert.equal(fullResult.comparedPixels,orion.comparedPixels);

const errors = [
    ["m20","UNIT_OR_FIELD",0],["wrongUnits","UNIT_OR_FIELD",0],["alias","ALIAS",0],
    ["noAdmission","CUSTODY",0],["wrongLineage","CUSTODY",0],["precorrupted","COPY_DIFFERS",0],
    ["badMask","ZERO_SENTINEL",0],["nanModel","MODEL_OR_MASK",0],["clipping","WOULD_CLIP",0],
    ["lost","CUSTODY",1],["modelSubstitution","CUSTODY",1],["outputDrift","PIXEL_DIFFERS",1],
    ["maskDrift","PIXEL_DIFFERS",1],["medianDrift","MEDIAN_DIFFERS",1],["wcsDrift","WCS_DIFFERS",1],
    ["badStagedId","STAGING",1],["savedReadbackDiffers","SAVED_READBACK",1],["lostAfterSave","CUSTODY",1]
];
for (const [kind,error,applied] of errors) {
    const scenario=fixture(Float32Array.from([0,.4,.5,.3,.2,.4]),3,2,kind);
    assert.throws(scenario.run, new RegExp(error));
    assert.deepEqual(scenario.counts(),[applied,0]);
}
process.stdout.write(JSON.stringify({
    schema:"BKL046_MARS_ZTF_ORION_APPLICATION_FIXTURE_V1", inputReceiptSha256:expectedReceipt,
    actualFITSReadbackSha256:orion.output.sha256, fullOrionPixels:fullResult.comparedPixels, fullOrionCovered:fullResult.coveredPixels,
    candidateSha256:sha(fs.readFileSync(require.resolve("./applica.js"))), negativeCases:errors.map(row=>row[0]),
    gradientSimulated:true, pjsrSimulated:true, nativeExecutions:0, admissionRequested:false, scientificClosures:0
},null,2)+"\n");