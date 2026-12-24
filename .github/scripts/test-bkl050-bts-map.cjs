// Run against a built site. External resources are blocked unless --online is requested.
const { chromium, firefox, webkit } = require('playwright');
const assert = require('node:assert/strict');
const base = new URL(process.env.DSG_TEST_BASE_URL);
const url = new URL('operations/lte-manciano-2026-12-17/Mappa-BTS-Manciano.html', base);
const online = process.argv.includes('--online');

async function check(browser, js) {
  const page = await browser.newPage({
    javaScriptEnabled: js,
    viewport: online ? { width: 1280, height: 720 } : { width: 320, height: 640 },
  });
  const errors = [];
  if (!online) {
    await page.route('**/*', route =>
      new URL(route.request().url()).origin === base.origin ? route.continue() : route.abort());
  } else {
    page.on('pageerror', error => errors.push(error.message));
    page.on('requestfailed', request => errors.push(new URL(request.url()).hostname));
  }
  assert.equal((await page.goto(url.href)).status(), 200);
  assert.equal(await page.getByRole('heading', { level: 1 }).count(), 1);
  await page.locator('summary').focus();
  await page.keyboard.press('Enter');
  await page.locator('li h2').first().waitFor({ state: 'visible', timeout: 3000 });
  assert.equal(await page.getByRole('heading', { level: 2 }).count(), 19);
  assert.equal(await page.locator('#bts-info dd').count(), 133);
  assert.equal(await page.locator('#bts-info').getByRole('link').count(), 3);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), 0);
  if (online) {
    const names = ['Cupola - WGS84', ...await page.locator('#bts-info h2').allTextContents()];
    await page.keyboard.press('Enter');
    const icons = page.locator('.leaflet-marker-pane > *');
    assert.equal(await icons.count(), 20);
    assert.equal(await page.locator('path.leaflet-interactive').count(), 19);
    assert.ok(await page.locator('.leaflet-tile-loaded').count() > 0);
    for (const [i, name] of names.entries()) {
      const icon = icons.nth(i);
      assert.equal(await icon.getAttribute('aria-label'), name);
      assert.equal(await page.getByRole('button', { name, exact: true }).count(), 1);
      await icon.focus();
      for (const key of ['Enter', 'Space']) {
        await page.keyboard.press(key);
        const popup = page.locator('.leaflet-popup-content');
        await popup.waitFor({ state: 'visible', timeout: 3000 });
        await page.keyboard.press('Escape');
        await popup.waitFor({ state: 'hidden', timeout: 3000 });
      }
    }
    assert.deepEqual(errors, []);
  }
  await page.close();
  console.log(JSON.stringify({ engine: browser.browserType().name(), version: browser.version(), js, online }));
}

(async () => {
  for (const engine of online ? [chromium] : [chromium, firefox, webkit]) {
    const browser = await engine.launch(engine === chromium ? { channel: 'chrome' } : {});
    try {
      await check(browser, true);
      if (!online) await check(browser, false);
    } finally {
      await browser.close();
    }
  }
})();
