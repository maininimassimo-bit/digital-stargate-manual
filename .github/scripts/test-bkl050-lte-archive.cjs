const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE || 'chromium';
const base=process.env.DSG_TEST_BASE_URL;
(async()=>{
  const browser=await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    const page=await browser.newPage({viewport:{width:320,height:800}});
    await page.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
    const root=base+'operations/lte-manciano-2026-12-17/';
    await page.goto(root);
    for(const [slug,count] of [['audit-v11',6],['relazione-v10',7],['riepilogo-v10',5]]){
      const url=root+slug+'/';
      assert(await page.locator('article table a').evaluateAll((as,target)=>as.some(a=>a.href===target),url));
      await page.goto(url);
      const section=page.locator('[data-lte-transcript]');
      await section.waitFor();
      const tables=section.getByRole('table');
      assert.equal(await tables.count(),count);
      let scrolled=0;
      for(let i=0;i<count;i++){
        const table=tables.nth(i);
        const region=section.getByRole('region').nth(i);
        const name=await table.locator('caption').textContent();
        assert.equal(await region.getByRole('table',{name,exact:true}).count(),1);
        assert(await table.getByRole('rowheader').count()>0);
        await region.focus();
        if(await region.evaluate(r=>r.scrollWidth>r.clientWidth)){
          await page.keyboard.press('ArrowRight');
          await page.waitForFunction(()=>document.activeElement.scrollLeft>0);
          scrolled++;
        }
        await page.keyboard.press('Tab');
        assert(await region.evaluate(r=>r!==document.activeElement));
      }
      console.log(engine,slug,count,scrolled,await page.evaluate(()=>document.documentElement.scrollWidth));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await page.goto(root);
    }
    console.log(engine,'PASS');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
