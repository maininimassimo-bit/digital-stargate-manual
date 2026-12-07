"use strict";
const fs=require("node:fs");
const assert=require("node:assert/strict");
const vm=require("node:vm");
const path=require("node:path");
const target=process.argv[2];
const ctx=vm.createContext({});
const pins=JSON.parse(fs.readFileSync(path.join(target,"subject-pins.json"),"utf8"));
vm.runInContext(fs.readFileSync(path.join(target,"candidata-pjsr.js"),"utf8"),ctx);
let calls=0;
const runtime={openLocalPipe(){calls++;throw Error("UNEXPECTED_PIPE");},remainsIsolated(){return true;}};
const endpoint="\\\\.\\pipe\\BKL046-MARS-PIPE-"+"a".repeat(32);
const make=subjectSha256=>({scope:{subjectSha256},endpoint:"other",xspdEndpoint:endpoint});
for(const stale of [pins.legacyFixtureSha256,"0".repeat(64),undefined])
    assert.throws(()=>ctx.bindZtfPjsrEntry(make(stale),{}, {},runtime),{message:"ZTF_PJSR_ENTRY_SUBJECT"});
const real=ctx.bindZtfPjsrEntry(make(pins.subjectSha256),{}, {assertCurrentAdmission(){return false;}},runtime);
assert.throws(real,{message:"ZTF_PJSR_ENTRY_ADMISSION"});
assert.equal(calls,0);
process.stdout.write(JSON.stringify({refusedSubjectCases:3,validSubjectWithoutAdmissionRefused:true,pipeOpened:false})+"\n");
