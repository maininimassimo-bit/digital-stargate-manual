const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const browserType = require('playwright')[process.env.DSG_ENGINE || 'chromium'];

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
  const browser = await browserType.launch(process.env.DSG_BROWSER_CHANNEL ? { channel: process.env.DSG_BROWSER_CHANNEL } : {});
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
    // WebKit can issue an unconditional GET for no-cache. Still require a second request.
    const revalidated = requests.filter(r => r[0] === 'docs')[1]?.[1];
    if (browserType.name() === 'webkit') assert([200,304].includes(revalidated));
    else assert.equal(revalidated,304);
    assert.deepEqual(requests.filter(r => r[0] === 'docs'), [['docs', 200], ['docs', revalidated]]);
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
    assert.deepEqual(requests.filter(r => r[0] === 'docs').map(r => r[1]), [200,revalidated,200,200]);
    assert.deepEqual(requests.filter(r => r[0] === 'science').map(r => r[1]), [null,null,null]);
    // Exercise the real Search Center markup and scripts with an isolated three-page index.
    const origin = new URL(page.url()).origin;
    const center = await browser.newPage({viewport:{width:390,height:720}});
    const source = fs.readFileSync('docs/documentation/index.md','utf8');
    const markup = source.slice(source.indexOf('<div class="dsg-search-center"'),source.indexOf('<div class="dsg-documentation-note"'));
    const entries = Array.from({length:101},(_,i)=>({location:'operations/'+i+'/', title:'Manual '+String(i).padStart(3,'0'),text:'Guide'}));
    await center.route('**/*',route=>{
      const path = new URL(route.request().url()).pathname;
      if(path==='/')return route.fulfill({contentType:'text/html',body:'<!doctype html><meta charset="utf-8">'+markup+
        '<script src="/javascripts/dsg-search-service.js"></script><script src="/javascripts/dsg-search-center.js"></script>'});
      if(path==='/javascripts/dsg-search-center.js')return route.fulfill({path:'docs'+path,contentType:'application/javascript'});
      if(path==='/search/search_index.json')return route.fulfill({json:{docs:entries}});
      return new URL(route.request().url()).origin===origin ? route.continue() : route.abort();
    });
    await center.goto(origin+'/?q=section%3AOperations#enterprise-search-center');
    assert.equal(new URL(center.url()).searchParams.get('dsg_q'),'section:Operations');
    assert.equal(new URL(center.url()).searchParams.has('q'),false);
    const ids = ()=>center.evaluate(()=>window.DSGEnterpriseSearch.getResults().map(x=>x.id));
    const at = page => center.waitForFunction(page=>window.DSGEnterpriseSearch?.getState().page===page &&
      window.DSGEnterpriseSearch.getResults().length>0,page);
    await at(1);
    const all = await ids();
    await center.locator('[data-next]').last().press('Enter');
    await at(2);
    all.push(...await ids());
    assert.equal(new URL(center.url()).searchParams.get('page'),'2');
    assert(await center.evaluate(()=>document.activeElement.matches('article h2 a')));
    await center.reload();
    await at(2);
    assert.deepEqual(await ids(),all.slice(50));
    const item = center.locator('[data-search-detail-index="45"]');
    for (const key of ['Escape','Enter']) {
      await item.press('Enter');
      assert(await center.evaluate(()=>{
        const el=document.activeElement,box=el.getBoundingClientRect();
        return el.matches('[data-search-detail-title]') && box.top>=0 && box.bottom<=innerHeight;
      }));
      if(key==='Escape')await center.keyboard.press(key);
      else await center.locator('[data-search-detail-close]').press(key);
      assert(await item.evaluate(el=>document.activeElement===el));
    }
    await center.locator('[data-page]').first().selectOption('3');
    await center.locator('[data-go]').first().press('Enter');
    await at(3);
    all.push(...await ids());
    assert.deepEqual(all,entries.map(x=>'doc:'+x.location));
    assert(await center.locator('[data-next]').first().isDisabled());
    await center.locator('[data-prev]').first().press('Enter');
    await at(2);
    const during = await center.evaluate(()=>{
      const api=window.DSGEnterpriseSearch;
      window.files=[];
      const create=URL.createObjectURL.bind(URL);
      URL.createObjectURL=blob=>{window.files.push(blob);return create(blob);};
      document.addEventListener('click',event=>{if(event.target.download)event.preventDefault();},true);
      const query=document.querySelector('[data-search-query]');
      query.value='100';
      query.dispatchEvent(new Event('input',{bubbles:true}));
      api.exportJson();
      api.exportCsv();
      const state=api.getState();
      const actions=document.querySelectorAll('[data-search-export-json],[data-search-export-csv],[data-search-share]');
      return [window.files.length,state.query,state.page,[...actions].filter(x=>x.disabled).length,
        document.querySelector('[data-search-results]').getAttribute('aria-busy')];
    });
    assert.deepEqual(during,[0,'section:Operations',2,3,'true']);
    await center.waitForFunction(()=>window.DSGEnterpriseSearch.getState().page===1 && window.DSGEnterpriseSearch.getResults().length===1);
    assert.equal(new URL(center.url()).searchParams.has('page'),false);
    assert.equal(await center.locator('[data-page]').count(),0);
    const after = await center.evaluate(async()=>{
      const api=window.DSGEnterpriseSearch;
      document.querySelector('[data-search-export-json]').click();
      document.querySelector('[data-search-export-csv]').click();
      const data=JSON.parse(await window.files[0].text());
      const csv=await window.files[1].text();
      return [data.search.query,data.search.page,data.results.map(x=>x.id),csv.split('\n').length,
        csv.includes('Manual 100'),document.querySelector('[data-search-share]').disabled,
        document.querySelector('[data-search-results]').getAttribute('aria-busy')];
    });
    assert.deepEqual(after,['100',1,['doc:operations/100/'],2,true,false,'false']);
    console.log('PASS: pending changes block both exports and sharing, JSON and CSV match the new result');
    await center.close();
    console.log('PASS: 101 ordered results, keyboard pagination, shareable page, detail focus and filter reset');
    console.log('PASS: revalidation, changed index, forced reload, scientific requests, accents, scoring and result isolation');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => server.close());
