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
   const snapshot=await (await page.request.get(base+'data/scientific-session-catalog.json')).json();
   const bad={...snapshot,sessions:snapshot.sessions.map(s=>({...s,observationDate:'2000-01-01',target:'INVALID-DATE'}))};
   const refreshCatalog=async data=>{
     await page.route('**/scientific-session-catalog.json*',r=>r.fulfill({json:data}),{times:1});
     const response=page.waitForResponse(r=>r.url().includes('scientific-session-catalog.json'));
     await page.clock.fastForward(60001);
     assert.equal((await response).status(),200);
     await ready();
   };
   const status=page.locator('[data-detail-publication-status]');
   const metadata=page.locator('[data-detail-metadata]');
   const previous=await metadata.textContent();
   await refreshCatalog(bad);
   assert.match(await status.textContent(),/Catalogo non disponibile/);
   assert.equal(await metadata.textContent(),previous);
   await refreshCatalog(snapshot);
   assert.match(await status.textContent(),/Catalogo aggiornato/);
   console.log(engine,'PASS detail invalid date and recovery',reads);
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
