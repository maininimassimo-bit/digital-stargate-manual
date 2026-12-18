const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';
(async()=>{
 const browser=await require('playwright')[engine].launch({headless:true,channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
   const page=await browser.newPage({viewport:{width:390,height:900}});
   await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
   const raw=await page.request.get(base+'data/realtime/latest-observation.json');
   assert.equal(raw.status(),200);
   const {session_id:id,metrics:m}=await raw.json();
   const format=(value,digits,suffix)=>Number.isFinite(value)&&value>=0
     ? value.toLocaleString('it-IT',{minimumFractionDigits:digits,maximumFractionDigits:digits})+suffix:'—';
   const expected=[format(m.integration_hours,2,' h'),Number.isSafeInteger(m.completed_frames)?format(m.completed_frames,0,''):'—',format(m.rms_total_arcsec,3,'″')];
   await page.goto(base);
   await page.waitForSelector('[data-home-snapshot-state="ready"]');
   await page.waitForFunction(id=>document.querySelector('[data-sky-session]')?.textContent===id,id);
   assert.equal(await page.locator('[data-home-latest-session]').textContent(),id);
   assert.deepEqual(await page.locator('.dsg-showcase__metrics strong').allTextContents(),expected);
   const detail=await page.locator('[data-home-latest-detail]').textContent();
   for(const label of [expected[0],expected[1]+' light','RMS '+expected[2].replace('″',' arcsec')]){
     if(!label.includes('—'))assert(detail.includes(label),label);
   }
   await page.goto(base+'status/');
   await page.waitForFunction(id=>document.querySelector('[data-latest-scientific="session-id"]').textContent===id,id);
   const actual=await Promise.all(['integration','frames','rms'].map(key=>page.locator('[data-latest-scientific="'+key+'"]').textContent()));
   assert.deepEqual(actual,expected);
   console.log(engine,id,expected,'PASS');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
