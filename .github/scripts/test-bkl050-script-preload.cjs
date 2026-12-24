const assert = require('node:assert/strict');
const pw = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
(async () => {
  for (const engine of ['chromium', 'firefox', 'webkit']) {
    const browser = await pw[engine].launch(engine === 'chromium' ? {channel: 'chrome'} : {});
    try {
      for (const route of ['status/', 'roadmap/', 'analytics/']) {
        const page = await browser.newPage({viewport: {width: 390, height: 844}, serviceWorkers: 'block'});
        const requests = [], errors = [];
        page.on('pageerror', e => errors.push(e.message));
        await page.route('**/*', r => {
          const req = r.request();
          if (!req.url().startsWith(base) || req.method() !== 'GET') return r.abort();
          if (new URL(req.url()).pathname.endsWith('.js')) requests.push(req.url());
          return r.continue();
        });
        const response = await page.goto(base + route, {timeout: 60000});
        assert.equal(response.status(), 200);
        const scripts = await page.locator('script[src]').evaluateAll(nodes => nodes.map(n => n.src));
        const hints = await page.locator('link[rel=preload][as=script]').evaluateAll(nodes => nodes.map(n => n.href));
        assert.equal(scripts.length, 39);
        assert.deepEqual(hints, scripts);
        assert.equal(new Set(hints).size, hints.length);
        for (const url of hints) assert.equal(requests.filter(x => x === url).length, 1, engine + ' ' + url);
        const menu = page.getByRole('button', {name:'Menu di navigazione', exact:true});
        await menu.click();
        await page.waitForTimeout(500);
        await page.keyboard.press('Escape');
        await page.waitForTimeout(500);
        // WebKit can also emit one layout notification on the unmodified page.
        if (engine === 'webkit' && route === 'analytics/' && errors.length === 1 &&
            errors[0] === 'ResizeObserver loop completed with undelivered notifications.') {
          console.warn(engine, route, errors[0]);
        } else assert.deepEqual(errors, []);
        console.log(engine, route, hints.length, 'PASS');
        await page.close();
      }
    } finally { await browser.close(); }
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
