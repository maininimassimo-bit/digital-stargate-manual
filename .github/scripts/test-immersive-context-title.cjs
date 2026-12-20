const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = new URL(process.env.DSG_TEST_BASE_URL || 'http://127.0.0.1:8766/');
(async()=>{
  const browser = await require('playwright')[engine].launch({headless:true,
    ...(process.env.DSG_BROWSER_CHANNEL ? {channel:process.env.DSG_BROWSER_CHANNEL} : {})});
  try {
    const page = await browser.newPage({hasTouch:true,viewport:{width:320,height:480},serviceWorkers:'block'});
    page.setDefaultTimeout(7500);
    await page.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
    for (const route of ['','analytics/dashboard/']) {
      await page.goto(new URL(route,base).href);
      await page.evaluate(()=>document.fonts.ready.then(()=>undefined));
      const button=page.locator('.dsg-full-title');
      assert.equal(await button.count(),1);
      assert(await button.isHidden());
      await page.evaluate(()=>window.scrollTo({top:document.querySelector('main h1').getBoundingClientRect().bottom+scrollY+180,behavior:'instant'}));
      await button.waitFor();
      const title=(await page.locator('[data-md-component="header-topic"]').textContent()).trim();
      assert((await button.getAttribute('aria-label')).includes(title));
      await button.tap();
      const dialog=page.getByRole('dialog',{name:'Titolo completo della pagina'});
      assert.equal(await dialog.locator('p').textContent(),title);
      await dialog.getByRole('button',{name:'Chiudi'}).tap();
      await dialog.waitFor({state:'hidden'});
      await page.setViewportSize({width:720,height:480});
      await button.waitFor({state:'hidden'});
      await page.setViewportSize({width:320,height:480});
      await button.waitFor();
      await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
      await button.waitFor({state:'hidden'});
      console.log(engine,route||'home','touch and resize PASS');
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
