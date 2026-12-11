"use strict";
const fs = require("node:fs");
const assert = require("node:assert/strict");
const make = require("./codifica-fits.js");
const [report, input, output] = process.argv.slice(2);
const header = JSON.parse(fs.readFileSync(report));
const visits = JSON.parse(fs.readFileSync(input));
let values = 0;
for (const visit of visits) {
    const decoder = make(header.visits[visit.field+"/"+visit.visit]);
    for (const star of visit.stars) {
        star.pixels.forEach(value => {
            assert.equal(decoder.science(value), value);
            values++;
        });
        star.mask.forEach(value => {
            assert.equal(decoder.mask((value << 16) >> 16), value);
            values++;
        });
    }
}
const spec = Object.values(header.visits)[0], decoder = make(spec);
assert.equal(decoder.mask(-32768), 0x8000);
assert.equal(decoder.mask(-1), 0xFFFF);
assert.throws(() => make({...spec,mskimg:{...spec.mskimg,bzero:32768}}),/FITS_ENCODING/);
for (const value of [0.5,-32769,32768,NaN]) {
    assert.throws(() => decoder.mask(value),/MASK_SIGNED_16/);
}
assert.throws(() => decoder.science(0.1),/SCIENCE_DN/);
assert.throws(() => decoder.science(Infinity),/SCIENCE_DN/);
assert.equal(values,99792);
const result = {visits:visits.length,exactValues:values,highBitCases:2,negativeCases:7,nativeImportVerified:false};
fs.writeFileSync(output,JSON.stringify(result,null,2)+"\n",{flag:"wx"});
process.stdout.write(JSON.stringify(result)+"\n");
