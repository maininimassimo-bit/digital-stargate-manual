const assert = require('node:assert/strict');
const playwright = require('playwright');
const base = process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/';
const engine = process.env.DSG_ENGINE || 'chromium';

(async () => {
  const browser = await playwright[engine].launch({
    ...(process.env.DSG_BROWSER_CHANNEL ? {channel: process.env.DSG_BROWSER_CHANNEL} : {}),
  });
  try {
    for (const width of [1440, 390]) {
      const page = await browser.newPage({ viewport: {width, height: 900}, reducedMotion: 'reduce' });
      await page.route('**/*', route => {
        const url = new URL(route.request().url());
        if (url.origin !== new URL(base).origin) return route.abort();
        // The 404 document uses root-relative project URLs even when served at localhost/.
        if (new URL(base).pathname === '/' && url.pathname.startsWith('/digital-stargate-manual/')) {
          url.pathname = url.pathname.slice('/digital-stargate-manual'.length);
          return route.continue({url: url.href});
        }
        return route.continue();
      });
      const visibleFocus = async selector => {
        await page.waitForFunction(selector => {
          const el = document.activeElement;
          if (!el.matches(selector)) return false;
          const r = el.getBoundingClientRect();
          return el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
        }, selector, {timeout: 5000});
      };
      for (const path of ['', 'roadmap/', 'documentation/', 'status/', 'project/BACKLOG/', '404.html']) {
        console.log(engine, width, path || '/');
        await page.goto(base + path, {waitUntil:'domcontentloaded'});
        await page.waitForSelector('.dsg-enterprise-nav', {state:'attached'});
        await page.waitForFunction(() => document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet != null);
        if (path === 'documentation/') {
          await page.waitForFunction(() => window.DSGEnterpriseSearch?.getResults().length > 0);
          assert(await page.evaluate(() => document.activeElement === document.body), 'No automatic focus');
        }
        await page.keyboard.press('Tab');
        await visibleFocus('.md-skip');
        const id = await page.locator('.md-skip').getAttribute('href');
        assert(id.startsWith('#') && id.length > 1);
        await page.keyboard.press('Enter');
        await page.waitForFunction(id => {
          const target = document.getElementById(id.slice(1));
          if (!target || !target.closest('main') || location.hash !== id) return false;
          const top = target.getBoundingClientRect().top;
          const bottom = document.querySelector('.md-header').getBoundingClientRect().bottom;
          return top >= bottom - 1 && top < innerHeight;
        }, id, {timeout: 5000});
        if (id === '#dsg-main-content') {
          assert(await page.locator(id).evaluate(el => el === document.activeElement), 'Destination focus');
        }
        await page.keyboard.press('Tab');
        if (path !== '404.html') {
          assert(await page.evaluate(() => !!document.activeElement.closest('.dsg-immersive-page')), 'Next Tab inside content');
        }
      }
      await page.goto(base, {waitUntil:'domcontentloaded'});
      await page.waitForFunction(() => document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet != null);
      await page.keyboard.press('Tab');
      await visibleFocus('.md-skip');
      await page.keyboard.press('Tab');
      await visibleFocus(width > 1000 ? '.dsg-enterprise-nav__brand' : '.md-header__button.md-logo');
      if (width > 1000) {
        await page.keyboard.press('/');
        await visibleFocus('.md-search__input');
        await page.keyboard.press('Escape');
        await page.locator('[data-dsg-search]').first().click();
        await visibleFocus('.md-search__input');
        await page.keyboard.press('Escape');
      }
      // Follow the cross-page fragment with Enter. WebKit skips the permalink by default.
      await page.goto(base + 'project/BKL-050-OPERATIVE-PLAN-2026-12-17/');
      const ref = page.locator('article a[href$="#fonti-alternative"]').first();
      assert.equal(await ref.getAttribute('tabindex'), '0');
      await ref.focus();
      await page.keyboard.press('Enter');
      await page.waitForURL('**/#fonti-alternative');
      await page.waitForFunction(() => {
        const heading = document.querySelector('#fonti-alternative');
        const rect = heading?.getBoundingClientRect();
        return rect && rect.top >= document.querySelector('.md-header').getBoundingClientRect().bottom
          && rect.bottom < innerHeight;
      }, null, {timeout: 6000});
      const expectedHosts = ['poynting.tech', 'www.dehn-international.com', 'media.digikey.com',
        'science.nasa.gov', 'ned.ipac.caltech.edu'];
      const hosts = [];
      for (let i = 0; i < expectedHosts.length + 3 && hosts.length < expectedHosts.length; i++) {
        await page.keyboard.press('Tab');
        const host = await page.evaluate(() => document.activeElement.hostname);
        if (!host || host === new URL(base).hostname) continue;
        await page.waitForFunction(() => {
          const el = document.activeElement;
          return [...el.getClientRects()].some(r =>
            el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)));
        }, null, {timeout: 3000});
        hosts.push(host);
      }
      assert.deepEqual(hosts, expectedHosts);
      console.log(engine, width, 'fragment and references PASS');
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
