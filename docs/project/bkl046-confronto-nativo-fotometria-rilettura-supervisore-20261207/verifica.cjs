"use strict";

const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const {verifyPhotometryReadback,publishReplicaReadback} = require("./rileggi.cjs");
const [geometry,tablesPath,referencePath,raw,dir,resultPath] = process.argv.slice(2);
const read = file => JSON.parse(fs.readFileSync(file,"utf8"));
const plans = read(geometry), tables = read(tablesPath), reference = read(referencePath), outputs = read(raw);
const scope = {operation:"BKL046_NATIVE_PHOTOMETRY_COMPARISON",
    reservation:outputs[0].receipt.reservation,request:outputs[0].receipt.request};
const check = (entries=outputs, runScope=scope, live=()=>true) =>
    verifyPhotometryReadback(plans,tables,reference,runScope,entries,live);
function first(mutate) {
    const changed = structuredClone(outputs[0]);
    mutate(changed);
    return [changed,...outputs.slice(1)];
}
function rehash(out) {
    const r=out.receipt;
    const source=["BKL046_PHOTOMETRY_READBACK_V1",scope.operation,r.reservation,r.request,r.field,
                  r.visit,r.tableSha256,out.records];
    r.resultSha256=createHash("sha256").update(JSON.stringify(source)).digest("hex");
}
assert.throws(() => check(outputs.slice(1)),/READBACK_VISIT_ROSTER/);
assert.throws(() => check([outputs[1],outputs[0],...outputs.slice(2)]),/READBACK_BINDING/);
assert.throws(() => check(first(out => out.receipt.request="a".repeat(32))),/READBACK_BINDING/);
assert.throws(() => check(first(out => out.records[0].magnitudes.empirical += 0.1)),/READBACK_DIGEST/);
assert.throws(() => check(first(out => {
    out.records[0].magnitudes.empirical += 0.08;
    out.records[0].fluxes.empirical *= 10**(-0.08/2.5);
    rehash(out);
})),/READBACK_NUMERIC_REPLAY/);
assert.throws(() => check(first(out => {out.records[0].fluxes.gaussian *= 2; rehash(out); })),/READBACK_FLUX_RELATION/);
assert.throws(() => check(first(out => {out.records[0].id="unknown"; rehash(out); })),/READBACK_STAR_ROSTER/);
let calls=0;
assert.throws(() => check(outputs,scope,()=>++calls < 3),/READBACK_SCOPE_LOST/);
const verified = check();
const capsule = publishReplicaReadback(dir,verified);
assert.throws(() => publishReplicaReadback(dir,verified),{code:"EEXIST"});
assert.deepEqual(fs.readdirSync(dir),["readback.json"]);
assert.equal(createHash("sha256").update(fs.readFileSync(path.join(dir,capsule.name))).digest("hex"),capsule.sha256);
const report = {visits:verified.accepted.length,endpoints:verified.endpoints,maximum:verified.worstMagnitudeDelta,
                rejected:9,replicaReadback:capsule,nativeExecutionVerified:false};
fs.writeFileSync(resultPath,JSON.stringify(report,null,2)+"\n",{flag:"wx"});
process.stdout.write(JSON.stringify(report)+"\n");
