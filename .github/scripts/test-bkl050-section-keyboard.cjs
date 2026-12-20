// Exercise native section links and disclosures without activating destinations.
const assert = require('node:assert/strict');
const playwright = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
const engine = process.env.DSG_ENGINE || 'chromium';
const full = process.env.DSG_SECTION_FULL === '1';

async function verify(page, index) {
  await page.waitForFunction(i => {
    const e = document.activeElement;
    if (e.dataset.sectionIndex !== String(i)) return false;
    const b = e.getBoundingClientRect();
    for (const x of [.1, .5, .9]) for (const y of [.05, .25, .5, .75, .95]) {
      if (e.contains(document.elementFromPoint(b.left + x*b.width, b.top + y*b.height))) return true;
    }
    return false;
  }, index, {timeout: 3000});
}

(async () => {
  const browser = await playwright[engine].launch(engine === 'chromium' && process.env.DSG_BROWSER_CHANNEL
    ? {channel: process.env.DSG_BROWSER_CHANNEL} : {});
  try {
    for (const [width, height] of [[320,256], [390,844], [768,844], [1440,900]]) {
      const page = await browser.newPage({viewport: {width, height}, serviceWorkers: 'block'});
      await page.route('**/*', r => r.request().method() === 'GET' && r.request().url().startsWith(base)
        ? r.continue() : r.abort());
      await page.goto(base);
      await page.waitForFunction(() => document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet);
      const nav = page.locator('article .dsg-section-nav');
      const total = await nav.evaluate(n => {
        const items = [...n.querySelectorAll('a[href],summary')];
        items.forEach((e,i) => { e.dataset.sectionIndex = i; });
        if (n.querySelector('a[href]:not([tabindex="0"])')) throw Error('Missing link tab stop');
        return items.length;
      });
      assert(total > 4);
      const first = nav.locator('summary').first();
      const next = await first.evaluate(e => Number(e.parentElement.nextElementSibling
        .querySelector('summary').dataset.sectionIndex));
      assert(next > 3);
      await nav.locator('a').first().focus();
      await verify(page, 0);
      for (const [key,index] of [['Tab',1], ['Tab',2], ['Tab',next], ['Shift+Tab',2],
                                 ['Enter',2], ['Tab',3], ['Shift+Tab',2], ['Enter',2], ['Tab',next]]) {
        await page.keyboard.press(key);
        await verify(page, index);
      }
      if (full) {
        await nav.evaluate(n => n.querySelectorAll('details').forEach(d => { d.open = true; }));
        await nav.locator('a').first().focus();
        for (let i=0; i<total; i++) {
          if (i) await page.keyboard.press('Tab');
          await verify(page, i);
        }
      }
      console.log(JSON.stringify({engine, version: browser.version(), width, height, total, full}));
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
