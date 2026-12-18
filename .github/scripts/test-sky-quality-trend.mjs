import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
import {skyPoints,skyChart,skyHitRegions} from '../../docs/javascripts/sky-quality-trend.mjs';
const data=JSON.parse(fs.readFileSync('docs/data/session-comparison-projection.json','utf8'));
test('overlapping SQM targets retain coverage and assign each sample to its nearest night',()=>{
  const coords=[[0,0],[0,10],[9,4],[12,-5],[22,9],[60,0]];
  const regions=skyHitRegions(coords);
  assert.equal(regions.at(-1),null);
  const inside=(poly,x,y)=>!poly||poly.every(([a,b],k)=>{
    const [c,d]=poly[(k+1)%poly.length];
    return (c-a)*(y-b)-(d-b)*(x-a)>=-1e-8;
  });
  for(let x=-13;x<=73;x++)for(let y=-18;y<=23;y++){
    const distances=coords.map(([a,b])=>(x-a)**2+(y-b)**2);
    const nearest=Math.min(...distances);
    distances.forEach((v,i)=>{
      if(v<=169)assert.equal(inside(regions[i],x,y),v===nearest);
    });
  }
});
test('coincident SQM observations keep separate table destinations',()=>{
  const a=data.includedSessions[0];
  const b={...a,sessionId:a.sessionId+'-repeat'};
  const html=skyChart({...data,includedSessions:[a,b]});
  assert.equal((html.match(/data-sky-session/g)||[]).length,2);
  assert(html.includes('sessionId='+encodeURIComponent(b.sessionId)));
  assert(!html.includes('NaN'));
});
test('SQM values and chronology come unchanged from projection',()=>{const p=skyPoints(data);assert.equal(p.length,data.includedSessions.length);for(const s of p)assert.equal(s.value,data.includedSessions.find(x=>x.sessionId===s.sessionId).value);assert(p.every((s,i)=>!i||s.time>=p[i-1].time));});
test('future import appears; missing values and incompatible units fail closed',()=>{const d=structuredClone(data);d.includedSessions.push({...d.includedSessions[0],sessionId:'2099-01-01_2099-01-02',value:21});assert(skyChart(d).includes('2099-01-01'));d.includedSessions[0].value=null;assert.throws(()=>skyChart(d));assert.throws(()=>skyChart({...data,unit:'score'}));});
test('empty and singleton series render without invented continuity',()=>{assert(!skyChart({...data,includedSessions:[]}).includes('<svg'));const s=skyChart({...data,includedSessions:[data.includedSessions[0]]});assert(!s.includes('NaN'));assert.equal((s.match(/data-sky-point/g)||[]).length,1);});
