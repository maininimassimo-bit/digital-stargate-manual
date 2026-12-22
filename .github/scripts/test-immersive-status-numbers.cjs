const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';
(async()=>{
 const browser=await require('playwright')[engine].launch({headless:true,channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
   const page=await browser.newPage({viewport:{width:390,height:900}});
   const fresh={observed_at_utc:new Date(Date.now()-1000).toISOString(),quality:'CURRENT',fresh_until_utc:new Date(Date.now()+3600000).toISOString()};
   const signal=data=>({...fresh,data});
   const validId='2026-10-16_2026-10-17';
   let n, damaged=false, identity={schema_version:'1.2',session_id:validId};
   await page.route('**/*',route=>{
     const url=new URL(route.request().url());
     const send=json=>route.fulfill({json,headers:{'Access-Control-Allow-Origin':'*'}});
     if(url.pathname==='/v1/observatory-status')return send({...fresh,schema_version:'1.1',source_instance:'EAGLE30154',systems:{
       weather:{...fresh,state:'AVAILABLE',temperature_c:n,rain_rate_mm_h:n,humidity_pct:0,dew_point_c:-2.5},
       camera:{...fresh,state:'IDLE'}},diagnostics:{camera_temperature_c:n}});
     if(url.pathname==='/v1/eagle-health')return send({...fresh,schema_version:'1.0',host:'EAGLE30154',source_component:'DSG.EagleHostHealthCollector',component:'DSG.EagleHealthPortalProjection',
       summary:{state:'UNAVAILABLE',reason:'TEST'},signals:{
         cpu:signal({model:'TESTCPU',load_pct:n}),memory:signal({available_physical_bytes:n,total_physical_bytes:1073741824,available_ratio:n}),
         storage:signal({logical_disks:[{device_id:'C:',free_bytes:n,size_bytes:1073741824,free_pct:n}]}),
         uptime:signal({uptime_seconds:n}),time_sync:signal({offset_ms:n})}});
     if(damaged && url.pathname.endsWith('/latest-observation.json')){
       const body=Buffer.from(JSON.stringify({...identity,target:{name:'NGC 281'},metrics:{completed_frames:7}}));
       body[body.indexOf('NGC 281')]=0xff;
       return route.fulfill({body,contentType:'application/json'});
     }
     if(url.pathname.endsWith('/latest-observation.json'))return send({...identity,metrics:{integration_hours:n,completed_frames:n,rms_total_arcsec:n}});
     return url.origin===new URL(base).origin?route.continue():route.abort();
   });
   const field=(group,key)=>page.locator('[data-'+group+'="'+key+'"]').first().textContent();
   const obs=k=>field('observatory-status',k),eagle=k=>field('eagle-health',k),science=k=>field('latest-scientific',k);
   for(n of [null,0,' ',false,[],{},'0',0.25]){
     await page.goto(base+'status/');
     await page.waitForFunction(()=>document.querySelector('[data-eagle-health="cpu"]').textContent.includes('TESTCPU')&&document.querySelector('[data-latest-scientific="session-id"]').textContent==='2026-10-16_2026-10-17'&&document.querySelector('[data-observatory-status="weather-state"]').textContent.includes('AVAILABLE'));
     const values=await Promise.all([obs('weather-temperature'),obs('weather-rain'),science('frames'),science('integration'),science('rms'),eagle('memory'),eagle('uptime'),eagle('cpu'),eagle('storage-capacity'),eagle('time-sync'),obs('camera-detail')]);
     console.log(engine,JSON.stringify(n),values.slice(0,7));
     assert.equal(await obs('weather-humidity'),'0,0 %');
     assert.equal(await obs('weather-dew-point'),'-2,5 °C');
     if(n===0||n==='0'){
       assert.deepEqual(values.slice(0,5),['0,0 °C','0,00 mm/h','0','0,00 h','0,000″']);
       assert.match(values[5],/^0 B .*ratio 0,0 %/);
       assert.match(values[6],/^0,00 giorni/);
       assert.equal(values[8],'C: 0 B liberi / 1 GiB (0,0 %)');
       for(const value of [values[7],values[9],values[10]])assert.match(value,/0/);
     }else if(n===0.25){
       assert.equal(values[2],'—');
       assert.match(values[5],/ratio 25,0 %/);
     }else{
       assert.deepEqual(values.slice(0,5),Array(5).fill('—'));
       assert.match(values[5],/^— disponibili .*ratio —/);
       assert.match(values[6],/^— · boot/);
       assert.equal(values[8],'C: — liberi / 1 GiB (—)');
       for(const value of [values[7],values[9],values[10]])assert.doesNotMatch(value,/\d/);
     }
   }
   n=-1;
   await page.goto(base+'status/');
   await page.waitForFunction(()=>document.querySelector('[data-latest-scientific="session-id"]').textContent==='2026-10-16_2026-10-17'&&document.querySelector('[data-observatory-status="weather-state"]').textContent.includes('AVAILABLE'));
   assert.deepEqual(await Promise.all(['frames','integration','rms'].map(science)),['—','—','—']);
   assert.equal(await obs('weather-temperature'),'-1,0 °C');
   n=7;
   damaged=true;
   await page.goto(base+'status/');
   await page.waitForLoadState('networkidle');
   assert.deepEqual(await Promise.all(['session-id','integration','frames','rms'].map(science)),Array(4).fill('\u2014'));
   assert.equal(await obs('weather-temperature'),'7,0 \u00b0C');
   damaged=false;
   await page.goto(base+'status/');
   await page.waitForFunction(id=>document.querySelector('[data-latest-scientific="session-id"]').textContent===id,validId);
   assert.equal(await science('frames'),'7');
   for(identity of [{schema_version:'2.0',session_id:validId},{session_id:validId},
                    {schema_version:'1.2',session_id:[validId]},{schema_version:'1.2',session_id:'TEST'},
                    {schema_version:'1.2',session_id:'2026-02-29_2026-03-01'},
                    {schema_version:'1.2',session_id:'2026-10-15_2026-10-14'}]){
     await page.goto(base+'status/');
     await page.waitForLoadState('networkidle');
     assert.deepEqual(await Promise.all(['session-id','integration','frames','rms'].map(science)),Array(4).fill('—'));
     assert.equal(await obs('weather-temperature'),'7,0 °C');
   }
   console.log(engine,'PASS');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
