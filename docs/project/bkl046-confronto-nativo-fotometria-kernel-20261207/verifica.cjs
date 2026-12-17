"use strict";
const fs = require("node:fs");
const assert = require("node:assert/strict");
const measure = require("./fotometria.js");
const [input, reference, output] = process.argv.slice(2);
const visits = JSON.parse(fs.readFileSync(input));
const expected = new Map(Object.entries(JSON.parse(fs.readFileSync(reference))));
let samples = 0, endpoints = 0, worstMag = 0;
for (const visit of visits) {
    for (const star of visit.stars) {
        const key = [visit.field,visit.visit,star.id].join("/");
        const ref = expected.get(key);
        assert(ref, key);
        const record = measure(visit,star);
        assert.equal(record.status,"ok",key);
        for (const mode of ["empirical","gaussian"]) {
            const error = Math.abs(ref[mode] - record.magnitudes[mode]);
            assert(error <= 1e-8, key + "/" + mode + ": " + error);
            endpoints++;
            worstMag = Math.max(worstMag, error);
        }
        expected.delete(key);
        samples++;
    }
}
assert.equal(expected.size,0);
assert.equal(samples,616);
const visit = visits[0], star = visit.stars[0];
assert.throws(() => measure(visit,{...star,pixels:star.pixels.slice(1)}),/STAMP_SHAPE/);
assert.throws(() => measure({...visit, empirical:visit.empirical.map(x=>2*x)},star),/PSF_NORMALIZATION/);
const mask = star.mask.slice();
mask[0] |= 4;
assert.equal(measure(visit,{...star,mask}).status,"maskedOrNonfinite");
const pixels = star.pixels.slice();
pixels[0] = visit.saturation;
assert.equal(measure(visit,{...star,pixels}).status,"nearSaturation");
assert.equal(measure(visit,{...star,offset:[0,0],maskOffset:[0.1,0]}).status,"maskGridMismatch");
const report = {visits:visits.length,samples,endpoints,worstMag,casesRejected:5,
                nativeExecutions:0,pixInsightStarted:false};
fs.writeFileSync(output,JSON.stringify(report,null,2)+"\n",{flag:"wx"});
process.stdout.write(JSON.stringify(report)+"\n");
