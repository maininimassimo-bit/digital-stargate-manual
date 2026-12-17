const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const base = process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/';

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.DSG_BROWSER_CHANNEL ? { channel: process.env.DSG_BROWSER_CHANNEL } : {}) });
  try {
    for (const colorScheme of ['light', 'dark']) {
      const page = await browser.newPage({ viewport: { width: 320, height: 900 }, colorScheme });
      await page.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin ? route.continue() : route.abort());
      for (const route of ['', 'status/', 'roadmap/', 'analytics/']) {
        await page.goto(base + route, { waitUntil: 'domcontentloaded' });
        await page.waitForSelector('.dsg-enterprise-nav', { state: 'attached' });
        await page.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth + 1);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${route || '/'} ${colorScheme} reflow`);
        await page.addStyleTag({ content: '* { line-height: 1.5 !important; letter-spacing: .12em !important; word-spacing: .16em !important; } p { margin-bottom: 2em !important; }' });
        for (const width of [320, 390]) {
          await page.setViewportSize({ width, height: 900 });
          await page.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth + 1);
          assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${route || '/'} ${colorScheme} text spacing at ${width}px`);
        }
        await page.setViewportSize({ width: 320, height: 900 });
      }
      await page.close();
    }
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: 'light' });
    await page.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin ? route.continue() : route.abort());
    await page.goto(base + 'roadmap/');
    const button = page.locator('button[data-dsg-theme]');
    await button.waitFor();
    await page.waitForFunction(() => document.querySelector('[data-dsg-theme]')?.dataset.dsgThemePreference === 'system');
    await button.focus();
    for (const preference of ['light', 'dark', 'system']) {
      await page.keyboard.press('Enter');
      await page.waitForFunction(value => document.querySelector('[data-dsg-theme]')?.dataset.dsgThemePreference === value, preference);
      assert(await button.evaluate(element => document.activeElement === element && element.matches(':focus-visible')));
      assert(await button.evaluate(element => element.getAttribute('aria-label').includes(element.textContent.trim().split(' ').slice(1).join(' '))));
    }
    const packageGroup = page.getByRole('group', { name: 'Package corrente' });
    await packageGroup.waitFor();
    await page.waitForFunction(() => document.querySelector('[data-dsg-current-package]')?.textContent.trim().length > 1);
    assert(await packageGroup.textContent(), 'Current package group retains visible content');
    await page.goto(base + 'allsky/');
    const views = page.locator('.dsg-scene__views');
    await views.waitFor({ state: 'attached' });
    assert.equal(await views.getAttribute('role'), 'group');
    assert.equal(await views.getAttribute('aria-label'), 'Solo visualizzazione, nessun comando agli apparati');
    await page.goto(base + 'status/');
    const indoor = page.locator('[data-dsg-indoor]');
    await indoor.waitFor({ state: 'attached' });
    assert.equal(await indoor.getAttribute('role'), 'group');
    await page.close();
    console.log('PASS: reflow, keyboard theme cycle and named groups');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
