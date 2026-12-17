const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
const {run}=require("./osserva-lettura.js");
const [folder,output]=process.argv.slice(2);
const digest=(bytes)=>crypto.createHash("sha256").update(bytes).digest("hex");
const bytes=fs.readFileSync(path.join(folder,"plan.json"));
const plan=JSON.parse(bytes);
if (digest(bytes)!=="7efe812ddd956184789a0f04a7cee97e4412f4b925ddec47c66df8591b720c0a") {
    throw new Error("Frozen fit probe plan differs");
}
for (const [leaf,plane] of Object.entries(plan.planes)) {
    if (digest(fs.readFileSync(path.join(folder,leaf)))!==plane.sha256) {
        throw new Error("Frozen fit probe input differs: "+leaf);
    }
}
const read=(leaf,options={})=>{
    const plane=plan.planes[leaf];
    const {width,height}=plane;
    const gain=plane.bitpix>0?1/65535:1e-4;
    const samples=plane.data.map((_,i)=>{
        const x=i%width;
        const y=Math.floor(i/width);
        let sample=.25+gain*plane.data[(options.flipY?height-1-y:y)*width+x];
        if (options.distort && i===517) sample+=1;
        return sample;
    });
    const answer={width,height,channels:1,bits:64,real:true,samples};
    if (options.truncate) answer.samples.pop();
    return answer;
};
const direct=run(plan,(leaf)=>read(leaf));
const flipped=run(plan,(leaf)=>read(leaf,{flipY:true}));
if (!direct.consistent || direct.commonOrientations.join()!=="direct" ||
    !flipped.consistent || flipped.commonOrientations.join()!=="flip-y") {
    throw new Error("Orientation detection failed");
}
const target="measured-sci.fits";
const mixed=run(plan,(leaf)=>read(leaf,{flipY:leaf===target}));
const distorted=run(plan,(leaf)=>read(leaf,{distort:leaf===target}));
const truncated=run(plan,(leaf)=>read(leaf,{truncate:leaf===target}));
if (mixed.consistent || mixed.commonOrientations.length || distorted.consistent || truncated.consistent ||
    distorted.rejected[0]?.error!=="NO_AFFINE_SAMPLE_MAPPING" ||
    truncated.rejected[0]?.error!=="INCOMPLETE_OR_INVALID_SAMPLES") {
    throw new Error("Negative probe outcome differs");
}
const receipt={
    schema:"BKL046_NGC288_FITS_READ_PROBE_OFFLINE_V1",
    planSha256:digest(bytes),
    runnerSha256:digest(fs.readFileSync(path.join(__dirname,"osserva-lettura.js"))),
    stagedLeaves:Object.keys(plan.planes).length,
    cases:{affineDirect:"DIRECT",affineVerticalFlip:"FLIP_Y",mixedOrientations:"REJECTED",
        oneCorruptedSample:"REJECTED",truncatedPlane:"REJECTED"},
    usedSimulatedReader:true,pixInsightExecuted:false,
};
fs.writeFileSync(output,JSON.stringify(receipt,null,2)+"\n",{flag:"wx"});
