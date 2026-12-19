const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';
(async()=>{
 const browser=await require('playwright')[engine].launch({headless:true,channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
   const page=await browser.newPage({viewport:{width:390,height:900}});
   const start=Date.UTC(2026,11,18);
   await page.clock.install({time:start});
   await page.clock.pauseAt(start+1000);
   const fresh=ms=>({quality:'CURRENT',fresh_until_utc:new Date(start+1000+ms).toISOString()});
   let parent=8000,child=60000,reads=0,mode="live";
   await page.route('**/*',route=>{
     const url=new URL(route.request().url());
     if(['/v1/observatory-status','/v1/eagle-health'].includes(url.pathname)){
       reads++;
       const json=url.pathname.endsWith('eagle-health')
         ? {...fresh(parent),component:'DSG.EagleHealthPortalProjection',summary:{state:'HEALTHY',score:100,reason:'TEST'},signals:{...Object.fromEntries(['memory','storage','uptime','time_sync'].map(key=>[key,{...fresh(parent),data:{test:true}}])),cpu:{...fresh(child),data:{model:'TESTCPU',load_pct:23}}}}
         : {...fresh(parent),diagnostics:{dome_raw_shutter_status:'TESTOPEN'},systems:{dome:{...fresh(child),state:'OPEN'},weather:{...fresh(child),state:'AVAILABLE',temperature_c:17}},safety:{observed_state:'SAFE'}};
       if(mode==='absent')delete json.quality;
       if(mode==='invalid')json.quality='UNRECOGNIZED';
       if(mode==='degraded' && !json.signals)json.quality='DEGRADED';
       if(json.signals){
         if(mode==='stale')json.quality='STALE';
         if(mode==='missing')delete json.signals.storage;
         if(mode==='offline')return route.abort();
         if(mode==='inconsistent')json.summary.score=50;
       }
       return route.fulfill({json,headers:{'Access-Control-Allow-Origin':'*'}});
     }
     return url.origin===new URL(base).origin?route.continue():route.abort();
   });
   await page.goto(base+'status/');
   const value=key=>page.locator('[data-observatory-status="'+key+'"]').first().textContent();
   const cpu=page.locator('[data-eagle-health="cpu"]').first();
   const ready=async()=>{
     await page.waitForFunction(()=>document.querySelector('[data-eagle-health="cpu"]').textContent.includes('TESTCPU')&&document.querySelector('[data-observatory-status="dome-state"]').textContent.includes('OPEN'));
   };
   await ready();
   const expired=async()=>{
     const state=[await value('dome-state'),await value('dome-detail'),await value('weather-temperature'),await cpu.textContent()];
     console.log(engine,state);
     assert.match(state[0],/UNKNOWN/);
     assert.doesNotMatch(state[1],/TESTOPEN/);
     assert.equal(state[2],'—');
     assert.doesNotMatch(state[3],/TESTCPU/);
   };
   const score=()=>page.locator('[data-bkl036-score="status"]').textContent();
   assert.match(await score(),/100\/100/);
   await page.clock.fastForward(8001);
   await expired();
   assert.match(await value('safety-state'),/UNKNOWN/);
   assert.equal(reads,2);
   parent=120000;child=21000;
   await page.clock.fastForward(7000);
   await ready();
   const pause=page.locator('[data-status-pause]');
   await pause.focus();
   await page.keyboard.press('Space');
   await page.clock.fastForward(6000);
   await expired();
   assert.match(await score(),/UNAVAILABLE/);
   await page.clock.fastForward(15001);
   assert.equal(reads,4);
   child=120000;
   await page.keyboard.press('Space');
   await ready();
   assert.equal(reads,6);
   assert.match(await score(),/100\/100/);
   const waitText=(selector,part)=>page.waitForFunction(([selector,part])=>document.querySelector(selector).textContent.includes(part),[selector,part]);
   for(const [scenario,reason] of [['missing','REQUIRED_SIGNAL_NOT_CURRENT'],['inconsistent','INCONSISTENT_SCORE'],['stale','STALE_PROJECTION']]){
     mode=scenario;
     await page.clock.fastForward(15001);
     await waitText('[data-bkl036-score="reason"]',reason);
     assert.match(await score(),/UNAVAILABLE/);
   }
   mode='offline';
   await page.clock.fastForward(15001);
   await waitText('[data-bkl036-score="source"]','non-live');
   await waitText('[data-bkl036-score="domains"]','/7');
   mode='live';
   parent=child=150000;
   await page.clock.fastForward(15001);
   await waitText('[data-bkl036-score="status"]','100/100');
   parent=child=300000;
   for(const scenario of ['absent','invalid']){
     mode=scenario;
     await page.clock.fastForward(15001);
     await waitText('[data-bkl036-score="reason"]','UNKNOWN_QUALITY');
     await waitText('[data-observatory-status="quality"]','UNKNOWN');
     await expired();
     assert.match(await value('safety-state'),/UNKNOWN/);
     assert.match(await score(),/UNAVAILABLE/);
     assert.match(await page.locator('[data-eagle-health="quality"]').first().textContent(),/UNKNOWN/);
     mode='degraded';
     await page.clock.fastForward(15001);
     await ready();
     assert.match(await value('quality'),/DEGRADED/);
     assert.match(await score(),/100\/100/);
   }
   console.log(engine,'PASS');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
