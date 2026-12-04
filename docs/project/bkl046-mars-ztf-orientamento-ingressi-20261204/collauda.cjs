"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const crypto = require("node:crypto");
const {bindZtfViewOrientation} = require("./orienta.js");
const data = fs.readFileSync(process.argv[2]);
const fields = JSON.parse(data).fields;
const checks = [];

function fixture(reference, flip, offset, change) {
    const grid = new Map(), world = new Map();
    reference.sentinels.forEach(([x,y,v,a,d], i) => {
        const u = flip.includes("X") ? reference.width-1-x : x;
        const w = flip.includes("Y") ? reference.height-1-y : y;
        const sky = {x:a+(change === "wrongWcs" && i===0 ? 0.002 : 0),y:d};
        grid.set(u+","+w,change === "wrongValue" && i===0 ? v+.1 : v);
        world.set((u+offset)+","+(w+offset),sky);
        if (change === "ambiguousOffset") world.set(u+","+w,sky);
    });
    return {hasAstrometricSolution:change !== "withoutWcs",
        mainView:{image:{width:reference.width,height:reference.height,numberOfChannels:1,isReal:true,
            sample(x,y){return grid.get(x+","+y);}}},
        imageToCelestial(x,y){return world.get(x+","+y)||null;}
    };
}

for (const [field, reference] of Object.entries(fields)) {
    for (const transform of ["direct","flipX","flipY","flipXY"]) {
        for (const pixelCenterOffset of [0,0.5]) {
            const policy = {transform,pixelCenterOffset,maxArcsec:.05};
            const result = bindZtfViewOrientation(fixture(reference,transform,pixelCenterOffset),reference,policy);
            assert.equal(result.transform,transform);
            assert.equal(result.pixelCenterOffset,pixelCenterOffset);
            assert.equal(result.maxArcsec,0);
        }
    }
    const policy = {transform:"direct",pixelCenterOffset:.5,maxArcsec:.05};
    for (const change of ["wrongWcs","wrongValue","ambiguousOffset","withoutWcs"])
        assert.throws(() => bindZtfViewOrientation(fixture(reference,"direct",.5,change),reference,policy), /ZTF_VIEW_/);
    assert.throws(() => bindZtfViewOrientation(fixture(reference,"flipY",.5),reference,policy),/CONVENTION_DIFFERS/);
    checks.push({field,positiveConventions:8,negativeCases:5});
}
const hash = input => crypto.createHash("sha256").update(input).digest("hex");
process.stdout.write(JSON.stringify({
    schema:"BKL046_MARS_ZTF_ORIENTATION_FIXTURE_V1",
    referenceSha256:hash(data), probeSha256:hash(fs.readFileSync(require.resolve("./orienta.js"))), checks,
    fixtureToleranceArcsec:.05,pjsrSimulated:true,nativeExecutions:0,admissionRequested:false
}, null, 2)+"\n");