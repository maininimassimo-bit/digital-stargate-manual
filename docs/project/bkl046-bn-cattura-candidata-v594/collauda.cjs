"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {collect,pjsrRuntime} = require("./cattura.js");

const matrixFile = process.argv[2];
const destination = process.argv[3];
const raw = fs.readFileSync(matrixFile);
const digest = crypto.createHash("sha256").update(raw).digest("hex");
const matrix = JSON.parse(raw);

function setup({strict = true, failureAt = -1, saveFailureAt = -1, build = 1719} = {}) {
   const files = new Map();
   const open = new Set();
   let calls = 0, saves = 0;
   global.CoreApplication = {versionBuild:build};
   global.File = {
      directoryExists: p => p === "O:/test-bn",
      exists: p => files.has(p),
      writeTextFile(p,s) {
         assert(!files.has(p));
         files.set(p,s);
      }
   };
   global.ImageWindow = class Window {
      constructor(w,h,n,bits,float,color,id) {
         this.bitsPerSample = bits;
         this.isFloatSample = float;
         this.isNull = false;
         this.pixels = Array.from({length:n},() => Array(w*h).fill(0));
         this.mainView = {
            id,
            image:{width:w,height:h,numberOfChannels:n,
               sample:(x,y,c) => this.pixels[c][y*w+x],
               setSample:(v,x,y,c) => {this.pixels[c][y*w+x] = bits === 32 ? Math.fround(v) : v;}
            },
            beginProcess:() => assert(open.has(this)),
            endProcess:() => assert(open.has(this)),
            owner:this
         };
         open.add(this);
      }
      saveAs(p) {
         if (saves++ === saveFailureAt)
            return false;
         assert(!files.has(p));
         files.set(p,{bits:this.bitsPerSample, pixels:structuredClone(this.pixels)});
         return true;
      }
      static open(p) {
         const f = files.get(p);
         const win = new Window(8,8,f.pixels.length,f.bits,true,true,"reopened");
         win.pixels = structuredClone(f.pixels);
         return [win];
      }
      forceClose() {
         assert(open.delete(this));
         this.isNull = true;
      }
   };
   global.BackgroundNeutralization = class {
      executeOn(view) {
         if (calls++ === failureAt)
            return false;
         const ref = [...open].find(w => w.mainView.id === this.backgroundReferenceViewId);
         assert(ref && ref !== view.owner);
         const v = ref.pixels.map(plane => plane[0]);
         for (let c = 0; c < 3; ++c) {
            const value = v[v.length === 1 ? 0 : c];
            const selected = this.backgroundLow < value &&
               (strict ? value < this.backgroundHigh : value <= this.backgroundHigh);
            const convert = view.owner.bitsPerSample === 32 ? Math.fround : x => x;
            view.owner.pixels[c] = view.owner.pixels[c].map(x =>
               convert(x + Math.fround(this.targetBackground) - (selected ? value : 0)));
         }
         return true;
      }
   };
   const runtime = pjsrRuntime("O:/test-bn");
   const mock = {...runtime, kind:"fixture"};
   return {mock,files,open,calls:() => calls,saves:() => saves};
}

for (const strict of [true,false]) {
   const m = setup({strict});
   const result = collect(matrix,m.mock,digest);
   assert.equal(m.open.size,0);
   assert.equal(m.calls(),24);
   assert.equal(m.saves(),24);
   assert.equal(m.files.size,48);
   for (const row of result.rows)
      assert.deepEqual(JSON.parse(m.files.get("O:/test-bn/" + row.id + ".json")),row);
   fs.writeFileSync(path.join(destination,strict ? "strict.json" : "inclusive.json"),JSON.stringify(result),{flag:"wx"});
}

const failure = setup({failureAt:3});
const observed = collect(matrix,failure.mock,digest);
assert.equal(observed.rows[3].processReturned,false);
assert.equal(observed.rows[3].errorClass,"PROCESS_RETURNED_FALSE");
assert.equal(failure.calls(),24);
assert.equal(failure.saves(),23);
assert.equal(failure.open.size,0);
fs.writeFileSync(path.join(destination,"failure.json"),JSON.stringify(observed),{flag:"wx"});

const disk = setup({saveFailureAt:3});
assert.throws(() => collect(matrix,disk.mock,digest),/Unable to save/);
assert.equal(disk.calls(),4);
assert.equal(disk.open.size,0);
assert.equal(disk.files.size,6);

const wrongBuild = setup({build:1706});
assert.throws(() => collect(matrix,wrongBuild.mock,digest),/versionBuild/);
assert.equal(wrongBuild.calls(),0);
const before = setup();
assert.throws(() => collect(matrix,before.mock,"0".repeat(64)),/pin differs/);
const duplicate = structuredClone(matrix);
duplicate.cases[23] = duplicate.cases[0];
assert.throws(() => collect(duplicate,before.mock,digest),/duplicate/);
assert.equal(before.calls(),0);
assert.equal(before.open.size,0);
assert.equal(before.files.size,0);

console.log(JSON.stringify({syntheticOnly:true,casesPerFixture:24,readbackFilesPerCompleteRun:48,
   failedProcessRetained:true,saveFailureStoppedAtCase:4,preflightRejected:["build","pin","duplicate"],
   allOwnedFixturesClosed:true,nativeCalls:0,scientificClosures:0}));
