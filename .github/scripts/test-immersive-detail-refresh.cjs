const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';
(async()=>{
 const browser=await require('playwright')[engine].launch({headless:true,channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
   const page=await browser.newPage({viewport:{width:390,height:900}});
   await page.clock.install();
   let reads=0;
   await page.route('**/*',route=>{
     const url=new URL(route.request().url());
     if(url.origin!==new URL(base).origin)return route.abort();
     if(url.pathname.endsWith('/scientific-session-catalog.json'))reads++;
     return route.continue();
   });
   await page.goto(base+'scientific-session-detail/');
   const pause=page.locator('[data-detail-pause]');
   const ready=()=>page.waitForSelector('[data-detail-publication-refresh]:enabled');
   await pause.waitFor();
   await ready();
   const initial=reads;
   assert(initial>0);
   await pause.focus();
   await page.keyboard.press('Space');
   assert.match(await page.locator('[data-detail-pause-state]').textContent(),/sospesi/);
   await page.clock.fastForward(60001);
   await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
   assert.equal(reads,initial);
   for(const selector of ['[data-detail-publication-refresh]','[data-detail-pause]']){
     const response=page.waitForResponse(r=>new URL(r.url()).pathname.endsWith('/scientific-session-catalog.json'));
     await page.locator(selector).click();
     assert.equal((await response).status(),200);
     await ready();
   }
   assert.equal(reads,initial+2);
   assert.match(await page.locator('[data-detail-pause-state]').textContent(),/attivi/);
   console.log(engine,'PASS',initial,reads);
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
