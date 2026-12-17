"use strict";
const fs = require("node:fs");
const assert = require("node:assert/strict");
const run = require("./raster.js");
const measure = require("./fotometria.js");
const [input, original, output] = process.argv.slice(2);
const visits = JSON.parse(fs.readFileSync(input));
const expected = new Map(JSON.parse(fs.readFileSync(original)).flatMap(visit =>
    visit.stars.map(star => [[visit.field, visit.visit, star.id].join("/"), star])));
const roles = ["science","mask"];
const key = (v, s) => [v.field,v.visit,s.id].join("/");
let compared = 0, rasterReads = 0;
function windows(plan, policy, alter=false) {
    return Object.fromEntries(roles.map(role => {
        const spec = plan.images[role];
        const raster = new Map();
        for (const s of plan.stars) {
            const [cx,cy] = s[role + "Center"];
            const star = expected.get(key(plan,s));
            const input = role === "science" ? star.pixels : star.mask;
            for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
                const px = cx+dx, py = cy+dy, value = input[(dy+4)*9+dx+4];
                const flipX = ["flipX","flipXY"].includes(policy[role]);
                const flipY = ["flipY","flipXY"].includes(policy[role]);
                const addr = [flipX ? spec.width-1-px : px, flipY ? spec.height-1-py : py].join("/");
                if (raster.has(addr)) assert.equal(raster.get(addr),value,"overlapping FITS pixels diverge");
                raster.set(addr,value);
            }
        }
        let count = 0;
        return [role,{field:plan.field,visit:plan.visit,role,sha256:spec.sha256, mainView:{image:{
            width:spec.width,height:spec.height,numberOfChannels:1,
            sample(x,y,c) {
                assert.equal(c,0);
                assert(raster.has(x+"/"+y),"unexpected raster coordinate");
                rasterReads++;
                const value = raster.get(x+"/"+y);
                return alter && role === "science" && ++count === 1 ? value + 1 : value;
            }
        }}}];
    }));
}
const authority = {
    checkInput(field,visit,role,view,spec) {
        return view.field === field && view.visit === visit && view.role === role
            && view.sha256 === spec.sha256;
    },
    checkStamp(field,visit,id,role,values) {
        const star = expected.get([field,visit,id].join("/"));
        const target = role === "science" ? star.pixels : star.mask;
        return values.every((value,i) => value === target[i]);
    }
};
for (const policy of [{science:"direct",mask:"direct"},{science:"flipY",mask:"flipX"},
                       {science:"flipXY",mask:"flipY"}]) {
    for (const plan of visits) {
        const rows = run(plan,windows(plan,policy),policy,authority,measure);
        for (const row of rows) {
            const expectedStar = expected.get(key(plan,row));
            assert.deepEqual(row,{id:row.id,...measure(plan,expectedStar)});
            compared++;
        }
    }
}
const plan = visits[0], policy = {science:"direct",mask:"direct"};
const bad = windows(plan,policy);
bad.mask.visit = "other";
assert.throws(() => run(plan,bad,policy,authority,measure), /INPUT_CUSTODY/);
assert.throws(() => run(plan,windows(plan,policy,true),policy,authority,measure), /STAMP_READBACK/);
const shape = windows(plan,policy);
shape.mask.mainView.image.numberOfChannels = 3;
assert.throws(() => run(plan,shape,policy,authority,measure), /RASTER_GEOMETRY/);
const stars = plan.stars.map((row,i) => i ? row : {...row,scienceCenter:[1,1]});
assert.throws(() => run({...plan,stars},windows(plan,policy),policy,authority,measure), /STAMP_OUTSIDE/);
assert.throws(() => run(plan,windows(plan,policy),{...policy,mask:"unsupported"},authority,measure), /RASTER_CONVENTION/);
assert.equal(compared,3*616);
const report = {visits:visits.length,orientations:3,compared,rasterReads,casesRejected:5,
                nativeExecutions:0,pixInsightStarted:false};
fs.writeFileSync(output,JSON.stringify(report,null,2)+"\n",{flag:"wx"});
process.stdout.write(JSON.stringify(report)+"\n");
