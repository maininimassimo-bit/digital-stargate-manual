const assert = require('node:assert/strict');
const pw = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
const destinations = ['mission-control/', 'scientific-platform/', 'analytics/',
  'operations/', 'architecture/', 'roadmap/'];

async function verify(page, width, spacing) {
  await page.setViewportSize({width, height: 844});
  const nav = page.locator('.dsg-enterprise-nav');
  const links = nav.locator('.dsg-enterprise-nav__link');
  assert.deepEqual(await links.evaluateAll(nodes => nodes.map(n => n.href)),
    destinations.map(path => new URL(path, base).href));
  const overlap = await nav.evaluate(bar => {
    const visible = [...bar.querySelectorAll('a,button,[data-dsg-current-package]')]
      .filter(el => el.offsetWidth);
    const boxes = visible.map(el => el.getBoundingClientRect());
    return visible.filter((el, i) => {
      const r = boxes[i];
      return r.left < 0 || r.right > innerWidth || r.top < 0 || r.bottom > innerHeight ||
        boxes.slice(0, i).some(b => Math.min(r.right, b.right) - Math.max(r.left, b.left) > 1 &&
          Math.min(r.bottom, b.bottom) - Math.max(r.top, b.top) > 1);
    }).map(el => el.textContent.trim());
  });
  assert.deepEqual(overlap, [], JSON.stringify({width, spacing, overlap}));
  await nav.locator('.dsg-enterprise-nav__brand').focus();
  for (const key of ['Tab', 'Shift+Tab']) {
    const order = [0, 1, 2, 3, 4, 5];
    if (key === 'Shift+Tab') order.reverse();
    for (const i of order) {
      await page.keyboard.press(key);
      assert(await links.nth(i).evaluate(el => {
        const r = el.getBoundingClientRect();
        return document.activeElement === el &&
          el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
      }), JSON.stringify({width, spacing, key, i}));
    }
    await page.keyboard.press(key);
    const end = key === 'Tab' ? '[data-dsg-search]' : '.dsg-enterprise-nav__brand';
    assert(await nav.locator(end).evaluate(el => document.activeElement === el));
  }
}

(async () => {
  for (const engine of ['chromium', 'firefox', 'webkit']) {
    const browser = await pw[engine].launch(engine === 'chromium' ? {channel: 'chrome'} : {});
    try {
      for (const colorScheme of ['light', 'dark']) {
        const page = await browser.newPage({colorScheme, serviceWorkers: 'block'});
        await page.route('**/*', r => r.request().url().startsWith(base) &&
          r.request().method() === 'GET' ? r.continue() : r.abort());
        await page.goto(new URL('analytics/', base).href);
        await page.locator('.dsg-enterprise-nav').waitFor();
        await page.waitForFunction(() => document.querySelector('[data-dsg-current-package]').textContent.trim() !== '…');
        await page.evaluate(() => document.fonts.ready.then(() => true));
        assert.equal(await page.locator('body').getAttribute('data-md-color-scheme'),
          colorScheme === 'light' ? 'default' : 'slate');
        for (const spacing of [false, true]) {
          if (spacing) await page.addStyleTag({content:
            '* {letter-spacing:.12em!important;word-spacing:.16em!important;line-height:1.5!important}'});
          for (const width of [993, 1216, 1217, 1280, 1366, 1440, 1441, 1600]) {
            await verify(page, width, spacing);
            console.log(engine, colorScheme, spacing, width, 'PASS');
          }
        }
        await page.close();
      }
    } finally { await browser.close(); }
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
