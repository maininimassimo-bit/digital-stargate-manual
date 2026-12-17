"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const c=require("node:crypto");
const path=require("node:path");
const {loadHandoff}=require("./handoff.cjs");
const root=process.argv[2];
const binding={reservation:"17d2152d-42ec-4628-a4e9-2a0c4b563cda",pid:71,
    creationFiletime:"134398481352154997",bindingSha256:"b".repeat(64),descriptorSha256:"c".repeat(64)};
const body={schema:"BKL046_DRIZZLE_LAYOUT_HELPER_HANDOFF_V1",scope:"CANONICAL_LAYOUT_ONLY",
    context:{binding:{...binding,peerPid:71,helperPid:72}},binding,output:path.join(root,"output"),
    notBeforeMs:500,expiresMs:3000};
const leaf=path.join(root,"handoff.json");
function publish(value){
    const raw=Buffer.from(JSON.stringify(value));
    fs.writeFileSync(leaf,raw);
    return {file:leaf,sha256:c.createHash("sha256").update(raw).digest("hex")};
}
const claim=publish(body);
assert.equal(loadHandoff(claim,root,{ppid:71,pid:72},1000).scope,"CANONICAL_LAYOUT_ONLY");
assert.throws(()=>loadHandoff(claim,root,{ppid:71,pid:73},1000),/own helper/);
assert.throws(()=>loadHandoff(claim,root,{ppid:71,pid:72},3000),/time window/);
const isolated=publish({...body,scope:"ISOLATED_LAYOUT_ONLY"});
assert.throws(()=>loadHandoff(isolated,root,{ppid:71,pid:72},1000),/limited scope/);
