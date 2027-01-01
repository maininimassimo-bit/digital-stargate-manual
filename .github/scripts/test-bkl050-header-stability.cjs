const assert = require('node:assert/strict');
const pw = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;

async function check(browser, engine, width, index = -1) {
  const page = await browser.newPage({viewport: {width, height: 844}, serviceWorkers: 'block'});
  let scripts, styles;
  const js = new Promise(resolve => { scripts = resolve; });
  const css = new Promise(resolve => { styles = resolve; });
  try {
    await page.route('**/*', async route => {
      const req = route.request();
      if (!req.url().startsWith(base) || req.method() !== 'GET') return route.abort();
      if (req.resourceType() === 'script') await js;
      if (req.url().includes('/enterprise-navigation.css')) await css;
      return route.continue();
    });
    await page.goto(base + 'analytics/', {waitUntil: 'commit'});
    await page.locator('article h1').waitFor();
    await page.locator('.md-header').waitFor({state: 'visible'});
    const height = () => page.locator('.md-header').evaluate(e => e.getBoundingClientRect().height);
    const initial = await height();
    const tab = page.locator('.md-header .md-tabs__link').first();
    if (width >= 1220 && index < 0) {
      await tab.focus();
      assert(await tab.evaluate(e => document.activeElement === e && e.offsetHeight >= 24));
    }
    scripts();
    await page.locator('.dsg-enterprise-nav').waitFor({state: 'attached'});
    const tabs = page.locator('.md-header .md-tabs__link');
    if (index >= 0) await tabs.nth(index).focus();
    const pending = await height();
    styles();
    await page.waitForLoadState('load');
    const nav = page.locator('.dsg-enterprise-nav');
    if (width >= 1220) {
      const current = index < 0 ? tab : tabs.nth(index);
      assert(await current.evaluate(e => document.activeElement === e && e.offsetHeight >= 24));
      assert.equal(await nav.isVisible(), false);
      assert(Math.abs(await height() - initial) <= 1);
      if (index === 0) {
        await page.keyboard.press('Tab');
        assert(await tabs.nth(1).evaluate(e => document.activeElement === e));
        const destination = new URL('mission-control/', base).href;
        await page.keyboard.press('Enter');
        await page.waitForURL(destination, {waitUntil: 'commit', timeout: 10000});
        console.log(engine, width, 'keyboard navigation PASS');
        return;
      }
      await tabs.last().focus();
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => resolve())));
      assert(await tabs.last().evaluate(e => document.activeElement === e && e.offsetHeight >= 24));
      const outside = page.locator('article .dsg-breadcrumb a');
      await outside.focus();
      await nav.waitFor({state: 'visible'});
      assert(await outside.evaluate(e => document.activeElement === e));
    }
    assert.equal(await nav.isVisible(), width >= 993);
    const final = await height();
    console.log(engine, width, index, initial, pending, final);
    assert(Math.max(initial, pending, final) - Math.min(initial, pending, final) <= 1);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  } finally {
    scripts();
    styles();
    await page.close();
  }
}

(async () => {
  for (const engine of ['chromium', 'firefox', 'webkit']) {
    const browser = await pw[engine].launch(engine === 'chromium' ? {channel: 'chrome'} : {});
    try {
      for (const width of [390, 992, 993, 1219, 1220, 1440]) await check(browser, engine, width);
      for (let index = 0; index < 7; index++) await check(browser, engine, 1440, index);
    } finally { await browser.close(); }
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
