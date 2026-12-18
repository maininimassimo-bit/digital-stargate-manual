const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';
(async()=>{
 const browser=await require('playwright')[engine].launch({headless:true,channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
   const page=await browser.newPage({viewport:{width:390,height:900}});
   await page.clock.install();
   const counts=[0,0];
   let fullReads=0;
   await page.route('**/*',route=>{
     const url=new URL(route.request().url());
     if(url.origin!==new URL(base).origin)return route.abort();
     if(url.pathname.endsWith('/scientific-session-catalog.json'))fullReads++;
     if(url.pathname.endsWith('/home-session-summary.json'))counts[0]++;
     if(url.pathname.endsWith('/latest-observation.json'))counts[1]++;
     return route.continue();
   });
   await page.goto(base);
   const idle=async()=>{
     await page.waitForSelector('[data-dsg-home-snapshot][data-home-snapshot-loading="false"]');
     await page.waitForSelector('[data-latest-sky-refresh]:enabled');
   };
   await idle();
   const pause=page.locator('[data-home-pause]');
   const tick=async()=>{await page.clock.fastForward(60001);await idle();};
   const before=counts.slice();
   await tick();
   console.log(engine,'minute',counts.map((n,i)=>n-before[i]),'pause controls',await pause.count());
   assert.deepEqual(counts,[before[0]+1,before[1]+2]);
   assert.equal(await pause.count(),2);
   await pause.first().focus();
   await page.keyboard.press('Space');
   const frozen=counts.slice();
   await tick();
   await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
   await idle();
   assert.deepEqual(counts,frozen);
   assert.equal(await pause.last().textContent(),'Riprendi aggiornamenti home');
   await page.locator('[data-home-refresh]').click();
   await idle();
   assert.deepEqual(counts,[frozen[0]+1,frozen[1]+1]);
   await page.locator('[data-latest-sky-refresh]').click();
   await idle();
   assert.deepEqual(counts,[frozen[0]+1,frozen[1]+2]);
   await tick();
   assert.deepEqual(counts,[frozen[0]+1,frozen[1]+2]);
   await pause.last().click();
   await idle();
   assert.deepEqual(counts,[frozen[0]+2,frozen[1]+4]);
   assert.equal(await pause.first().textContent(),'Sospendi aggiornamenti home');
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.equal(fullReads,0,'Home must not download the full catalog');
   assert.equal(await page.locator('[data-dsg-home-snapshot]').getAttribute('data-home-snapshot-state'),'ready');
   console.log(engine,'PASS');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
