const assert = require('node:assert/strict');
const playwright = require('playwright');
const base = process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/';
const engine = process.env.DSG_ENGINE || 'chromium';

(async () => {
  const browser = await playwright[engine].launch({
    headless: true,
    ...(process.env.DSG_BROWSER_CHANNEL ? { channel: process.env.DSG_BROWSER_CHANNEL } : {}),
  });
  try {
    for (const colorScheme of ['light', 'dark']) {
      const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme });
      await page.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin
        ? route.continue() : route.abort());
      const trigger = page.locator('[data-dsg-docs]');
      const drawer = page.locator('[data-dsg-docs-drawer]');
      const first = drawer.locator('[data-dsg-docs-close]');
      const last = drawer.locator('a').last();
      const focused = locator => locator.evaluate(element => element === document.activeElement);
      const open = async () => {
        await trigger.focus();
        await page.keyboard.press('Enter');
        await drawer.waitFor({ state: 'visible' });
        assert(await drawer.evaluate(d => d.matches(':modal')));
        assert.equal(await trigger.getAttribute('aria-expanded'), 'true');
        assert(await focused(first), 'Initial focus');
      };
      const closed = async () => {
        await drawer.waitFor({ state: 'hidden' });
        assert.equal(await trigger.getAttribute('aria-expanded'), 'false');
        assert(await focused(trigger), 'Focus returned to trigger');
      };
      for (const path of ['', 'status/', 'roadmap/', 'analytics/']) {
        await page.goto(base + path);
        await trigger.waitFor();
        await open();
        if (path === '') {
          await drawer.evaluate(e => Promise.all(e.getAnimations().map(a => a.finished)));
          const controls = drawer.locator('button:enabled, a[href]');
          const count = await controls.count();
          for (const key of ['Tab', 'Shift+Tab']) {
            for (let i = 1; i <= count; i++) {
              await page.keyboard.press(key);
              const index = key === 'Tab' ? i % count : (count - i) % count;
              const visible = await controls.nth(index).evaluate(e => {
                const r = e.getBoundingClientRect();
                const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return document.activeElement === e && e.contains(hit);
              });
              assert(visible, key + ' visible focus on control ' + index);
            }
          }
        }
        await page.keyboard.press('Shift+Tab');
        assert(await focused(last), 'Reverse wrap');
        await page.keyboard.press('Tab');
        assert(await focused(first), 'Forward wrap');
        await trigger.evaluate(e => e.focus());
        assert(await focused(first), 'Background inert');
        await page.keyboard.press('Escape');
        await closed();
      }
      await open();
      await first.click();
      await closed();
      await open();
      await page.mouse.click(10, 450);
      await closed();
      await open();
      await drawer.locator('[data-dsg-drawer-search]').click();
      await page.waitForFunction(() => document.activeElement.matches('.md-search__input'));
      await page.keyboard.press('Escape');
      await closed();
      await open();
      await page.setViewportSize({ width: 390, height: 844 });
      await drawer.waitFor({ state: 'hidden' });
      await page.waitForFunction(() => document.activeElement.matches('.md-header__button.md-logo'));
      await page.close();
      console.log('PASS', engine, colorScheme, '4 routes, keyboard, backdrop, search, mobile resize');
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
