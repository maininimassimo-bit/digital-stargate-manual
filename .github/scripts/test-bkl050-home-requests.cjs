'use strict';
const assert = require('node:assert/strict');
const {EventEmitter} = require('node:events');
const page = new EventEmitter();
const base = 'https://example.test/portal/';
const stop = require('./bkl050-home-requests.cjs')(page, base);
const req = url => ({url: () => url, failure: () => ({errorText: url})});
const a = req(base + 'data/roadmap.json?private=1');
const b = req(base + 'javascripts/homepage-effects.js?v=private');
for (const r of [a, b, req(base+'private'), req('https://other.test/portal/data/roadmap.json')])
  page.emit('request', r);
page.emit('response', {request: () => a, status: () => 503});
page.emit('requestfailed', b);
const path = base + 'data/realtime/latest-observation.json';
const x = req(path), y = req(path), z = req(path);
x.failure = () => ({errorText:'net::ERR_ABORTED'});
for (const r of [x,y,z]) page.emit('request', r);
for (const r of [y,x]) page.emit('response', {request:()=>r, status:()=>200});
page.emit('requestfailed', x);
page.emit('requestfinished', y);
const report = stop();
page.emit('request', a);
assert.equal(page.eventNames().length, 0);
assert.equal(Object.keys(report).length, 5);
assert.deepEqual(report['data/roadmap.json'], {requests:1, responses:1, failed:0, status:503, transfers:[{status:503,phase:'headers'}]});
assert.deepEqual(report['javascripts/homepage-effects.js'], {requests:1, responses:0, failed:1, status:null, transfers:[{status:null,phase:'failed_before_headers',reason:'unclassified'}]});
assert.equal(report['data/home-session-summary.json'].requests, 0);
assert.deepEqual(report['data/realtime/latest-observation.json'].transfers, [
  {status:200,phase:'failed_after_headers',reason:'net::ERR_ABORTED'},
  {status:200,phase:'finished'},
  {status:null,phase:'requested'}
]);
assert.doesNotMatch(JSON.stringify(report), /private|example|other/);
console.log('PASS home request counters, origin filter, redaction and cleanup');
