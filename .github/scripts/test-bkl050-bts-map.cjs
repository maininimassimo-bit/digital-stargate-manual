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

async function checkTabOrder(browser, width) {
  const page = await browser.newPage({ viewport: { width, height: 720 } });
  assert.equal((await page.goto(url.href)).status(), 200);
  const names = ['Cupola - WGS84', ...await page.locator('#bts-info h2').allTextContents()];
  const paths = page.getByRole('img', { name: /^Direttrice verso / });
  assert.equal(await paths.count(), 19);
  for (const [i, name] of names.slice(1).entries()) {
    assert.ok((await paths.nth(i).getAttribute('aria-label')).startsWith('Direttrice verso ' + name + ' | '));
  }
  const sequences = [];
  for (const key of ['Tab', 'Shift+Tab']) {
    const sequence = [];
    for (let step = 0; step < 55; step++) {
      await page.keyboard.press(key);
      // Allow the browser to scroll to the new focus before measuring.
      await page.waitForTimeout(380);
      const item = await page.evaluate(() => {
        const el = document.activeElement;
        const rect = el.getBoundingClientRect();
        const marker = !!el.closest('.leaflet-marker-pane');
        const center = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2);
        return {
          tag: el.tagName,
          name: el.getAttribute('aria-label') || el.id || el.textContent.trim().slice(0, 40),
          visible: rect.top < innerHeight && rect.bottom > 0 && rect.left < innerWidth && rect.right > 0,
          marker,
          clear: marker && el.contains(center) && getComputedStyle(el).outlineWidth === '3px',
        };
      });
      if (item.tag === 'BODY') break;
      assert.ok(item.visible && item.name, JSON.stringify(item));
      if (item.marker) assert.ok(item.clear, JSON.stringify(item));
      sequence.push(item);
      if (key === 'Shift+Tab' && item.tag === 'SUMMARY') break;
    }
    assert.equal(sequence.filter(el => el.tag === 'path').length, 19);
    assert.deepEqual(sequence.filter(el => el.marker).map(el => el.name),
      key === 'Tab' ? names : [...names].reverse());
    sequences.push(sequence);
  }
  assert.equal(sequences[0].length, 47);
  assert.deepEqual(sequences[0], sequences[1].reverse());
  console.log(JSON.stringify({ width, stops: 47, directions: 2, markers: 20, paths: 19 }));
  await page.close();
}

(async () => {
  for (const engine of online ? [chromium] : [chromium, firefox, webkit]) {
    const browser = await engine.launch(engine === chromium ? { channel: 'chrome' } : {});
    try {
      await check(browser, true);
      if (!online) await check(browser, false);
      else for (const width of [320, 1280]) await checkTabOrder(browser, width);
    } finally {
      await browser.close();
    }
  }
})();
