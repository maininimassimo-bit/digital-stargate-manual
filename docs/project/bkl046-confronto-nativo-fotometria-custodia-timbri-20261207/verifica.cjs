"use strict";
const fs = require("node:fs");
const {createHash} = require("node:crypto");
const assert = require("node:assert/strict");
const {photometryStampPreimage,bindPhotometryStampAuthority} = require("./custodia.js");
const measure = require("./fotometria.js");
const [input, original, reportPath, pinsPath] = process.argv.slice(2);
const visits = JSON.parse(fs.readFileSync(input));
const frozen = JSON.parse(fs.readFileSync(original));
const hash = data => createHash("sha256").update(data,"utf8").digest("hex");
const roles = ["science","mask"], scope = {
    operation:"BKL046_NATIVE_PHOTOMETRY_COMPARISON",
    reservation:"00000000-0000-4000-8000-000000000001",
    request:"0123456789abcdef0123456789abcdef"
};
const fixture = new Map(frozen.flatMap(v => v.stars.map(s => [[v.field,v.visit,s.id].join("/"),s])));
function originals(plan, star) {
    return fixture.get([plan.field,plan.visit,star.id].join("/"));
}
const receipts = [], pins = [];
const custody = (_,role,window,spec) => window.role === role && window.sha256 === spec.sha256;
const fakeWindow = (plan,role) => ({role,sha256:plan.images[role].sha256});
function start(plan, authority) {
    for (const role of roles) authority.checkInput(plan.field,plan.visit,role,fakeWindow(plan,role),plan.images[role]);
}
for (const plan of visits) {
    const table = {schema:"BKL046_PHOTOMETRY_STAMP_PINS_V1",field:plan.field,visit:plan.visit,entries:[]};
    for (const star of plan.stars) {
        const fixture = originals(plan,star);
        for (const role of roles) {
            const values = role === "science" ? fixture.pixels : fixture.mask;
            table.entries.push([star.id,role,hash(photometryStampPreimage(plan,star.id,role,values))]);
        }
    }
    const scoped = {...scope,tableSha256:hash(JSON.stringify(table))};
    const authority = bindPhotometryStampAuthority(plan,table,scoped,() => true,custody,hash);
    start(plan,authority);
    const records = [];
    for (const star of plan.stars) {
        const ref = originals(plan,star);
        authority.checkStamp(plan.field,plan.visit,star.id,"science",ref.pixels);
        authority.checkStamp(plan.field,plan.visit,star.id,"mask",ref.mask);
        records.push({id:star.id,...measure(plan,ref)});
    }
    receipts.push(authority.finish(records));
    assert.throws(() => authority.finish(records),/STAMP_SCOPE_LOST/);
    pins.push({tableSha256:scoped.tableSha256,table});
}

const plan = visits[0], {table,tableSha256} = pins[0], star = plan.stars[0];
const visitScope = {...scope,tableSha256};
const pixels = originals(plan,star).pixels;
const create = (live=()=>true) => bindPhotometryStampAuthority(plan,table,visitScope,live,custody,hash);
assert.throws(() => bindPhotometryStampAuthority(plan,{...table,entries:table.entries.toReversed()},visitScope,
    ()=>true,custody,hash),/STAMP_TABLE_PIN/);
const partial = create();
start(plan,partial);
assert.throws(() => partial.finish([]),/STAMP_READBACK_INCOMPLETE/);
const wrongVisit = create();
start(plan,wrongVisit);
assert.throws(() => wrongVisit.checkStamp(plan.field,"other",star.id,"science",pixels),/STAMP_VISIT/);
const altered = create();
start(plan,altered);
assert.throws(() => altered.checkStamp(plan.field,plan.visit,star.id,"science",[pixels[0]+1,...pixels.slice(1)]),/STAMP_DIGEST/);
assert.throws(() => altered.checkStamp(plan.field,plan.visit,star.id,"science",pixels),/STAMP_SCOPE_LOST/);
const order = create();
start(plan,order);
assert.throws(() => order.checkStamp(plan.field,plan.visit,star.id,"mask",originals(plan,star).mask),/STAMP_ORDER/);
let live = true;
const expired = create(() => live);
start(plan,expired);
live = false;
assert.throws(() => expired.checkStamp(plan.field,plan.visit,star.id,"science",pixels),/STAMP_SCOPE_LOST/);
const wrongDigest = create();
assert.throws(() => wrongDigest.checkInput(plan.field,plan.visit,"science",{role:"science",sha256:"other"},
    plan.images.science),/STAMP_INPUT_CUSTODY/);

const count = receipts.reduce((sum,row) => sum + row.verifiedStamps,0);
assert.equal(count,1232);
const report = {visits:visits.length,verifiedStamps:count,casesRejected:9,nativeExecutions:0,pixInsightStarted:false};
for (const [file,record] of [[reportPath,report],[pinsPath,pins]]) {
    fs.writeFileSync(file,JSON.stringify(record,null,2)+"\n",{flag:"wx"});
}
process.stdout.write(JSON.stringify(report)+"\n");
