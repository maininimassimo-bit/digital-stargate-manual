const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const base = process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/';
const endpoint = 'https://digitalstargate.freeddns.it:23232/allsky/dsg-live-data.json';
(async () => {
  const browser = await chromium.launch({headless:true, ...(process.env.DSG_BROWSER_CHANNEL ? {channel:process.env.DSG_BROWSER_CHANNEL} : {})});
  try {
    const page = await browser.newPage({viewport:{width:958,height:893}});
    let source = 'valid', stamp = Date.now(), requests = 0;
    await page.clock.install({time:stamp});
    await page.route('**/*', route => {
      if (route.request().url() === endpoint) {
        requests++;
        if (source === 'error') return route.abort();
        const indoor = {source:'Pegasus',location:'Interno cupola',state:'CURRENT',
          measured_at:new Date(stamp).toISOString(),fresh_until:(stamp+180000)/1000,
          temperature_c:10.1,humidity_pct:34};
        if (source === 'invalid') indoor.humidity_pct = 101;
        return route.fulfill({json:{indoor}});
      }
      return new URL(route.request().url()).origin === new URL(base).origin ? route.continue() : route.abort();
    });
    await page.goto(base+'status/');
    const panel = page.locator('[data-dsg-indoor]');
    await page.waitForFunction(() => document.querySelector('[data-dsg-indoor]')?.dataset.dsgIndoorState === 'current');
    assert.match(await panel.innerText(), /Interno cupola.*Pegasus/s);
    assert.match(await panel.innerText(), /10,1 °C/);
    assert.match(await panel.innerText(), /34 %/);
    for (const width of [1440,958,768,390]) {
      await page.setViewportSize({width,height:900});
      const boxes = await panel.evaluate(el => {
        const scene=el.closest('.dsg-scene'), a=el.getBoundingClientRect(), b=scene.getBoundingClientRect();
        const toolbar=scene.querySelector('.dsg-scene__toolbar').getBoundingClientRect();
        const status=scene.querySelector('.dsg-scene__status').getBoundingClientRect();
        return {inside:a.left>=b.left && a.right<=b.right && a.bottom<=b.bottom,
          separate:toolbar.bottom<=status.top && status.bottom<=a.top,
          overflow:document.documentElement.scrollWidth>innerWidth};
      });
      assert(boxes.inside && boxes.separate && !boxes.overflow,JSON.stringify({width,...boxes}));
    }
    // Each refresh schedules its successor only after the previous request settles.
    // Wait for a fresh panel write even if the previous state was already unavailable.
    await page.evaluate(() => {
      const panel = document.querySelector('[data-dsg-indoor]');
      window.indoorWrites = 0;
      new MutationObserver(records => { window.indoorWrites += records.length; })
        .observe(panel, {attributes:true, attributeFilter:['data-dsg-indoor-state']});
    });
    const advance = async (ms, nextSource, expected) => {
      const before = requests;
      const writes = await page.evaluate(() => window.indoorWrites);
      source = nextSource;
      await page.clock.fastForward(ms);
      await page.waitForFunction(({writes,expected,changes}) =>
        window.indoorWrites >= writes + changes && document.querySelector('[data-dsg-indoor]').dataset.dsgIndoorState === expected,
        {writes,expected,changes:ms === 181000 ? 2 : 1});
      assert.equal(requests, before + 1, nextSource);
    };
    // The first jump triggers both the independent expiry deadline and the stale refresh.
    await advance(181000,'valid','unavailable');
    assert.equal(await panel.locator('[data-dsg-indoor-temperature]').innerText(),'—');
    stamp = await page.evaluate(() => Date.now());
    await advance(31000,'invalid','unavailable');
    await advance(31000,'error','unavailable');
    stamp = await page.evaluate(() => Date.now());
    await advance(31000,'valid','current');
    await page.locator('[data-dsg-scene-mode]').click();
    assert(await panel.isVisible());
    assert(requests>1);
    console.log('PASS: indoor values, freshness, invalid/error recovery, four layouts and essential mode.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode=1; });
