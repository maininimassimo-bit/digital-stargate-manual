const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {chromium, firefox} = require('playwright');
const channel = process.env.DSG_BROWSER_CHANNEL || 'chrome';
const base = 'https://maininimassimo-bit.github.io/digital-stargate-manual/';
const names = ['Digital StarGate Manciano Observatory · Home', 'Osservatorio', 'Scienza',
  'Analytics', 'Operations', 'Architettura', 'Roadmap'];
const drawerNames = ['Mappa completa del portale →', 'Mission Control', 'Stato osservatorio',
  'Catalogo sessioni', 'Galleria immagini', 'Dettaglio sessione', 'Report sessioni',
  'Scientific Platform', 'Observation Planner', 'AI Observatory Assistant',
  'AI Post-Processing Assistant', 'Scientific Intelligence', 'Analytics Center',
  'Session Comparison', 'Scientific Data Quality', 'Anomaly & Trend', 'Equipment Performance',
  'Operations Center', 'Architecture Center', 'Documentation Center', 'Roadmap',
  'Governance Center', 'Manuale tecnico'];
const drawerTargets = new Map([
  ['portal-map/', 0], ['mission-control/', 1], ['scientific-platform/', 7],
  ['analytics/', 12], ['operations/', 17], ['architecture/', 18], ['roadmap/', 20]
]);
const startup = process.env.DSG_UIA_STARTUP;
if (startup) assert(['standard', 'paired', 'primed'].includes(startup));
const cases = [
  ['', 0, 'page'], ['mission-control/', 1, 'page'], ['scientific-platform/', 2, 'page'],
  ['analytics/', 3, 'page'], ['operations/', 4, 'page'], ['architecture/', 5, 'page'],
  ['roadmap/', 6, 'page'], ['analytics/dashboard/', 3, 'location'],
  ['operations/continuita-ups-avvisi-sms/', 4, 'location'], ['portal-map/', 0, null]
];
assert(/^DSG_BKL050_[0-9a-f]{32}$/.test(process.env.DSG_UIA_DESKTOP || ''));
(async () => {
  assert(['chrome', 'msedge', 'firefox'].includes(channel));
  const browser = channel === 'firefox'
    ? await firefox.launch({headless: false, firefoxUserPrefs: {'accessibility.force_disabled': -1}})
    : await chromium.launch({channel, headless: false, args: ['--force-renderer-accessibility']});
  try {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}, serviceWorkers: 'block'});
    await page.route('**/*', r => r.request().method() === 'GET' &&
      r.request().url().startsWith(base) ? r.continue() : r.abort());
    const results = [];
    for (const [route, index, state] of startup ? cases.slice(0, 1) : cases) {
      const marker = 'BKL050-' + require('node:crypto').randomUUID();
      const read = scope => JSON.parse(execFileSync('python', [
        require('node:path').join(__dirname, 'bkl050-windows-navigation.py'), marker, scope
      ], {env: {...process.env, DSG_UIA_PAIRED: (startup === 'paired' || startup === 'primed') ? '1' : '0'}, encoding: 'utf8', windowsHide: true, timeout: 30000}));
      if (startup === 'primed') {
        assert.equal(page.url(), 'about:blank');
        await page.evaluate(m => document.title = m, marker);
        await page.waitForTimeout(900);
        assert.deepEqual(read('primary'), {cached: [], live: [], missing: []});
      }
      const response = await page.goto(base + route);
      assert.equal(response.status(), 200);
      assert.equal(page.url(), base + route);
      await page.evaluate(m => document.title = m, marker);
      const links = page.locator('.dsg-enterprise-nav a');
      await links.nth(index).waitFor();
      await links.nth(index).focus();
      await page.waitForTimeout(900);
      if (startup) {
        const expected = names.map((name, i) => [name, i === 0, i === 0 ? 'page' : null]);
        const dom = () => links.evaluateAll(nodes => nodes.map(el => [
          el.getAttribute('aria-label') || el.textContent.trim(),
          document.activeElement === el, el.getAttribute('aria-current')
        ]));
        const before = await dom();
        assert.deepEqual(before, expected);
        const first = read('primary');
        const after = await dom();
        assert.deepEqual(after, expected);
        await page.waitForTimeout(500);
        const second = read('primary');
        const report = {channel, version: browser.version(), startup, before, first, after, second};
        console.log(JSON.stringify(report));
        for (const sample of [first, second]) {
          for (const rows of (startup === 'paired' || startup === 'primed') ? [sample.cached, sample.live] : [sample]) {
            assert.deepEqual(rows, expected);
          }
        }
        return;
      }
      // Record incomplete provider snapshots. A full but incorrect tree fails immediately.
      const counts = {primary: [], drawer: []};
      const snapshot = async (scope, size) => {
        for (let attempt = 0; attempt < 3; attempt++) {
          const rows = read(scope);
          counts[scope].push(rows.length);
          if (rows.length >= size) return rows;
          await page.waitForTimeout(500);
        }
        throw new Error(JSON.stringify({route, scope, counts}));
      };
      const primary = await snapshot('primary', names.length);
      assert.deepEqual(primary, names.map((name, i) =>
        [name, i === index, i === index ? state : null]), route + ' primary');
      await page.locator('[data-dsg-docs]').press('Enter');
      const target = drawerTargets.get(route);
      const focus = target ?? 0;
      await page.locator('[data-dsg-docs-drawer] a').nth(focus).focus();
      await page.waitForTimeout(500);
      const drawer = await snapshot('drawer', drawerNames.length);
      assert.deepEqual(drawer, drawerNames.map((name, i) =>
        [name, i === focus, i === target ? 'page' : null]), route + ' drawer');
      results.push({route, counts, primary, drawer});
    }
    console.log(JSON.stringify({channel, version: browser.version(), windows: require('node:os').release(), results}));
  } finally { await browser.close(); }
})().catch(err => {console.error(err); process.exitCode = 1;});
