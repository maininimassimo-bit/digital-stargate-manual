const assert=require('node:assert/strict');
const fs=require('node:fs');
const playwright=require('playwright');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';
(async()=>{
 const browser=await playwright[engine].launch({headless:true,...(process.env.DSG_BROWSER_CHANNEL?{channel:process.env.DSG_BROWSER_CHANNEL}:{})});
 try{
  const page=await browser.newPage(),original=JSON.parse(fs.readFileSync('docs/data/observation-planner-f9-current-night.json'));
  // Exercise expiry/recovery with certain synthetic weather; live uncertainty is tested separately.
  original.hourly.forEach(row=>{row.weather.precipitationUncertain=false;});
  // Keep the full night aligned with its hourly samples for every import cycle.
  const run=Date.parse(original.nightWindow.toUtcExclusive)-19*3600000, now=run+18*3600000-120000;
  original.forecast.runInitialisationUtc=new Date(run).toISOString();
  original.forecast.retrievedAtUtc=original.generatedAtUtc=new Date(now).toISOString();
  await page.clock.install({time:now});let fixture=structuredClone(original), requests=0;
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const projection=r=>r.url().includes('/data/observation-planner-f9-current-night.json');
  let hold=null, damaged=false;
  await page.route('**/*',async r=>{
   if(projection(r.request())){
     requests++;
     const json=structuredClone(fixture);
     if(hold)await hold;
     if(damaged){
       const body=Buffer.from(JSON.stringify({...json,comment:'BYTE_MARKER'}));
       body[body.indexOf('BYTE_MARKER')]=0xff;
       return r.fulfill({contentType:'application/json',body});
     }
     return r.fulfill({json});
   }
   return new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort();
  });
  await page.goto(base+'observation-planner/');await page.waitForSelector('#dsg-f9-status');
  assert.match(await page.locator('.dsg-op-refresh-status').innerText(),/valido fino/);
  const live=page.locator('[role="status"][data-f9-refresh-state]');
  assert.match(await live.innerText(),/Previsione disponibile/);
  const heading=page.locator('[data-observation-planner-f9] h2').first();
  const status=page.locator('#dsg-f9-status');
  await status.focus();
  const expired=page.waitForResponse(projection);
  await page.clock.fastForward(120001);
  await (await expired).finished();
  await page.waitForFunction(()=>document.querySelector('[data-observation-planner-f9]').textContent.includes('forecast non corrente'));
  assert.equal(await page.locator('#dsg-f9-results').count(),0,'stale advisory removed');
  assert.equal(await page.locator('[data-weather-sky]').getAttribute('data-sky-state'),'unknown');
  assert(await heading.evaluate(el=>el===document.activeElement),'Expiry must focus the unavailable heading');
  assert.match(await live.innerText(),/Previsione non disponibile/);
  await live.evaluate(el=>{
    window.noticeChanges=0;
    new MutationObserver(()=>window.noticeChanges++).observe(el,{childList:true,subtree:true,characterData:true});
  });
  const repeat=page.waitForResponse(projection);
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await (await repeat).finished();
  await page.waitForTimeout(250);
  assert.equal(await page.evaluate(()=>window.noticeChanges),0,'Repeated failure announced again');
  // New publication becomes available without reload; clock/fixtures never reach production.
  fixture=structuredClone(original);
  fixture.forecast.runInitialisationUtc=new Date(run+12*3600000).toISOString();
  fixture.forecast.retrievedAtUtc=fixture.generatedAtUtc=new Date(now+120001).toISOString();
  await page.clock.fastForward(300001);await page.waitForSelector('#dsg-f9-status');
  assert.notEqual(await page.locator('[data-weather-sky]').getAttribute('data-sky-state'),'unknown');
  assert(await heading.evaluate(el=>el===document.activeElement),'Recovery lost focus on the planner heading');
  assert.match(await heading.textContent(),/Planner della notte corrente/);
  assert.match(await live.innerText(),/Previsione disponibile/);
  assert.equal(await page.evaluate(()=>window.noticeChanges),1,'Recovery must update status once');
  assert(await heading.evaluate(el=>el.tabIndex===-1 && el.getBoundingClientRect().top>=0 &&
    el.getBoundingClientRect().bottom<=innerHeight),'Recovered heading must remain visible');
  // Keep the heading focused across another valid render. Moving to a
  // separate control during a later request must override that choice.
  const pause=page.locator('[data-f9-pause]');
  const visibility=()=>page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  const firstHeading=await heading.elementHandle();
  fixture.generatedAtUtc=fixture.forecast.retrievedAtUtc=new Date(now+240001).toISOString();
  await visibility();
  await page.waitForFunction(el=>!el.isConnected,firstHeading);
  assert(await heading.evaluate(el=>el===document.activeElement),'Repeated refresh lost the heading');
  const secondHeading=await heading.elementHandle();
  fixture.generatedAtUtc=fixture.forecast.retrievedAtUtc=new Date(now+300001).toISOString();
  let unblock;
  hold=new Promise(resolve=>{unblock=resolve;});
  const pending=page.waitForRequest(projection);
  await visibility();
  await pending;
  await pause.focus();
  hold=null;
  unblock();
  await page.waitForFunction(el=>!el.isConnected,secondHeading);
  assert(await pause.evaluate(el=>el===document.activeElement),'Refresh stole focus from pause');
  // Hold a changed publication while the user chooses a filter. The old
  // select already has that value, so wait for its replacement before testing.
  const filter=page.locator('#dsg-f9-status');
  const old=await filter.elementHandle();
  fixture.generatedAtUtc=fixture.forecast.retrievedAtUtc=new Date(now+420001).toISOString();
  let release;
  hold=new Promise(resolve=>{release=resolve;});
  const before=requests, started=page.waitForRequest(projection);
  await page.clock.fastForward(300001);
  await started;
  await filter.selectOption('NOT_YET_ACQUIRED');
  await filter.focus();
  const published=page.waitForResponse(projection);
  hold=null;
  release();
  const response=await published;
  assert.equal(response.status(),200);
  assert.equal((await response.json()).generatedAtUtc,fixture.generatedAtUtc);
  await page.waitForFunction(el=>!el.isConnected,old);
  await filter.waitFor();
  assert.equal(requests,before+1,'poll checked the published projection once');
  const result=await filter.evaluate(el=>({value:el.value,focus:document.activeElement===el}));
  console.log(engine,JSON.stringify(result));
  assert.deepEqual(result,{value:'NOT_YET_ACQUIRED',focus:true});
  await pause.focus();
  await page.keyboard.press('Space');
  assert.match(await page.locator('[data-f9-refresh-state]').textContent(),/sospesi/);
  const frozen=requests;
  await page.clock.fastForward(300001);
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  assert.equal(requests,frozen);
  assert.equal(await filter.inputValue(),'NOT_YET_ACQUIRED');
  damaged=true;
  const corruptResponse=page.waitForResponse(projection);
  await pause.click();
  await (await corruptResponse).finished();
  await page.waitForSelector('#dsg-f9-results',{state:'detached',timeout:3000});
  assert.equal(await page.locator('[data-weather-sky]').getAttribute('data-sky-state'),'unknown');
  assert.match(await page.locator('[data-observation-planner-f9]').textContent(),/UTF-8 non valida/);
  damaged=false;
  await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
  await filter.waitFor({timeout:3000});
  await pause.click();
  const afterRecovery=requests;
  console.log(engine,'PASS invalid UTF-8 rejected, valid projection restored');
  const remaining=Date.parse(fixture.nightWindow.toUtcExclusive)-await page.evaluate(()=>Date.now());
  assert(remaining>0);
  await page.clock.fastForward(remaining+10);
  await page.waitForSelector('#dsg-f9-results',{state:'detached'});
  assert.equal(await page.locator('[data-weather-sky]').getAttribute('data-sky-state'),'unknown');
  assert.equal(requests,afterRecovery);
  assert.match(await live.innerText(),/Previsione non disponibile/);
  assert.match(await live.innerText(),/sospesi/);
  const resumed=page.waitForResponse(projection);
  await pause.click();
  await (await resumed).finished();
  assert.equal(requests,afterRecovery+1);
  assert.equal(await page.locator('#dsg-f9-results').count(),0);
  assert.deepEqual(errors,[]);
  console.log(engine,'PASS expiry focus, recovery, repeated refresh and external control');
  console.log('PASS: exact expiry removes stale panels/sky, automatic recovery after publication, displayed validity, filter preservation.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
