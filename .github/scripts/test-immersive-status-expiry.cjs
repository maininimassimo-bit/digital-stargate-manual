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
   const fresh=ms=>({observed_at_utc:new Date(start).toISOString(),quality:'CURRENT',fresh_until_utc:new Date(start+1000+ms).toISOString()});
   const backups=[];
   let parent=8000,child=60000,reads=0,mode="live";
   await page.route('**/*',route=>{
     const url=new URL(route.request().url());
     const fallback=(mode==='slowFallback'||mode.startsWith('utf8')||mode.startsWith('identity')) && /\/data\/realtime\/(observatory-status|eagle-health)\.json$/.test(url.pathname);
     if(fallback || ['/v1/observatory-status','/v1/eagle-health'].includes(url.pathname)){
       if(mode==='slowFallback' && !fallback)return route.abort();
       reads++;
       const json=url.pathname.includes('eagle-health')
         ? {...fresh(parent),schema_version:'1.0',host:'EAGLE30154',source_component:'DSG.EagleHostHealthCollector',component:'DSG.EagleHealthPortalProjection',summary:{state:'HEALTHY',score:100,reason:'ALL_REQUIRED_SIGNALS_HEALTHY'},signals:{memory:{...fresh(parent),data:{available_ratio:0.6}},
           storage:{...fresh(parent),data:{logical_disks:[{device_id:'C:',free_pct:20},{device_id:'D:',free_pct:31}]}},
           uptime:{...fresh(parent),data:{uptime_seconds:0}},
           time_sync:{...fresh(parent),data:{last_successful_sync_utc:new Date(start).toISOString()}},cpu:{...fresh(child),data:{model:'TESTCPU',load_pct:23}}}}
         : {...fresh(parent),diagnostics:{dome_raw_shutter_status:'TESTOPEN'},schema_version:'1.1',source_instance:'EAGLE30154',systems:{dome:{...fresh(child),state:'OPEN'},weather:{...fresh(child),state:'AVAILABLE',temperature_c:17}},safety:{observed_state:'SAFE'}};
       if(mode.startsWith('identity')){
         if(fallback)backups.push(json.signals?'eagle':'weather');
         json.observed_at_utc=new Date(start+30000).toISOString();
         if(json.signals && (mode==='identityHealthyReason'||(mode==='identityReasonBackup' && !fallback)))json.summary.reason='THRESHOLD_EXCEEDED';
         if(json.signals && mode==='identityDegradedReason')json.summary={state:'DEGRADED',score:50,reason:'ALL_REQUIRED_SIGNALS_HEALTHY'};
         if(json.signals && mode==='identityHost')json.host='OTHER';
         if(json.signals && mode==='identitySource')delete json.source_component;
         if(!json.signals && mode==='identityStation')json.source_instance='OTHER';
         if(mode==='identitySchema' && !fallback){
           json.schema_version='2.0';
           json.observed_at_utc=new Date(start+40000).toISOString();
         }
       }
       if(mode.startsWith('utf8')){
         if(fallback)backups.push(json.signals?'eagle':'weather');
         json.observed_at_utc=new Date(start+30000).toISOString();
         const affected=mode==='utf8Both' || (json.signals ? ['utf8Eagle','utf8BackupEagle'].includes(mode) : ['utf8Backup','utf8Weather'].includes(mode));
         if(affected && (!fallback || !mode.startsWith('utf8Backup'))){
           const body=Buffer.from(JSON.stringify({...json,comment:'invalid-marker'}));
           body[body.indexOf('invalid-marker')]=0xff;
           return route.fulfill({body,contentType:'application/json',headers:{'Access-Control-Allow-Origin':'*'}});
         }
       }
       if(mode==='advanceDome' && !json.signals)json.observed_at_utc=new Date(start+10000).toISOString();
       if(mode==='advanceEagle' && json.signals)json.observed_at_utc=new Date(start+20000).toISOString();
       const sample=json.signals?.cpu||json.systems?.dome;
       if(mode==='signalOlder')sample.observed_at_utc=new Date(start-30000).toISOString();
       if(mode==='signalMissing')delete sample.observed_at_utc;
       if(mode==='signalInvalid')sample.observed_at_utc='2026-02-31T12:00:00Z';
       if(mode==='signalFuture')sample.observed_at_utc=new Date(start+1000000).toISOString();
       if(mode==='older')json.observed_at_utc=new Date(start-30000).toISOString();
       if(mode==='missingTime')delete json.observed_at_utc;
       if(mode==='badTime')json.observed_at_utc='2026-02-31T12:00:00Z';
       if(mode==='future')json.observed_at_utc=new Date(start+800000).toISOString();
       if(mode==='absent')delete json.quality;
       if(mode==='invalid')json.quality='UNRECOGNIZED';
       if(mode==='degraded' && !json.signals)json.quality='DEGRADED';
       if(mode==='beforeSlow'){
         if(json.signals)json.signals.cpu.data.model='BASECPU';
         else json.diagnostics.dome_raw_shutter_status='BASEOPEN';
       }
       if(mode==='slow' || (fallback && mode==='slowFallback'))json.delayForTest=true;
       if(mode==='newer'){
         if(json.signals)json.summary={state:'DEGRADED',score:50,reason:'THRESHOLD_EXCEEDED'};
         else {json.systems.dome.state='CLOSED';json.safety.observed_state='UNSAFE';}
       }
       if(mode==='invalidDate')json.fresh_until_utc='2028-02-31T12:00:00Z';
       if(mode==='noZone')json.fresh_until_utc='2028-01-01T12:00:00';
       if(mode==='numeric')json.fresh_until_utc=Date.UTC(2028,0,1);
       if(mode==='invalidChild'){
         for(const child of Object.values(json.signals||json.systems))child.fresh_until_utc='2027-02-29T12:00:00Z';
       }
       if(mode==='leap')json.fresh_until_utc='2028-02-29T12:00:00.1234567+01:00';
       if(json.signals){
         const s=json.signals;
         if(mode==='nullCpu')s.cpu.data.load_pct=null;
         if(mode==='invalidRatio')s.memory.data.available_ratio=1.1;
         if(mode==='negativeUptime')s.uptime.data.uptime_seconds=-1;
         if(mode==='noD')s.storage.data.logical_disks.pop();
         if(mode==='duplicated')s.storage.data.logical_disks.push({device_id:'D:',free_pct:0});
         if(mode==='lowStorage')s.storage.data.logical_disks[0].free_pct=19;
         if(mode==='badSync')s.time_sync.data.last_successful_sync_utc=new Date(start+1800000).toISOString();
         if(mode==='zero'){
           s.cpu.data.load_pct=0;
           s.memory.data.available_ratio=0;
           s.storage.data.logical_disks[1].free_pct=0;
           json.summary={state:'DEGRADED',score:50,reason:'THRESHOLD_EXCEEDED'};
         }
         if(mode==='stale')json.quality='STALE';
         if(mode==='missing')delete json.signals.storage;
         if(mode==='offline')return route.abort();
         if(mode==='inconsistent')json.summary.score=50;
       }
       return route.fulfill({json,headers:{'Access-Control-Allow-Origin':'*'}});
     }
     return url.origin===new URL(base).origin?route.continue():route.abort();
   });
   await page.addInitScript(()=>{
     const read=Response.prototype.arrayBuffer;
     window.delayed=[];
     Response.prototype.arrayBuffer=async function(){
       const result=await read.call(this);
       if(new TextDecoder().decode(result).includes('"delayForTest":true'))await new Promise(resolve=>window.delayed.push(resolve));
       return result;
     };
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
   parent=child=600000;
   for(const slow of ['slow','slowFallback']){
     // OPEN and TESTCPU can still be visible from the preceding cycle.
     // Wait for this pair before changing the route responses.
     mode='beforeSlow';
     await page.clock.fastForward(15001);
     await waitText('[data-eagle-health="cpu"]','BASECPU');
     await waitText('[data-observatory-status="dome-detail"]','BASEOPEN');
     assert.match(await value('dome-state'),/OPEN/);
     assert.match(await score(),/100\/100/);
     mode=slow;
     await page.clock.fastForward(15001);
     await page.waitForFunction(()=>window.delayed.length===2);
     mode='newer';
     await page.clock.fastForward(15001);
     await page.waitForFunction(()=>document.querySelector('[data-observatory-status="dome-state"]').textContent.includes('CLOSED')&&document.querySelector('[data-bkl036-score="status"]').textContent.includes('50/100'));
     await page.evaluate(()=>window.delayed.splice(0).forEach(release=>release()));
     assert.match(await value('dome-state'),/CLOSED/);
     assert.match(await value('safety-state'),/UNSAFE/);
     assert.match(await score(),/50\/100/);
   }
   for(const scenario of ['invalidDate','noZone','numeric','invalidChild']){
     mode=scenario;
     await page.clock.fastForward(15001);
     await waitText('[data-observatory-status="dome-state"]','UNKNOWN');
     await waitText('[data-bkl036-score="status"]','UNAVAILABLE');
     await expired();
     if(mode!=='invalidChild')assert.match(await value('safety-state'),/UNKNOWN/);
     mode='leap';
     await page.clock.fastForward(15001);
     await ready();
     assert.match(await score(),/100\/100/);
   }
   parent=child=1200000;
   for(const scenario of ['older','missingTime','badTime','future']){
     mode=scenario;
     await page.clock.fastForward(15001);
     await waitText('[data-observatory-status="quality"]','UNKNOWN');
     await waitText('[data-bkl036-score="reason"]','UNKNOWN_QUALITY');
     await expired();
     assert.match(await value('safety-state'),/UNKNOWN/);
     assert.match(await score(),/UNAVAILABLE/);
     mode='live';
     await page.clock.fastForward(15001);
     await ready();
     assert.match(await score(),/100\/100/);
   }
   for(const scenario of ['signalOlder','signalMissing','signalInvalid','signalFuture']){
     mode=scenario;
     await page.clock.fastForward(15001);
     await waitText('[data-observatory-status="dome-state"]','UNKNOWN');
     await waitText('[data-bkl036-score="reason"]','REQUIRED_SIGNAL_NOT_CURRENT');
     assert.doesNotMatch(await value('dome-detail'),/TESTOPEN/);
     assert.match(await value('weather-temperature'),/17/);
     assert.doesNotMatch(await cpu.textContent(),/TESTCPU/);
     assert.match(await score(),/UNAVAILABLE/);
     assert.equal(await page.locator('[data-instrument-type="dome"]').first().getAttribute('data-instrument-state'),'UNKNOWN');
     assert.equal(await page.locator('[data-instrument-type="dial"]').first().getAttribute('data-instrument-value'),'');
     mode='live';
     await page.clock.fastForward(15001);
     await ready();
     assert.match(await score(),/100\/100/);
   }
   for(const scenario of ['nullCpu','invalidRatio','negativeUptime','noD','duplicated','lowStorage','badSync']){
     mode=scenario;
     await page.clock.fastForward(15001);
     await waitText('[data-bkl036-score="reason"]',mode==='lowStorage'?'INCONSISTENT_STORAGE_SCORE':'REQUIRED_SIGNAL_NOT_CURRENT');
     assert.match(await score(),/UNAVAILABLE/);
     await waitText('[data-bkl036-score="domains"]',mode==='lowStorage'?'5/5':'4/5');
     await waitText('[data-eagle-health="summary"]','UNAVAILABLE');
     const label={nullCpu:'CPU load',invalidRatio:'Memoria disponibile',negativeUptime:'Uptime',
       noD:'Storage D:',duplicated:'Storage D:',lowStorage:'Storage C:',badSync:'Windows Time'}[mode];
     const card=page.locator('.dsg-instrument').filter({has:page.getByRole('heading',{name:label,exact:true})});
     assert.equal(await card.getAttribute('data-instrument-tone'),mode==='lowStorage'?'bad':'unknown');
     assert.match(await value('dome-state'),/OPEN/);
     mode='live';
     await page.clock.fastForward(15001);
     await waitText('[data-bkl036-score="status"]','100/100');
   }
   mode='zero';
   await page.clock.fastForward(15001);
   await waitText('[data-bkl036-score="status"]','50/100');
   await waitText('[data-bkl036-score="domains"]','5/5');
   mode='advanceDome';
   await page.clock.fastForward(15001);
   await waitText('[data-observatory-status="observed-at"]',await page.evaluate(t=>new Date(t).toLocaleString('it-IT'),start+10000));
   mode='advanceEagle';
   await page.clock.fastForward(15001);
   await waitText('[data-observatory-status="quality"]','UNKNOWN');
   await waitText('[data-eagle-health="observed-at"]',await page.evaluate(t=>new Date(t).toLocaleString('it-IT'),start+20000));
   assert.match(await score(),/100\/100/);
   mode='advanceDome';
   await page.clock.fastForward(15001);
   await waitText('[data-observatory-status="dome-state"]','OPEN');
   await waitText('[data-bkl036-score="status"]','UNAVAILABLE');
   parent=child=1800000;
   const poll=async scenario=>{
     backups.length=0;
     mode=scenario;
     await page.clock.fastForward(15001);
   };
   await poll('utf8Backup');
   await waitText('[data-observatory-status="transport"]','FALLBACK');
   await ready();
   assert.match(await score(),/100\/100/);
   assert.deepEqual(backups,['weather']);
   await poll('utf8BackupEagle');
   await waitText('[data-eagle-health="source"]','FALLBACK');
   await waitText('[data-observatory-status="transport"]','CLOUD RUN');
   await ready();
   assert.deepEqual(backups,['eagle']);
   await poll('utf8Eagle');
   await waitText('[data-eagle-health="summary"]','NO_CURRENT_SNAPSHOT');
   await waitText('[data-observatory-status="transport"]','CLOUD RUN');
   assert.match(await score(),/UNAVAILABLE/);
   assert.match(await value('weather-temperature'),/17/);
   assert.deepEqual(backups,['eagle']);
   await poll('utf8Weather');
   await waitText('[data-observatory-status="transport"]','UNAVAILABLE');
   await waitText('[data-bkl036-score="status"]','100/100');
   assert.equal(await value('weather-temperature'),'—');
   assert.match(await value('dome-state'),/UNKNOWN/);
   assert.deepEqual(backups,['weather']);
   await poll('utf8Recovery');
   await ready();
   assert.deepEqual(backups,[]);
   await poll('utf8Both');
   await waitText('[data-eagle-health="summary"]','NO_CURRENT_SNAPSHOT');
   await waitText('[data-observatory-status="transport"]','UNAVAILABLE');
   assert.deepEqual(backups.sort(),['eagle','weather']);
   await expired();
   assert.match(await score(),/UNAVAILABLE/);
   await poll('utf8Recovery');
   await ready();
   assert.match(await score(),/100\/100/);
   assert.match(await value('transport'),/CLOUD RUN/);
   console.log(engine,'UTF-8 fallback, channel isolation, unavailability and recovery PASS');
   for(const scenario of ['identityHost','identitySource','identityHealthyReason','identityDegradedReason']){
     await poll(scenario);
     await waitText('[data-eagle-health="summary"]','NO_CURRENT_SNAPSHOT');
     assert.match(await score(),/UNAVAILABLE/);
     assert.doesNotMatch(await cpu.textContent(),/TESTCPU/);
     assert.match(await value('weather-temperature'),/17/);
     assert.deepEqual(backups,['eagle']);
     await poll('identityRecovery');
     await ready();
   }
   await poll('identityReasonBackup');
   await waitText('[data-eagle-health="source"]','FALLBACK');
   await ready();
   assert.match(await score(),/UNAVAILABLE/);
   assert.deepEqual(backups,['eagle']);
   await poll('identityStation');
   await waitText('[data-observatory-status="transport"]','UNAVAILABLE');
   assert.match(await value('dome-state'),/UNKNOWN/);
   assert.match(await value('safety-state'),/UNKNOWN/);
   assert.match(await score(),/100\/100/);
   assert.deepEqual(backups,['weather']);
   await poll('identitySchema');
   await waitText('[data-eagle-health="source"]','FALLBACK');
   await waitText('[data-observatory-status="transport"]','FALLBACK');
   await ready();
   assert.deepEqual(backups.sort(),['eagle','weather']);
   await poll('identityRecovery');
   await waitText('[data-eagle-health="source"]','CLOUD RUN');
   await waitText('[data-observatory-status="transport"]','CLOUD RUN');
   await ready();
   console.log(engine,'PASS identity isolation and recovery');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
