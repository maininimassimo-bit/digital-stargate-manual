const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const staged = process.argv[2];
const text = fs.readFileSync(path.join(staged,"entry.js"),"utf8");
assert.ok(text.startsWith("#engine v8\n"));
const code = text.slice("#engine v8\n".length);
function test(build) {
  const outputs = new Map(), windows = [], executions = [];
  function DrizzleIntegration() {
    for (const p of ("inputData onError enableCFA cfaPattern scale dropShrink kernelFunction useLUT "+
      "enableRejection enableImageWeighting enableSurfaceSplines enableLocalNormalization "+
      "enableAdaptiveNormalization truncateOnOutOfRange closePreviousImages showImages kernelGridSize "+
      "originX originY useROI noGUIMessages enableLocalDistortion").split(" ")) this[p]=null;
    this.toSource=()=> "simulated parameter source";
    this.executeGlobal=()=>{
      assert.equal(this.inputData.length,16);
      assert.equal(this.originX,0);
      assert.equal(this.originY,0);
      assert.equal(this.enableImageWeighting,false);
      assert.equal(this.enableRejection,false);
      executions.push(this.inputData);
      this.integrationImageId="intensity";
      this.weightImageId="weight";
      for (const id of [this.integrationImageId,this.weightImageId]) {
        const win={mainView:{id,image:{width:32,height:32,numberOfChannels:3}},
          forceClose(){windows.splice(windows.indexOf(this),1);}};
        windows.push(win);
      }
      return true;
    };
  }
  Object.assign(DrizzleIntegration,{Abort:0,Auto:0,Kernel_Square:0});
  function FileFormatInstance() {
    this.create=p=>{this.path=p;this.isOpen=true;return true};
    this.setOptions=o=>o.bitsPerSample===64 && o.ieeefpSampleFormat;
    this.writeImage=()=>true;
    this.close=()=>{this.isOpen=false;outputs.set(this.path,"simulated fits");return true};
  }
  const context={DrizzleIntegration,FileFormatInstance,FileFormat:function(){},ImageDescription:function(){},
    File:{exists:p=>fs.existsSync(p)||outputs.has(p),directoryExists:p=>fs.statSync(p).isDirectory(),
      writeTextFile:(p,data)=>outputs.set(p,JSON.parse(data))},
    ImageWindow:{windows,windowById:id=>windows.find(w=>w.mainView.id===id)},
    CoreApplication:{versionBuild:build},console:{writeln:()=>{}}};
  const run=()=>vm.runInNewContext(code,context);
  if (build!==1719) {
    assert.throws(run,/Unexpected build/);
    assert.equal(executions.length,0);
    assert.equal(outputs.size,0);
  } else {
    run();
    const completion=[...outputs.entries()].find(([name])=>name.endsWith("/receipt.json"));
    assert.equal(executions.length,1);
    assert.equal(outputs.size,3);
    assert.equal(windows.length,0);
    assert.equal(completion[1].complete,true);
    assert.equal(completion[1].cases.length,1);
    assert.equal(completion[1].stageSha256,require("node:crypto").createHash("sha256")
      .update(fs.readFileSync(path.join(staged,"stage-manifest.json"))).digest("hex"));
  }
}
test(1719);
test(1718);
console.log(JSON.stringify({geometryCases:1,simulatedFitsExports:2,wrongBuildRefused:true,nativeExecutions:0}));
