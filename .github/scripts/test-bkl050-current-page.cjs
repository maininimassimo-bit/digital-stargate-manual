const assert = require('node:assert/strict');
const pw = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
// Route, primary destination, exact drawer link, exact Material navigation link.
const cases = [
  ['', '', false, true],
  ['analytics/', 'analytics/', true, true],
  ['analytics/index.html?view=summary#accesso-rapido', 'analytics/', true, true],
  ['analytics/dashboard/', 'analytics/', false, false],
  ['operations/continuita-ups-avvisi-sms/', 'operations/', false, false],
  ['roadmap/', 'roadmap/', true, true],
  ['portal-map/', null, true, true]
];
async function check(page, route, section, drawer, mobile) {
  const response = await page.goto(new URL(route, base).href);
  assert.equal(response.status(), 200);
  const primary = page.locator('.dsg-enterprise-nav');
  await primary.waitFor();
  const current = new URL(route, base).pathname.replace(/index\.html$/, '');
  const target = section === null ? null : new URL(section, base).pathname;
  const state = nav => nav.locator('a[aria-current]').evaluateAll(nodes =>
    nodes.map(a => [a.pathname.replace(/index\.html$/, ''), a.getAttribute('aria-current')]));
  assert.deepEqual(await state(primary), target === null ? [] :
    [[target, current === target ? 'page' : 'location']]);
  assert.deepEqual(await primary.locator('.is-active').evaluateAll(nodes => nodes.map(a => a.pathname)),
    section ? [target] : []);
  await primary.locator('[data-dsg-docs]').press('Enter');
  const dialog = page.locator('[data-dsg-docs-drawer]');
  await dialog.waitFor();
  assert.deepEqual(await state(dialog), drawer ? [[current, 'page']] : []);
  await page.keyboard.press('Escape');
  await dialog.waitFor({state: 'hidden'});
  await page.setViewportSize({width: 390, height: 844});
  await page.getByRole('button', {name: 'Menu di navigazione', exact: true}).press('Enter');
  const menu = page.locator('.md-sidebar--primary .md-nav--primary');
  await menu.waitFor();
  assert.deepEqual(await state(menu), mobile ? [[current, 'page']] : []);
}

(async () => {
  for (const engine of ['chromium', 'firefox', 'webkit']) {
    const browser = await pw[engine].launch(engine === 'chromium' ? {channel: 'chrome'} : {});
    try {
      for (const row of cases) {
        const page = await browser.newPage({viewport: {width: 1440, height: 844}, serviceWorkers: 'block'});
        await page.route('**/*', r => r.request().url().startsWith(base) &&
          r.request().method() === 'GET' ? r.continue() : r.abort());
        await check(page, ...row);
        console.log(engine, row[0] || 'home', 'PASS');
        await page.close();
      }
    } finally { await browser.close(); }
  }
})().catch(err => {console.error(err); process.exitCode = 1;});
