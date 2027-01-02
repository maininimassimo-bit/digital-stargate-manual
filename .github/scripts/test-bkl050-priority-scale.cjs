// Replay the local forecast at its own timestamp, never use it for an operational decision.
const assert = require('node:assert/strict');
const pw = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
const forecast = require('../../docs/data/observation-planner-f9-current-night.json');
const engine = process.env.DSG_ENGINE || 'chromium';

(async () => {
  const browser = await pw[engine].launch({channel: process.env.DSG_BROWSER_CHANNEL || undefined});
  try {
    for (const route of ['status/', 'roadmap/', 'analytics/', 'mission-control/', 'observation-planner/']) {
      const page = await browser.newPage({viewport:{width:320,height:800},serviceWorkers:'block'});
      const planner = route === 'observation-planner/';
      if (planner) await page.clock.setFixedTime(new Date(forecast.generatedAtUtc));
      await page.route('**/*', r => {
        const url = r.request().url();
        if (!url.startsWith(base)) return r.abort();
        if (planner && new URL(url).pathname.endsWith('/observation-planner-f9-current-night.json'))
          return r.fulfill({json:forecast});
        return r.continue();
      });
      assert.equal((await page.goto(base+route)).status(), 200);
      await page.locator('[data-dsg-mobile-search]').waitFor();
      const setup = page.locator('#dsg-f9-setup');
      if (planner) await setup.waitFor();
      await page.evaluate(() => document.fonts.ready);
      for (const width of [320,390]) {
        await page.setViewportSize({width,height:800});
        for (const scale of [1,2]) {
          await page.evaluate(s => {
            const root = document.documentElement;
            root.style.removeProperty('font-size');
            root.style.setProperty('font-size', parseFloat(getComputedStyle(root).fontSize)*s+'px','important');
          },scale);
          await page.waitForTimeout(500);
          const scroll = await page.evaluate(() => document.documentElement.scrollWidth);
          console.log(JSON.stringify({engine,route,width,scale,scroll}));
          assert.equal(scroll,width);
          if (!planner) continue;
          const controls = page.locator('.dsg-op-facts label select');
          assert.equal(await controls.count(),3);
          assert(await controls.evaluateAll(items => items.every(e => {
            const b = e.getBoundingClientRect();
            return b.width >= 24 && b.height >= 24 && b.left >= 0 && b.right <= innerWidth;
          })));
          assert.equal(await page.getByRole('combobox',{name:'Setup',exact:true}).count(),1);
          const count = await setup.locator('option').count();
          assert(count >= 2);
          for (let index=count-1;index>=0;index--) {
            await setup.selectOption({index});
            assert(await setup.evaluate(e => {
              const label = e.nextElementSibling;
              const probe = e.cloneNode(true);
              probe.removeAttribute('id');
              probe.style.cssText = 'position:absolute;visibility:hidden;width:max-content;max-width:none';
              e.after(probe);
              const natural = probe.offsetWidth;
              probe.remove();
              const visible = label.offsetHeight > 0;
              const narrow = parseFloat(getComputedStyle(e.parentElement).width) <= 320;
              return visible === narrow && label.getAttribute('aria-hidden') === 'true'
                && label.textContent === e.selectedOptions[0].textContent
                && (visible ? label.scrollWidth <= label.clientWidth+1 : e.offsetWidth >= natural)
                && document.documentElement.scrollWidth === innerWidth;
            }));
          }
        }
      }
      if (planner || route === 'mission-control/') {
        const [active,other] = planner ? ['__nav_3','__nav_2'] : ['__nav_2','__nav_3'];
        await page.evaluate(() => document.documentElement.style.removeProperty('font-size'));
        await page.setViewportSize({width:390,height:844});
        const sidebar = page.locator('.md-sidebar--primary');
        const closed = sidebar.locator(`#${other} ~ .md-nav`);
        const visibility = () => closed.evaluate(el => getComputedStyle(el).contentVisibility);
        assert.equal(await visibility(), 'hidden');
        await page.locator('.md-header__button[for="__drawer"]').click();
        await sidebar.locator('a.md-nav__link--active').first().click({trial:true,timeout:5000});
        await sidebar.locator(`#${active} ~ .md-nav > label[for="${active}"]`).click({timeout:5000});
        await sidebar.locator(`label[for="${other}"]`).first().click({timeout:5000});
        assert.equal(await visibility(), 'visible');
        await closed.locator('ul > li > a').first().click({trial:true,timeout:5000});
        await closed.locator(`:scope > label[for="${other}"]`).click({timeout:5000});
        assert.equal(await visibility(), 'hidden');
      }
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
