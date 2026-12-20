const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/digital-stargate-manual/';
(async () => {
  const browser = await require('playwright')[engine].launch({headless:true, channel:process.env.DSG_BROWSER_CHANNEL || undefined});
  try {
    for (const width of [390,1440]) {
      const page = await browser.newPage({viewport:{width,height:900}});
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.origin !== new URL(base).origin) return route.abort();
        if (url.pathname.endsWith('/dsg-enterprise-core.js')) await new Promise(resolve => setTimeout(resolve,300));
        return route.continue();
      });
      await page.goto(base);
      const scripts = await page.locator('script[src^="javascripts/"]').evaluateAll(nodes =>
        nodes.map(n => ({src:n.getAttribute('src'),defer:n.defer,async:n.async})));
      const unexpected = await page.evaluate(() => performance.getEntriesByType('resource')
        .map(e=>new URL(e.name).pathname.split('/').pop())
        .filter(name=>/^(observatory-status|bkl-036-health-score|roadmap|status-instruments|status-dome-view|dome-camera-live|pegasus-indoor)\.js$/.test(name)));
      assert.deepEqual(unexpected,[]);
      assert(scripts.length && scripts.every(s => !s.async));
      if (process.env.DSG_EXPECT_HOME_DEFER === '1') assert(scripts.every(s => s.defer));
      assert.equal(new Set(scripts.map(s => s.src)).size,scripts.length);
      assert.equal(await page.locator('script[src*="/bundle."][defer]').count(),0);
      await page.waitForSelector('[data-dsg-home-snapshot][data-home-snapshot-loading="false"]');
      await page.waitForSelector('[data-latest-sky-refresh]:enabled');
      await page.locator(width < 600 ? '.md-header__button[for="__search"]' : '[data-dsg-search]').click({timeout:5000});
      const input = page.locator('.md-search__input');
      await input.fill('PixInsight');
      await page.locator('.md-search-result__link').first().waitFor({state:'visible'});
      // The worker is now ready. Change the text without moving focus or pressing a key.
      const results = page.locator('.md-search-result__link');
      await input.fill('dsgimpossibilezzzxq123456');
      await results.first().waitFor({state:'detached',timeout:6000});
      assert.equal(await results.count(),0);
      const notifications = await input.evaluate(field=>{
        const events=[];
        const track=e=>events.push(e.bubbles);
        field.addEventListener('keyup',track);
        field.value='PixInsight';
        field.dispatchEvent(new InputEvent('input',{bubbles:true,isComposing:true}));
        const during=events.length;
        field.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}));
        field.removeEventListener('keyup',track);
        return {during,events};
      });
      assert.deepEqual(notifications,{during:0,events:[false]});
      await results.first().waitFor({state:'visible',timeout:6000});
      await page.keyboard.press('Escape');
      assert.deepEqual(errors,[]);
      console.log(engine,width,scripts.length,'PASS');
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(error => {console.error(error);process.exitCode=1;});
