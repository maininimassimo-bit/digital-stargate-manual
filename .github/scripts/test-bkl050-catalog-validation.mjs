import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const source = readFileSync('docs/javascripts/scientific-data-engine.js','utf8');
const catalog = JSON.parse(readFileSync('docs/data/scientific-session-catalog.json','utf8'));
const first = catalog.sessions[0];
const malformed = Buffer.from(JSON.stringify({...catalog,sessions:[{...first,target:'~'}]}));
malformed[malformed.indexOf('"~"')+1] = 255;

for (const [label,invalid] of Object.entries({
  'malformed UTF-8': malformed,
  'missing sessions': {...catalog,sessions:undefined},
  'invalid profile': {...catalog,catalogStatus:'UNKNOWN'},
  'duplicate identity': {...catalog,sessions:[first,{...first,target:'conflict'}]},
  'missing identity': {...catalog,sessions:[{}]},
  'invalid date': {...catalog,sessions:[{...first,sessionId:'2026-02-29_2026-03-01',observationDate:'2026-02-29'}]},
  'inverted interval': {...catalog,sessions:[{...first,sessionId:'2026-03-02_2026-03-01',observationDate:'2026-03-02'}]},
  'wrong observation': {...catalog,sessions:[{...first,observationDate:'2000-01-01'}]}
})) {
  test(label+' fails before indexing and allows recovery', async () => {
    const window = {};
    let body = Buffer.isBuffer(invalid) ? invalid : JSON.stringify(invalid);
    runInNewContext(source,{window,document:{},TextDecoder,fetch:async()=>new Response(body)});
    const engine = window.DSGScientificDataEngine;
    await assert.rejects(engine.loadCatalog('catalog'));
    assert.equal(engine.getStatus('catalog').state,'error');
    assert.equal(engine.getMetrics().indexBuilds,0);
    body = JSON.stringify(catalog);
    assert.equal((await engine.getSessions('catalog')).length,catalog.sessions.length);
    assert.equal(engine.getStatus('catalog').state,'ready');
    assert.equal(engine.getMetrics().indexBuilds,1);
  });
}
