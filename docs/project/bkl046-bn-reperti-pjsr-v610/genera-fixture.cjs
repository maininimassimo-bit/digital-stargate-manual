"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const vm=require("node:vm");
const [bodyFile,matrixFile,mockFile,scriptFile,bindingFile]=process.argv.slice(2);
const body=fs.readFileSync(bodyFile,"utf8");
const matrix=fs.readFileSync(matrixFile);
const digest=raw=>crypto.createHash("sha256").update(raw).digest("hex");
const mock=fs.readFileSync(mockFile,"utf8");
assert.equal(digest(mock),"4d90e3abb436d37996ba9086622c117963b148225fd6d01721b15e7d9bdd2837");
const snippet=mock.slice(mock.indexOf("function setup("),mock.indexOf("for (const strict of"));
const scriptBytes=fs.readFileSync(scriptFile);
const script=scriptBytes.toString("utf8").replace(/^#engine v8-private\r?\n/,"");
assert.notEqual(script,scriptBytes.toString("utf8"));
const binding=fs.readFileSync(bindingFile);
const {operation,reservation}=JSON.parse(binding);
const root="O:/BKL046-BN-native/"+operation+"-"+reservation;
const capture=root+"/capture";

function exercise(mode) {
   const logs=[];
   const ctx=vm.createContext({assert,structuredClone,console:{writeln:s=>logs.push(s),flush(){}},Buffer});
   ctx.global=ctx;
   vm.runInContext(body+"\n"+snippet.replaceAll("O:/test-bn",capture)+"\nglobalThis.testSetup = setup;",ctx);
   const env=ctx.testSetup({saveFailureAt:mode==="save-failure" ? 3 : -1,
      build:mode==="wrong-build" ? 1706 : 1719});
   Object.defineProperty(ctx.ImageWindow,"windows",{get:()=>mode==="existing-window" ? [{}] : [...env.open]});
   ctx.File.readFile=(file)=>{
      const raw=env.files.get(file);
      assert(raw!==undefined);
      return {raw:Buffer.from(raw),utf8ToString(){return this.raw.toString("utf8");}};
   };
   ctx.CryptographicHash=class {
      static SHA256=1;
      hash(bytes){return {toHex:()=>digest(bytes.raw)};}
   };
   env.files.set(root+"/admission-binding.json",mode==="altered-binding" ? Buffer.concat([binding,Buffer.from(" ")]) : binding);
   env.files.set(root+"/matrix.json",mode==="altered-matrix" ? Buffer.concat([matrix,Buffer.from(" ")]) : matrix);
   env.files.set(root+"/capture-entry.js",scriptBytes);
   const start=root+"/capture-start.json",finish=root+"/capture-finish.json",failure=root+"/capture-failure.json";
   if (mode==="existing-attempt")
      env.files.set(start,"existing");
   if (mode==="success") {
      // Reuse the mock globals, while evaluating the capture library only in the rendered program.
      const fresh=vm.createContext(Object.fromEntries(Object.keys(ctx).map(key=>[key,ctx[key]])));
      vm.runInContext(script,fresh);
      const ended=JSON.parse(env.files.get(finish));
      const output=process.argv[7];
      const images=process.argv[8];
      fs.mkdirSync(output);
      fs.mkdirSync(output+"/capture");
      for (const [file, value] of env.files) {
         const relative=file.slice(root.length+1);
         if (relative.endsWith(".xisf"))
            fs.copyFileSync(images+"/"+relative.split("/").at(-1),output+"/"+relative,fs.constants.COPYFILE_EXCL);
         else
            fs.writeFileSync(output+"/"+relative,value,{flag:"wx"});
      }
      fs.writeFileSync(output+"/console.txt",logs.join("\n")+"\n",{flag:"wx"});
      const b=JSON.parse(binding);
      fs.writeFileSync(output+"/../authority-fixture.json",JSON.stringify({
         bindingSha256:digest(binding),sourceSha256:digest(scriptBytes),
         parent:{pid:b.pid,creationFiletime:b.creationFiletime},
         child:{pid:124,creationFiletime:"134406942957140000"}
      }),{flag:"wx"});
      assert.equal(ended.sourceSha256,digest(scriptBytes));
      assert.equal(ended.caseIds.length,24);
      assert.equal(ended.processFailures,0);
      assert(!env.files.has(failure));
      assert.deepEqual(logs,["DSG_BKL046_BN_TERMINAL_V1 "+operation+" "+reservation+" "+
         digest(scriptBytes)+" "+digest(env.files.get(finish))]);
   } else {
      const fresh=vm.createContext(Object.fromEntries(Object.keys(ctx).map(key=>[key,ctx[key]])));
      const expected={"altered-binding":/BINDING_CHANGED/,"altered-matrix":/MATRIX_CHANGED/,
         "wrong-build":/BUILD_OR_EXISTING_WINDOWS/,"existing-window":/BUILD_OR_EXISTING_WINDOWS/,
         "existing-attempt":/ATTEMPT_ALREADY_PRESENT/,"save-failure":/Unable to save/}[mode];
      assert.throws(()=>vm.runInContext(script,fresh),expected);
      assert(!env.files.has(finish));
      assert.equal(logs.length,0);
      assert.equal(env.files.has(failure),mode!=="existing-attempt");
   }
   assert.equal(env.open.size,0);
   return {mode,casesInvoked:env.calls(),terminal:env.files.has(finish),
      failurePhase:env.files.has(failure) ? JSON.parse(env.files.get(failure)).phase : null};
}
const cases=["success","altered-binding","altered-matrix","wrong-build","existing-window","existing-attempt","save-failure"].map(exercise);
console.log(JSON.stringify({schema:"BKL046-BN-PJSR-entry-collation-v609",cases,
   renderedSourceSha256:digest(scriptBytes),runtime:"Node with PJSR API doubles",
   admissionRequested:false,pixInsightStarted:false,scientificClosures:0},null,2));
