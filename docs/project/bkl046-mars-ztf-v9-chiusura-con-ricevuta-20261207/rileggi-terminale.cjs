"use strict";

const fs=require("node:fs");
const {bindTerminalReader}=require("./lettore.cjs");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
const read=bindTerminalReader(()=>input.transcript,{
    ...input.configuration,assertCurrent:()=>true
});
process.stdout.write(JSON.stringify(read()));
