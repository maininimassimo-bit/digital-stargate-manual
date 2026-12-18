const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE || 'chromium';
const base=process.env.DSG_TEST_BASE_URL;
(async()=>{
  const browser=await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    const page=await browser.newPage({viewport:{width:320,height:800}});
    await page.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
    await page.goto(base+'operations/lte-manciano-2026-12-17/profili/');
    const profiles=page.locator('article details:has(table)');
    assert.equal(await profiles.count(),19);
    for(let i=0;i<19;i++){
      const group=profiles.nth(i),summary=group.locator('summary');
      await summary.focus();
      await page.keyboard.press('Enter');
      const region=group.getByRole('region');
      await region.waitFor();
      await page.keyboard.press('Tab');
      console.log(engine,i,await region.evaluate(r=>[r===document.activeElement,r.clientWidth,r.scrollWidth,document.documentElement.scrollWidth,r.firstElementChild.className]));
      assert(await region.evaluate(r=>r===document.activeElement && r.clientWidth<r.scrollWidth));
      await page.keyboard.press('ArrowRight');
      await page.waitForFunction(()=>document.activeElement.scrollLeft>0);
      assert.equal(await group.getByRole('rowheader').count(),81);
      assert.equal(await group.getByRole('columnheader').count(),i===7?10:8);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await summary.press('Enter');
    }
    console.log(engine,'PASS');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
