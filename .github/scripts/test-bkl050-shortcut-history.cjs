// Run against the published portal with a fresh, isolated browser profile.
const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const channel = process.env.DSG_BROWSER_CHANNEL || undefined;
const base = 'https://maininimassimo-bit.github.io/digital-stargate-manual/';
const chapter = base + 'chapters/01-introduzione/';
const preference = '[data-dsg-shortcuts]';

(async () => {
  const browser = await require('playwright')[engine].launch({
    channel, ignoreDefaultArgs: ['--disable-back-forward-cache']
  });
  try {
    const context = await browser.newContext();
    await context.route('**/*', route => {
      const request = route.request();
      return request.method() === 'GET' && request.url().startsWith(base)
        ? route.continue() : route.abort();
    });
    const settings = await context.newPage();
    const reader = await context.newPage();
    await reader.addInitScript(() => {
      window.historyProbe = [];
      window.addEventListener('pageshow', event => window.historyProbe.push(event.persisted));
    });
    await Promise.all([settings.goto(chapter), reader.goto(chapter)]);
    await reader.locator(preference).waitFor();
    const results = [];
    for (const enabled of [false, true]) {
      await reader.goto(base + 'chapters/02-architettura-generale/');
      await settings.locator(preference).press('Space');
      assert.equal(await settings.locator(preference).isChecked(), enabled);
      await reader.goBack({waitUntil:'commit'});
      await reader.waitForURL(chapter, {waitUntil:'commit'});
      await reader.waitForFunction(() => window.historyProbe?.length > 0);
      await reader.bringToFront();
      assert.equal(await reader.locator(preference).isChecked(), enabled);
      await reader.keyboard.press('/');
      if (enabled) await reader.waitForFunction(() => document.querySelector('#__search').checked);
      // Include deferred handlers in the negative check.
      await reader.waitForTimeout(300);
      const state = await reader.evaluate(() => ({
        pageshow: window.historyProbe,
        stored: localStorage.getItem('dsg.characterShortcuts.v1'),
        checked: document.querySelector('[data-dsg-shortcuts]').checked,
        search: document.querySelector('#__search').checked
      }));
      assert.equal(state.stored, enabled ? 'on' : 'off');
      assert.equal(state.checked, enabled);
      assert.equal(state.search, enabled);
      assert.equal(reader.url(), chapter);
      results.push(state);
      await reader.keyboard.press('Escape');
    }
    const restored = results.filter(row => row.pageshow.at(-1) === true).length;
    console.log(JSON.stringify({engine, channel, version: browser.version(), restored, results}));
    if (process.env.DSG_REQUIRE_BFCACHE === '1') assert.equal(restored, 2);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
