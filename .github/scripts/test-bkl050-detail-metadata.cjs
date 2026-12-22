'use strict';
const assert = require('node:assert/strict');
const base = process.env.DSG_TEST_BASE_URL;
const engine = process.env.DSG_ENGINE || 'chromium';
const missing = 'Non disponibile';
const fmt = (n, digits) => n.toFixed(digits).replace('.', ',');
(async () => {
  const browser = await require('playwright')[engine].launch({channel: process.env.DSG_BROWSER_CHANNEL || undefined});
  try {
    const page = await browser.newPage({viewport: {width: 390, height: 900}});
    const file = base + 'data/scientific-session-catalog.json';
    const catalog = await (await page.request.get(file)).json();
    let payload = catalog;
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== new URL(base).origin) return route.abort();
      if (url.pathname === new URL(file).pathname) return route.fulfill({json: payload});
      return route.continue();
    });
    async function check(s, valid, query = true) {
      await page.goto(base + 'scientific-session-detail/' + (query ? '?sessionId=' + s.sessionId : ''));
      await page.waitForSelector('[data-session-detail].is-ready', {timeout: 10000});
      const rows = await page.locator('[data-detail-metadata] article,[data-detail-summary] article')
        .evaluateAll(items => items.map(el => ['span','strong'].map(tag => el.querySelector(tag).textContent)));
      const expected = {
        'Session ID': s.sessionId,
        'RMS totale': Number.isFinite(s.rmsTotalArcsec) && s.rmsTotalArcsec >= 0 ? fmt(s.rmsTotalArcsec,3)+'\u2033' : missing,
        'Integrazione': Number.isFinite(s.integrationHours) && s.integrationHours >= 0 ? fmt(s.integrationHours,2)+' h' : missing,
        'RA (J2000)': valid ? fmt(s.raDeg,4)+'\u00b0 RA' : missing,
        'DEC (J2000)': valid ? fmt(s.decDeg,4)+'\u00b0 DEC' : missing,
        'Coordinate source': valid ? s.coordinateSource : missing
      };
      for (const [label,value] of Object.entries(expected)) {
        assert.deepEqual(rows.filter(([key]) => key === label), [[label,value]], s.sessionId+' '+label);
      }
    }
    const sessions = [...catalog.sessions].sort((a,b) => b.observationDate.localeCompare(a.observationDate));
    await check(sessions[0], sessions[0].raDeg != null, false);
    for (const s of sessions) await check(s, s.raDeg != null);
    const zero = {...sessions[0],raDeg:0,decDeg:0,coordinateSource:'governed-registry',rmsTotalArcsec:0,integrationHours:0};
    const variants = [{},{decDeg:90},{decDeg:-90},{raDeg:null},{raDeg:360},{raDeg:-1},{decDeg:91},
      {decDeg:-91},{raDeg:false},{decDeg:'0'},{coordinateSource:'unknown',integrationHours:null,rmsTotalArcsec:-1}];
    for (const [i,changes] of variants.entries()) {
      const s = {...zero,...changes};
      payload = {...catalog,sessions:[s,...sessions.slice(1)]};
      await check(s,i<3);
    }
    console.log(engine, sessions.length, 'sessions, default and', variants.length, 'fixtures passed');
  } finally { await browser.close(); }
})().catch(error => {console.error(error);process.exitCode=1;});
