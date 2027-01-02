const assert = require('node:assert/strict');
const pw = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
(async () => {
  for (const engine of ['chromium', 'firefox', 'webkit']) {
    const browser = await pw[engine].launch(engine === 'chromium' ? {channel: 'chrome'} : {});
    try {
      for (const route of ['', 'status/', 'roadmap/', 'analytics/', 'allsky/', 'observation-planner/', 'portal-map/']) {
        const page = await browser.newPage({viewport: {width: 390, height: 844}, serviceWorkers: 'block'});
        const requests = [], errors = [];
        page.on('pageerror', e => errors.push(e.message));
        await page.route('**/*', r => {
          const req = r.request();
          if (!req.url().startsWith(base) || req.method() !== 'GET') return r.abort();
          if (new URL(req.url()).pathname.endsWith('.js')) requests.push(req.url());
          return r.continue();
        });
        if (route === 'analytics/' || route === 'portal-map/') {
          await page.addInitScript(() => {
            document.addEventListener('DOMContentLoaded', () => {
              window.initialNav = [...document.querySelectorAll('article .dsg-breadcrumb, article .dsg-page-nav')]
                .map(el => el.outerHTML);
            }, {once: true});
          });
        }
        const response = await page.goto(base + route, {timeout: 60000});
        assert.equal(response.status(), 200);
        if (route === 'portal-map/' || route === 'analytics/') {
          const path = await page.evaluate(html => {
            const doc = new DOMParser().parseFromString(html, 'text/html');
            const nav = doc.querySelector('article .dsg-breadcrumb');
            return [nav?.querySelector('[aria-current=page]')?.textContent,
              new URL(nav?.querySelector('a')?.getAttribute('href'), location.href).href];
          }, await response.text());
          const title = route === 'analytics/' ? 'Digital StarGate Analytics' : 'Mappa del portale';
          assert.deepEqual(path, [title, new URL(base).href]);
        }
        if (route === 'analytics/' || route === 'portal-map/') {
          const nav = await page.locator('article .dsg-breadcrumb, article .dsg-page-nav')
            .evaluateAll(nodes => nodes.map(n => n.outerHTML));
          assert.equal(nav.length, 2);
          assert.deepEqual(await page.evaluate(() => window.initialNav), nav);
        }
        const hints = await page.locator('link[rel=preload][as=script]').evaluateAll(nodes => nodes.map(n => n.href));
        const modules = route === 'observation-planner/' ? [
          'observation-planner.js', 'observation-planner-forecast-f7-site.js',
          'observation-planner-e2e-f6.js', 'observation-planner-f9.js?v=availability-20270102'
        ].map(file => new URL('javascripts/' + file, base).href) : [];
        assert.equal(hints.length, route ? 16 : 9);
        if (!route) await page.waitForSelector('[data-home-snapshot-state="ready"]');
        // Compare both the server response and the live DOM without executing the response twice.
        const initial = await page.evaluate(html => {
          const doc = new DOMParser().parseFromString(html, 'text/html');
          return [...doc.querySelectorAll('script[src]')].map(node => ({
            url: new URL(node.getAttribute('src'), location.href).href,
            type: node.type
          }));
        }, await response.text());
        const observed = await page.locator('script[src]').evaluateAll(nodes =>
          nodes.map(node => ({url: node.src, type: node.type, async: node.async})));
        // A blocked Aladin request may still be pending before its error handler removes the tag.
        const optional = observed.filter(node => !route && node.async && !node.type &&
          node.url === 'https://aladin.cds.unistra.fr/AladinLite/api/v3/latest/aladin.js');
        assert.ok(optional.length <= 1);
        const live = observed.filter(node => !optional.includes(node)).map(({url, type}) => ({url, type}));
        assert.deepEqual(live, initial);
        assert.deepEqual(initial.filter(node => node.type === '').map(node => node.url), hints);
        assert.deepEqual(initial.filter(node => node.type === 'module').map(node => node.url), modules);
        assert.equal(initial.length, hints.length + modules.length);
        assert.equal(new Set(hints).size, hints.length);
        for (const {url} of initial) assert.equal(requests.filter(x => x === url).length, 1, engine + ' ' + url);
        const menu = page.getByRole('button', {name:'Menu di navigazione', exact:true});
        await menu.click();
        await page.waitForTimeout(500);
        await page.keyboard.press('Escape');
        await page.waitForTimeout(500);
        assert.deepEqual(errors, []);
        console.log(engine, route, hints.length, 'PASS');
        await page.close();
      }
    } finally { await browser.close(); }
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
