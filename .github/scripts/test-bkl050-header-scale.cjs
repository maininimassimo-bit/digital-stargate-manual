// Root font scaling is a synthetic text-size test, independent of browser zoom.
const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
const report = 'session-reports/2026/07/2026-07-14_2026-07-15/report-sessione/';

(async () => {
  const browser = await require('playwright')[engine].launch({channel: process.env.DSG_BROWSER_CHANNEL || undefined});
  try {
    for (const route of [report, '']) {
      const page = await browser.newPage({viewport: {width: 320, height: 800}});
      await page.route('**/*', r => r.request().url().startsWith(base) ? r.continue() : r.abort());
      assert.equal((await page.goto(base + route)).status(), 200);
      const search = page.locator('[data-dsg-mobile-search]');
      await search.waitFor();
      await page.evaluate(() => document.fonts.ready);
      for (const width of [320, 390, 400]) {
        await page.setViewportSize({width, height: 800});
        for (const scale of [1, 2]) {
          await page.evaluate(scale => {
            const root = document.documentElement;
            root.style.removeProperty('font-size');
            const size = parseFloat(getComputedStyle(root).fontSize);
            root.style.setProperty('font-size', size * scale + 'px', 'important');
          }, scale);
          await page.waitForTimeout(500);
          const layout = await page.evaluate(() => {
            const controls = [...document.querySelectorAll('.md-header__inner .md-header__button')]
              .filter(e => e.offsetWidth).map(e => {
                const b = e.getBoundingClientRect();
                return [b.left, b.right, b.height, e.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))];
              });
            return {scroll:document.documentElement.scrollWidth, controls};
          });
          const label = JSON.stringify({engine,route,width,scale,layout});
          console.log(label);
          assert.equal(layout.scroll, width, label);
          assert.equal(layout.controls.length, 4, label);
          for (const [left,right,height,hit] of layout.controls)
            assert(left >= 0 && right <= width && right-left >= 24 && height >= 24 && hit, label);
          if (!route) {
            const actions = page.locator('.dsg-hero__actions .md-button');
            assert(await actions.count() >= 3);
            assert(await actions.evaluateAll(items => items.every(e => {
              const b = e.getBoundingClientRect();
              return b.left >= 0 && b.right <= innerWidth && e.scrollWidth <= e.clientWidth+1;
            })), 'Home actions ' + label);
          }
          if (width === 320 && scale === 2) {
            await search.click();
            await page.waitForFunction(() => document.activeElement.matches('.md-search__input'));
            await page.keyboard.press('Escape');
            await page.waitForFunction(() => document.activeElement.matches('[data-dsg-mobile-search]'));
            if (route) {
              const wrap = page.locator('article .md-typeset__scrollwrap').first();
              await wrap.focus();
              for (let i=0; i<6; i++) await page.keyboard.press('ArrowRight');
              await page.waitForFunction(() => {
                const wrap = document.querySelector('article .md-typeset__scrollwrap');
                return wrap.querySelector('th:last-child').getBoundingClientRect().right <= innerWidth + 1;
              }, null, {timeout:3000});
              await page.evaluate(() => window.scrollTo(0,0));
            }
          }
        }
      }
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
