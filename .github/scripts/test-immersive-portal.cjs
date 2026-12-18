/* Browser integration regression: same origin assets, no calls to live providers. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require('playwright');
const base = process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/digital-stargate-manual/';
const routes = Object.keys(JSON.parse(fs.readFileSync('overrides/main.html', 'utf8').match(/set scenes = (.+) %}/)[1]));

(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.DSG_BROWSER_CHANNEL ? { channel: process.env.DSG_BROWSER_CHANNEL } : {}) });
  const errors = [];
  async function page(options = {}) {
    const p = await browser.newPage(options);
    p.on('pageerror', error => errors.push(error.message));
    await p.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin ? route.continue() : route.abort());
    await p.route('https://digitalstargate.freeddns.it:23232/current/image.jpg*', route => route.fulfill({ contentType: 'image/jpeg', body: fs.readFileSync('docs/assets/images/osservatorio-hero.jpg') }));
    return p;
  }
  try {
    for (const viewport of [{ width: 1440, height: 1000 }, { width: 390, height: 844 }]) {
      const p = await page({ viewport, colorScheme: 'dark' });
      for (const route of routes) {
        console.log(`Checking ${route} / ${viewport.width}`);
        await p.goto(base + route.replace(/index\.md$/, ''));
        const stage = p.locator('[data-dsg-scene]');
        await stage.scrollIntoViewIfNeeded();
        try { await p.waitForFunction(() => document.querySelector('[data-dsg-scene]').dataset.dsgSceneState === 'ready'); }
        catch (error) { console.error(await stage.getAttribute('data-dsg-scene-state'), await stage.locator('.dsg-scene__status').textContent(), await stage.evaluate(e=>e.getBoundingClientRect().toJSON()), errors); fs.mkdirSync('artifacts',{recursive:true}); await p.screenshot({path:'artifacts/portal-test-failure.png'}); throw error; }
        assert.equal(await p.locator('.md-content h1').count(), 1, route);
        if (route === 'scientific-data-quality/index.md') {
          await p.locator('.dsg-dq-record').first().waitFor();
          const inputs = JSON.parse(fs.readFileSync('docs/data/scientific-data-quality-projection.json','utf8'))
            .assessments.flatMap(item => item.inputEvidence).filter(item => item.dimension === 'GUIDING_STABILITY');
          const rows = p.locator('.dsg-dq-evidence li').filter({hasText:'GUIDING_STABILITY'});
          assert.equal(await rows.count(), inputs.length);
          for (const item of JSON.parse(fs.readFileSync('docs/data/scientific-data-quality-projection.json','utf8')).assessments) {
            const input=item.inputEvidence.find(e=>e.dimension==='GUIDING_STABILITY');
            if(!input)continue;
            const card=p.locator('.dsg-dq-record').filter({hasText:item.sessionId});
            const text=await card.locator('.dsg-dq-evidence li').filter({hasText:'GUIDING_STABILITY'}).textContent();
            const measured=input.evidenceRefs.some(ref=>ref.endsWith('/guiding/temporalCoverage'));
            assert(text.includes(measured ? `copertura temporale ${Number(input.coverage*100).toLocaleString('it-IT',{maximumFractionDigits:2})}%` : 'copertura temporale non disponibile'), text);
            assert(text.includes(' \u00b7 '), 'Evidence separator must remain UTF-8');
            assert.equal(await card.locator('.dsg-dq-method-note').count(),1);
          }
          const qualityText = await p.locator('[data-scientific-data-quality]').textContent();
          assert(qualityText.includes('SHA-256 \u2713'), 'Freshness badge must remain UTF-8');
          assert(qualityText.includes('Apri sessione \u2192'), 'Session links must remain UTF-8');
          assert(!/\u00c2\u00b7|\u00c3\u00a8|\u00e2\u20ac|\u00e2\u2020|\u00e2\u0153/.test(qualityText), 'Corrupted public text');
          if (inputs.length) {
            const explained = p.locator('.dsg-dq-record').filter({has:p.locator('.dsg-dq-coverage-note')}).first();
            await explained.locator('summary').click();
            assert(await explained.locator('.dsg-dq-coverage-note').isVisible());
          } else {
            assert.equal(await p.locator('.dsg-dq-coverage-note').count(), 0);
          }
        }
        assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `Horizontal overflow: ${route} at ${viewport.width}`);
        assert.equal(await stage.locator('canvas').count(), 1);
      }
      await p.close();
      console.log(`PASS: ${routes.length} scene routes at ${viewport.width}px`);
    }
    const p = await page({ viewport: { width: 1440, height: 1000 }, colorScheme: 'light' });
    await p.goto(base + 'status/');
    const stage = p.locator('[data-dsg-scene]');await stage.scrollIntoViewIfNeeded();
    await p.waitForFunction(() => document.querySelector('[data-dsg-scene]').dataset.dsgSceneState === 'ready');
    const bindingSnapshot = () => p.locator('[data-observatory-status], [data-eagle-health], [data-bkl036-score]').allTextContents();
    const before = await bindingSnapshot();
    for (const view of ['exterior', 'top', 'section']) {
      await p.locator(`[data-dsg-scene-view="${view}"]`).click();
      assert.equal(await p.locator(`[data-dsg-scene-view="${view}"]`).getAttribute('aria-pressed'), 'true');
    }
    assert.deepEqual(await bindingSnapshot(), before, 'Visual controls must not change telemetry.');
    await p.locator('[data-dsg-scene-mode]').click();
    assert.equal(await stage.getAttribute('data-dsg-scene-state'), 'essential');
    await p.reload();assert.equal(await p.locator('[data-dsg-scene]').getAttribute('data-dsg-scene-state'), 'essential');
    await p.locator('[data-dsg-scene-mode]').click();await p.waitForFunction(() => document.querySelector('[data-dsg-scene]').dataset.dsgSceneState === 'ready');
    // Rapid teardown/remount must not leave multiple canvases or stale async mounts.
    for(let i=0;i<4;i++) await p.locator('[data-dsg-scene-mode]').click();
    await p.waitForFunction(() => document.querySelector('[data-dsg-scene]').dataset.dsgSceneState === 'ready');
    assert.equal(await p.locator('[data-dsg-scene] canvas').count(),1);
    await p.goto(base+'chapters/01-introduzione/');assert.equal(await p.locator('[data-dsg-scene]').count(),0);
    const trail=p.getByRole('navigation',{name:'Percorso pagina',exact:true});
    assert.equal(await trail.count(),1);
    const heading=p.locator('article h1').first();
    assert.equal(await heading.locator('a.headerlink').count(),1);
    assert.equal(await trail.locator('[aria-current="page"]').textContent(),
      (await heading.textContent()).replace(/¶$/, '').trim());
    assert.equal(await trail.getByRole('link',{name:'Home',exact:true}).evaluate(el=>el.href),base);
    await p.locator('[data-dsg-search]').click();await p.locator('.md-search__input').fill('cupola');
    await p.waitForFunction(()=>document.querySelector('#__search').checked);await p.keyboard.press('Escape');
    assert.equal(await p.locator('#__search').isChecked(),false);
    const reduced=await page({reducedMotion:'reduce'});const requests=[];reduced.on('request',r=>requests.push(r.url()));
    await reduced.goto(base);await reduced.waitForTimeout(500);
    assert(!requests.some(url=>url.includes('/vendor/three-')||url.includes('immersive-renderer')), 'Reduced motion must not download WebGL.');
    const offline=await page();await offline.route('**/assets/vendor/three-*/**',r=>r.abort());await offline.goto(base);
    await offline.goto(base+'mission-control/');await offline.locator('[data-dsg-scene]').scrollIntoViewIfNeeded();
    await offline.waitForFunction(()=>document.querySelector('[data-dsg-scene]').dataset.dsgSceneState==='unavailable');
    await offline.goto(base);assert(await offline.locator('.dsg-domain-card').count()===6);
    const nojs=await page({javaScriptEnabled:false});await nojs.goto(base+'status/');
    assert((await nojs.locator('[data-observatory-status="quality"]').innerText()).includes('UNKNOWN'));
    assert.equal(await nojs.locator('[data-dsg-scene-mode]').isVisible(),false);
    // A dark OS preference must not override an explicit light palette, including
    // the shared design tokens and the preference restored on a fresh document.
    const scientific = await page({ viewport: { width: 1440, height: 1000 }, colorScheme: 'dark' });
    await scientific.goto(base + 'scientific-transient-analysis/');
    await scientific.waitForFunction(() => window.DSGThemeService && document.documentElement.dataset.dsgThemeResolved === 'dark' && document.body.dataset.mdColorScheme === 'slate');
    const themeState = () => scientific.evaluate(() => ({
      material: document.body.dataset.mdColorScheme,
      resolved: document.documentElement.dataset.dsgThemeResolved,
      paper: getComputedStyle(document.body).getPropertyValue('--dsg-paper').trim(),
      preference: window.DSGThemeService.getTheme().preference
    }));
    const darkTheme = await themeState();
    await scientific.locator('[data-dsg-theme]').click();
    await scientific.waitForFunction(() => document.documentElement.dataset.dsgThemeResolved === 'light' && document.body.dataset.mdColorScheme === 'default');
    const lightTheme = await themeState();
    assert.equal(lightTheme.material, 'default');
    assert.equal(lightTheme.preference, 'light');
    assert.notEqual(lightTheme.paper, darkTheme.paper, 'Light theme must replace dark surface tokens.');
    await scientific.reload();
    await scientific.waitForFunction(() => window.DSGThemeService && document.documentElement.dataset.dsgThemeResolved === 'light' && document.body.dataset.mdColorScheme === 'default');
    assert.deepEqual(await themeState(), lightTheme, 'Reload must retain explicit light mode on a dark OS.');
    await scientific.locator('[data-dsg-theme]').click();
    await scientific.waitForFunction(() => document.documentElement.dataset.dsgThemeResolved === 'dark' && document.body.dataset.mdColorScheme === 'slate');
    assert.equal((await themeState()).material, 'slate');
    await scientific.close();
    assert.deepEqual([...new Set(errors)],[]);
    console.log('PASS: light theme, data invariance, view controls, essential preference/remount, document mode, search/Escape, reduced-motion, blocked WebGL and no-JS fallback.');
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
