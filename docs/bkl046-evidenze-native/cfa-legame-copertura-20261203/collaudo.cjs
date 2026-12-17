const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const code = fs.readFileSync(process.argv[2], "utf8");
const root = "O:/test-cfa-stage";
const cases = [], paths = new Set(), inventory = {};
for (const pattern of ["RGGB","GRBG","GBRG","BGGR"]) {
  for (const arm of ["distinct","repeated","weighted","matching","nonmatching"]) {
    const sidecars = Array.from({length:16}, (_,i) => {
      const numbered = String(i).padStart(2,"0");
      const suffix = ["matching","nonmatching"].includes(arm) ? (i ? "weighted" : "weighted-"+arm) : arm;
      return `${pattern}/frame-${numbered}-${suffix}.xdrz`;
    });
    for (const file of sidecars) paths.add(root+"/"+file), inventory[file] = "test";
    cases.push({pattern,arm,sidecars});
  }
}
function fixture(mode) {
  const stage = {schema:"BKL046_CFA_SQUARE_DROP_STAGING_V1",stageRoot:root,
    referenceArchiveSha256:"195cea2c9a9d71601e2f8af49e9a799b4a8a3e5baf0d8609d73df84466aa3e11",
    maskArchiveSha256:"822f4a3fcb57cc2ccff64c6261d8b6e0d424aab3089f58c68c6b7a21e1d50254",sha256:inventory,
    cases:structuredClone(cases)};
  const outputs = new Set(), windows = [], executions = [], logs = [];
  if (mode === "existing-output") outputs.add(root+"/products/BGGR/nonmatching/weights.fits");
  function window(id) {
    return {mainView:{id, image:{width:32,height:32,numberOfChannels:3}},
      forceClose(){windows.splice(windows.indexOf(this),1);}};
  }
  windows.push(window("original"));
  function DrizzleIntegration() {
    for (const name of ("inputData onError enableCFA cfaPattern scale dropShrink kernelFunction useLUT "+
      "enableRejection enableImageWeighting enableSurfaceSplines enableLocalNormalization "+
      "enableAdaptiveNormalization truncateOnOutOfRange closePreviousImages showImages kernelGridSize originX originY useROI noGUIMessages enableLocalDistortion").split(" ")) this[name]=null;
    if (mode === "missing-parameter") delete this.scale;
    this.toSource = () => "reference transcript";
    this.executeGlobal = () => {
      assert.equal(this.originX,0); assert.equal(this.originY,0); assert.equal(this.useROI,false); assert.equal(this.enableLocalDistortion,false); executions.push({rejection:this.enableRejection,weighting:this.enableImageWeighting});
      if(mode === "failed-execute") return false;
      this.integrationImageId = mode === "preexisting-view" ? "original" : "intensity";
      this.weightImageId = "weights";
      if(mode !== "preexisting-view") windows.push(window("intensity"));
      windows.push(window("weights"));
      return true;
    };
  }
  Object.assign(DrizzleIntegration,{Abort:0,Auto:0,Kernel_Square:0});
  function FileFormatInstance() {
    this.create = path => {this.path=path;this.isOpen=true;return true};
    this.setOptions = options => options.bitsPerSample===64 && options.ieeefpSampleFormat;
    this.writeImage = () => mode !== "failed-write";
    this.close = () => {this.isOpen=false;outputs.add(this.path);return true};
  }
  const context = {DrizzleIntegration,FileFormatInstance, FileFormat:function(){},ImageDescription:function(){},
    File:{exists:p=>paths.has(p)||outputs.has(p),directoryExists:()=>true},
    ImageWindow:{windows,windowById:id=>windows.find(w=>w.mainView.id===id)},
    console:{writeln:s=>logs.push(s)}};
  vm.createContext(context);
  vm.runInContext(code,context);
  if(mode === "wrong-sidecar") stage.cases.at(-1).sidecars[0]="wrong.xdrz";
  const run = () => context.runCoverageBatch(stage,root+"/products");
  return {run,outputs,windows,executions,logs};
}
const good = fixture("good");
assert.equal(good.run().length,20);
assert.equal(good.outputs.size,40);
assert.equal(good.logs.length,40);
assert.equal(good.executions.filter(e=>e.rejection).length,8);
assert.equal(good.executions.filter(e=>e.weighting).length,12);
assert.equal(good.windows[0].mainView.id,"original");
assert.equal(good.windows.length,1);
for (const [mode,message] of [
  ["existing-output",/Preexisting output/],["wrong-sidecar",/Unexpected sidecar/],
  ["missing-parameter",/Unavailable parameter/],["failed-execute",/DrizzleIntegration failed/],
  ["preexisting-view",/preexisting result view/],["failed-write",/FITS write failed/]]) {
  const failed = fixture(mode);
  assert.throws(failed.run,message);
  assert.equal(failed.windows[0].mainView.id,"original");
  if (mode !== "preexisting-view") assert.equal(failed.windows.length,1);
  if (["existing-output","wrong-sidecar","missing-parameter"].includes(mode)) assert.equal(failed.executions.length,0);
}
console.log(JSON.stringify({cases:20,exports:40,negativeControls:6,pixInsightStarted:false,admissionRequested:false}));
