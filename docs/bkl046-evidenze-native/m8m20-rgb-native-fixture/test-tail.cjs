
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const root=process.argv[2];
const pin=b=>crypto.createHash('sha256').update(b).digest('hex');
const raw=fs.readFileSync(path.join(root,'fixture.json'));
assert.equal(pin(raw),'dbf391860818da9a2ff8d37aff814d3aa3c846865d9de22d554dda762f042d24');
const fixture=JSON.parse(raw);
let total=0;
let negative=0;
for(const row of fixture.expectedTiles){
  assert.match(row.member,/^frame-[0-9]{2}-(positive|fixedCorner)\.f32$/);
  const bytes=fs.readFileSync(path.join(root,row.member));
  assert.equal(bytes.length,64*64*4);
  assert.equal(pin(bytes),row.sha256);
  const samples=Float32Array.from({length:64*64},(_,i)=>bytes.readFloatLE(i*4));
  const result=traceCfaRgb(samples,64,64);
  assert.deepEqual(result,row.expected);
  total+=Object.keys(result).length;
  if(row.role==='fixedCorner') negative+=result.B.normalizationOnly;
}
assert.equal(total,18);
assert.equal(negative,0);
console.log(JSON.stringify({exactScalarChannelChecks:total,frozenTiles:fixture.expectedTiles.length,
  fixedCornersWithNovelBlueClipping:0,nativeExecuted:false}));

