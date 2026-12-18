const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const fs = require('node:fs');
const base = process.env.DSG_TEST_BASE_URL;
const axe = require.resolve('axe-core/axe.min.js');
(async () => {
  const browser = await chromium.launch({channel: process.env.DSG_BROWSER_CHANNEL || undefined});
  const rows = [];
  try {
    const page = await browser.newPage();
    await page.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin
      ? route.continue() : route.abort());
    const client = await page.context().newCDPSession(page);
    await client.send('Accessibility.enable');
    for (const route of ['', 'roadmap/', 'status/', 'documentation/']) {
      await page.goto(base + route, {waitUntil:'domcontentloaded'});
      await page.waitForFunction(() => document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet != null);
      if (route === 'roadmap/') await page.waitForSelector('[data-roadmap-waves] details', {state:'attached'});
      const references = page.locator('[data-dsg-page="status/index.md"] > p > a, .dsg-roadmap-source > a');
      const count = route === 'status/' ? 4 : route === 'roadmap/' ? 1 : 0;
      if (count) {
        assert(await references.count() >= count, route);
        assert(await references.evaluateAll(links => links.every(a => getComputedStyle(a).textDecorationLine.includes('underline'))), route);
      }
      for (const selector of !route ? ['.dsg-hero__trust','.dsg-showcase__media'] : route === 'roadmap/' ? ['.dsg-roadmap-legend'] : []) {
        await page.waitForSelector(selector + '[role="group"][aria-label]', {state:'attached'});
      }
      await page.addScriptTag({path:axe});
      const drawer = page.locator('.md-sidebar--primary');
      const drawerNav = drawer.getByRole('navigation');
      for (const width of [1440, 1100, 390]) {
        await page.setViewportSize({width, height:900});
        await page.waitForTimeout(300);
        const footer = page.locator('.md-footer .md-copyright');
        // Compare an opaque foreground against the lighter end of the footer gradient.
        const contrast = await footer.evaluate(e => {
          const css = getComputedStyle(e);
          if (css.opacity !== '1' || !css.color.startsWith('rgb(')) return 0;
          const luminance = rgb => rgb.map(x => x / 255)
            .map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4)
            .reduce((sum, x, i) => sum + x * [.2126, .7152, .0722][i], 0);
          return (luminance(css.color.match(/\d+/g).map(Number)) + .05) / (luminance([8,23,45]) + .05);
        });
        assert(contrast >= 4.5, 'Footer text contrast ' + contrast);
        if (route === 'roadmap/' || route === 'status/') {
          const roadmap = route === 'roadmap/';
          const labels = page.locator(roadmap
            ? '.dsg-roadmap-meter__readout small, .dsg-roadmap-overview__stats small, .dsg-roadmap-app .is-governance small'
            : '.dsg-instrument-controls small');
          assert(await labels.count() >= (roadmap ? 6 : 1), route);
          assert(await labels.evaluateAll(els => els.every(e => getComputedStyle(e).opacity === '1')), route);
        }
        const {nodes} = await client.send('Accessibility.getFullAXTree');
        const byRole = role => nodes.filter(n => !n.ignored && n.role.value === role);
        const nav = await page.evaluate(() => {
          const elements = ['.dsg-enterprise-nav__brand', '[data-dsg-docs]', '[data-dsg-search]', '[data-dsg-theme]'];
          return elements.map(sel => {
            const el = document.querySelector(sel);
            return el && el.getClientRects().length ? sel : null;
          });
        });
        const controls = [];
        for (const sel of nav.filter(Boolean)) controls.push((await page.locator(sel).first().ariaSnapshot()).split('\n')[0]);
        const rules = await page.evaluate(async () => {
          const r = await axe.run({runOnly:{type:'rule',values:['landmark-main-is-top-level','landmark-no-duplicate-main','landmark-one-main','landmark-unique','button-name','link-name','label-content-name-mismatch','aria-prohibited-attr','link-in-text-block']}});
          return [...r.violations, ...r.incomplete.filter(v => ['aria-prohibited-attr','link-in-text-block'].includes(v.id))].map(v => [v.id,v.nodes.map(n => n.target.join(' ')).slice(0,4)]);
        });
        const row = {route, width, mains:byRole('main').length, navigation:byRole('navigation').length, sidebar:await drawerNav.count(), controls,rules};
        rows.push(row);
        console.log(route || '/', width, row.mains, row.navigation, row.sidebar, JSON.stringify(controls.slice(0,2)), JSON.stringify(rules));
        if (width === 390) {
          await page.locator('.md-header__button[for="__drawer"]').click({timeout:5000});
          await page.waitForFunction(() => document.getElementById('__drawer').checked);
          row.openSidebar = await drawerNav.count();
          row.hiddenBranches = await drawer.locator('.md-nav__toggle:not(:checked) ~ .md-nav').evaluateAll(
            elements => elements.filter(el => getComputedStyle(el).visibility === 'visible').length);
          if (!route) {
            await drawer.locator('#__nav_2_label').click({timeout:5000});
            await page.waitForFunction(() => document.getElementById('__nav_2').checked);
            row.expanded = await drawerNav.count();
            await drawer.locator('.md-nav__title[for="__nav_2"]').click({timeout:5000});
            await page.waitForFunction(() => !document.getElementById('__nav_2').checked);
            row.collapsed = await drawerNav.count();
          }
          await page.locator('.md-overlay[for="__drawer"]').click({position:{x:375,y:120},timeout:5000});
          await page.waitForFunction(() => !document.getElementById('__drawer').checked);
          row.closedAgain = await drawerNav.count();
        }
      }
    }
    if (process.env.DSG_AX_OUTPUT) fs.writeFileSync(process.env.DSG_AX_OUTPUT, JSON.stringify(rows,null,2)+'\n');
    for (const row of rows) {
      const context = JSON.stringify(row);
      assert.equal(row.mains, 1, context);
      assert.deepEqual(row.rules, [], context);
      if (row.width < 1200) assert.equal(row.sidebar, 0, context);
      if (row.width === 390) {
        assert(row.openSidebar > 0 && !row.hiddenBranches && row.closedAgain === 0, context);
        if (!row.route) assert(row.expanded > row.openSidebar && row.collapsed === row.openSidebar, context);
      } else {
        assert.match(row.controls[0], /link "Digital StarGate Manciano Observatory · Home"/, context);
        assert.match(row.controls[1], /button "Esplora"/, context);
      }
    }
    console.log('PASS: landmarks, names, open and closed navigation');
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
