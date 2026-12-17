const assert = require('node:assert/strict');
const fs = require('node:fs');
const { execFileSync } = require('node:child_process');
const { chromium } = require('playwright');

const base = process.env.DSG_TEST_BASE_URL;
assert(/^http:\/\/127\.0\.0\.1:\d+\/$/.test(base), 'Use a local loopback build');
const file = 'docs/javascripts/dsg-search-service.js';
const revision = '4d3999c1094ca9c67d9440a49c8f2a50cc3fc291';
const variants = {
  base: execFileSync('git', ['show', revision + ':' + file]),
  candidate: fs.readFileSync(file)
};

async function collect(page, variant) {
  await page.route('**/*', route => route.request().url().startsWith(base) ? route.continue() : route.abort());
  let served = 0;
  await page.route(base + 'javascripts/dsg-search-service.js', route => {
    served++;
    return route.fulfill({ contentType: 'application/javascript', body: variants[variant] });
  });
  await page.goto(base + 'documentation/');
  await page.waitForFunction(() => window.DSGEnterpriseSearch?.getResults().length > 0, null, {timeout: 60000});
  assert.equal(served, 1);
  const cdp = await page.context().newCDPSession(page);
  const measureHeap = async () => {
    await cdp.send('HeapProfiler.collectGarbage');
    return (await cdp.send('Runtime.getHeapUsage')).usedSize;
  };
  const initial = await measureHeap();
  const data = await page.evaluate(async () => {
    const service = window.DSGSearchService;
    const hash = async obj => {
      const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(JSON.stringify(obj)));
      return Array.from(new Uint8Array(digest)).map(b => b.toString(16).padStart(2, '0')).join('');
    };
    const queries = ['', 'roadmap', 'road', 'roadma', 'roadmap', 'accessibilità', 'type:scientific-session',
      'target:M27', 'year:2026', 'PHD2 RMS', '"Digital StarGate"', 'zzznotfound', 'roadmap'];
    const rows = [];
    for (const q of queries) {
      const start = performance.now();
      const results = await service.search(q, {limit: 50});
      const ms = Math.round(performance.now() - start);
      rows.push({q, ms, count: results.length, hash: await hash(results)});
    }
    const status = service.getStatus();
    return {rows, documents: status.documentCount, scientific: status.scientificCount, facets: await hash(await service.getFacets())};
  });
  assert(data.documents > 0 && data.scientific > 0);
  return {variant, ...data, heap: [initial, await measureHeap()]};
}

(async () => {
  const browser = await chromium.launch({channel: process.env.DSG_BROWSER_CHANNEL || undefined});
  const runs = [];
  try {
    for (const variant of ['base', 'candidate', 'candidate', 'base', 'base', 'candidate']) {
      const page = await browser.newPage({viewport: {width: 1440, height: 900}});
      const run = await collect(page, variant);
      runs.push(run);
      await page.close();
      assert.equal(run.facets, runs[0].facets);
      assert.equal(run.documents, runs[0].documents);
      assert.equal(run.scientific, runs[0].scientific);
      const comparable = data => data.rows.map(({q, count, hash}) => ({q, count, hash}));
      assert.deepEqual(comparable(run), comparable(runs[0]));
    }
    fs.writeFileSync(process.argv[2], JSON.stringify(runs, null, 2) + '\n');
    console.log('PASS: queries, results, facets and corpus sizes agree across six runs');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });