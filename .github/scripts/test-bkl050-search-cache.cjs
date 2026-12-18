const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const { chromium } = require('playwright');

const service = fs.readFileSync('docs/javascripts/dsg-search-service.js');
const requests = [];
let version = 1;
const server = http.createServer((req, res) => {
  const send = (type, value) => {
    res.setHeader('Content-Type', type);
    res.end(value);
  };
  if (req.url === '/') {
    res.setHeader('Content-Security-Policy', "default-src 'self'");
    return send('text/html', '<!doctype html><meta charset="utf-8"><script src="/javascripts/dsg-search-service.js"></script>');
  }
  if (req.url === '/javascripts/dsg-search-service.js') return send('application/javascript', service);
  if (req.url === '/data/scientific-observation-index.json') {
    requests.push(['science', req.headers['if-none-match'] || null]);
    res.setHeader('Cache-Control', 'max-age=600');
    res.setHeader('ETag', '"science"');
    return send('application/json', JSON.stringify({ searchDocuments: [{
      searchDocumentId:'one', title:'M27', sourceUrl:'science/', keywords:['Open Cluster'],
      normalizedText:'scientific', facetValues:{target:['M27'],year:['2026']}
    }] }));
  }
  if (req.url === '/search/search_index.json') {
    const tag = '"docs-' + version + '"';
    res.setHeader('ETag', tag);
    res.setHeader('Cache-Control', 'max-age=600');
    if (req.headers['if-none-match'] === tag) {
      requests.push(['docs', 304]);
      res.writeHead(304);
      return res.end();
    }
    requests.push(['docs', 200]);
    return send('application/json', JSON.stringify({ docs: [{
      location:'roadmap/', title:'Città &amp; stelle', text:version === 1 ? '<p>Osservatorio</p>' : 'Telescopio'
    }, ...[
      'operations/runbook/', 'developer/guide/', 'architecture/validation/test/',
      'architecture/ADR-001-example/', 'architecture/packages/example/', 'architecture/assessments/test/',
      'chapters/01-intro/', 'chapters/16-example/', 'appendices/example/', '/operations/absolute/',
      'otheroperations/example/'
    ].map(location => ({location, title:'Example', text:'Example'}))] }));
  }
  res.writeHead(404);
  res.end();
});

(async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const browser = await chromium.launch(process.env.DSG_BROWSER_CHANNEL ? { channel: process.env.DSG_BROWSER_CHANNEL } : {});
  try {
    const page = await browser.newPage();
    await page.goto('http://127.0.0.1:' + server.address().port + '/');
    // Simulate the native index read without disabling the HTTP cache via Playwright routing.
    await page.evaluate(() => new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('GET', '/search/search_index.json');
      xhr.onload = () => resolve(xhr.status);
      xhr.onerror = reject;
      xhr.send();
    }));
    const search = q => page.evaluate(q => window.DSGSearchService.search(q), q);
    const docs = await search('citta');
    assert.equal(docs[0].title, 'Città & stelle');
    assert.deepEqual(docs[0].keywords, ['citta', 'stelle', 'osservatorio', 'roadmap']);
    assert.equal(docs[0].score, 59);
    assert.deepEqual(requests.filter(r => r[0] === 'docs'), [['docs', 200], ['docs', 304]]);
    await page.evaluate(async () => (await window.DSGSearchService.search('citta'))[0].keywords.push('mutated'));
    assert.deepEqual(await search('citta'), docs);
    assert.equal((await search('target:M27'))[0].keywords[0], 'open cluster');
    assert.equal((await search('osservatorio')).length, 1);
    for (const [section,count] of Object.entries({
      Operations:2, Developer:1, Validation:1, ADR:1, 'Architecture Package':1,
      Assessment:1, 'Manuale tecnico':1, SOP:1, 'Allegato tecnico':1, Documentazione:1
    })) {
      const results = await search('type:documentation section:"' + section + '"');
      assert.equal(results.length,count,section);
      assert(results.every(item => item.section === section));
    }
    version++;
    await page.evaluate(() => window.DSGSearchService.clear());
    assert.equal((await search('osservatorio')).length, 0);
    assert.equal((await search('telescopio')).length, 1);
    await page.evaluate(() => window.DSGSearchService.load({force:true}));
    assert.deepEqual(requests.filter(r => r[0] === 'docs').map(r => r[1]), [200,304,200,200]);
    assert.deepEqual(requests.filter(r => r[0] === 'science').map(r => r[1]), [null,null,null]);
    console.log('PASS: revalidation, changed index, forced reload, scientific requests, accents, scoring and result isolation');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => server.close());
