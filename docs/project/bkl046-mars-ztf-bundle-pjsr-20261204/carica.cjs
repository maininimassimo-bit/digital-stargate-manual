"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const path=require("node:path");
const crypto=require("node:crypto");
const raw=fs.readFileSync(path.join(__dirname,"bundle-pjsr.js"),"utf8");
const ctx=vm.createContext({});
for(const name of ["File","ImageWindow","SpectrophotometricFluxCalibration","MultiscaleGradientCorrection","Gaia"]) {
    Object.defineProperty(ctx,name,{get(){throw new Error("NATIVE_API_TOUCH_AT_LOAD:"+name);}});
}
vm.runInContext(raw,ctx,{filename:"bundle-pjsr.js"});
const lib=ctx.MarsZtfComponents;
assert.equal(Object.isFrozen(lib),true);
assert.equal(Object.keys(lib).length,9);
assert.ok(Object.values(lib).every(value=>typeof value==="function"));
const inside=require("./bundle-pjsr.js");
assert.deepEqual(Object.keys(inside),Object.keys(lib));
let opened=0;
globalThis.File=class {
    openForReadWrite(name){opened++;assert.equal(name,"\\\\.\\pipe\\BKL046-MARS-PIPE-"+"a".repeat(32));}
    close(){}
};
assert.throws(()=>inside.openLocalPipe("other"),/ZTF_PIPE_SCOPE/);
const pipe=inside.openLocalPipe("\\\\.\\pipe\\BKL046-MARS-PIPE-"+"a".repeat(32));
pipe.close();
assert.equal(opened,1);
console.log(JSON.stringify({nativeApiAccessAtLoad:false,wrongPipeRejected:true,functions:Object.keys(inside).length}));