"use strict";
const vm=require("node:vm"), c=require("node:crypto"), fs=require("node:fs"), path=require("node:path");
const assert=require("node:assert/strict");
const folder=process.argv[2], calls=[];
const receipt={reservation:"17d2152d-42ec-4628-a4e9-2a0c4b563cda",descriptorSha256:"a".repeat(64),bindingSha256:"b".repeat(64)};
const digest=value=>c.createHash("sha256").update(value).digest("hex");
const api={
    File:{exists:fs.existsSync,readFile:fs.readFileSync,writeTextFile(file,raw){calls.push(path.basename(file));
        fs.writeFileSync(file,raw,{flag:"wx"});}},
    ByteArray:{stringToUTF8:value=>Buffer.from(value)},
    console:{writeln(){calls.push("console");},flush(){calls.push("flush");}},
    runDrizzlePipeLayoutSmoke:()=>receipt,
};
const realm=vm.createContext(api);
vm.runInContext(fs.readFileSync(path.join(__dirname,"publish.js"),"utf8"),realm);
realm.publishDrizzleLayoutReceipt({helper:{handoff:folder.replaceAll("\\","/")+"/handoff.json"},context:{}},
    {verifyPrerequisites:()=>true,verifyProcess:()=>true,hash:digest});
assert.deepEqual(calls,["terminal.json","console","flush","terminal-ready.json"]);
