const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';
(async()=>{
 const browser=await require('playwright')[engine].launch({headless:true,channel:process.env.DSG_BROWSER_CHANNEL||undefined});
 try{
   const page=await browser.newPage({viewport:{width:390,height:900}});
   await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
   let expectedTransfer;
   if(process.env.DSG_VERIFY_DEPLOYED==='1'){
     const {projectCatalogPackages}=await import('./session-package-transfer.mjs');
     const source=JSON.parse(require('node:fs').readFileSync('docs/data/scientific-session-catalog.json','utf8'));
     expectedTransfer=await projectCatalogPackages('.',source);
   }
   const [{data:latest},{data:catalog,response:catalogResponse},{data:summary}]=
     await require('./bkl050-observe-feeds.cjs')(page.request,base,undefined,expectedTransfer);
   if(expectedTransfer)console.log('Verified published transfer receipts',expectedTransfer.records.length);
   const {session_id:id,metrics:m}=latest;
   const fields=['sessionId','target','lightStarted','lightCompleted','integrationHours','rmsTotalArcsec','severity'];
   const sessions=catalog.sessions.map(s=>Object.fromEntries(fields.filter(k=>Object.hasOwn(s,k)).map(k=>[k,s[k]])));
   assert.deepEqual(summary,{sessions},'Home summary differs from complete catalog');
   console.log('Verified all home session fields',sessions.length);
   const matches=catalog.sessions.filter(s=>s.sessionId===id);
   assert.equal(matches.length,1,'Latest session must occur exactly once in the catalog');
   const session=matches[0];
   assert([session.lightStarted,session.lightCompleted].some(v=>Number.isSafeInteger(v)&&v>0),'Expected an acquisition');
   if(process.env.DSG_VERIFY_DEPLOYED==='1'){
     const fs=require('node:fs');
     const hash=value=>require('node:crypto').createHash('sha256').update(value.replace(/\r\n/g,'\n')).digest('hex');
     // The Pages builder and the verifier can regenerate at different instants.
     const {generated_at:created,...published}=latest;
     const {generated_at:built,...expectedLatest}=JSON.parse(fs.readFileSync('docs/data/realtime/latest-observation.json','utf8'));
     assert(Number.isFinite(Date.parse(created)) && Number.isFinite(Date.parse(built)));
     assert.equal(hash(JSON.stringify(published)),hash(JSON.stringify(expectedLatest)),'Latest observation differs from release');
     console.log('latest observation without generated_at',hash(JSON.stringify(published)));
     const file='data/scientific-session-catalog.json';
     assert.equal(catalogResponse.status(),200,file);
     const digest=hash(await catalogResponse.text());
     assert.equal(digest,hash(fs.readFileSync('docs/'+file,'utf8')),file);
     console.log(file,digest);
     await require('./bkl050-observe-feeds.cjs').scripts(page.request,base,
       path=>fs.readFileSync('docs/'+path,'utf8'));
   }
   const format=(value,digits,suffix)=>Number.isFinite(value)&&value>=0
     ? value.toLocaleString('it-IT',{minimumFractionDigits:digits,maximumFractionDigits:digits})+suffix:'—';
   const expected=[format(m.integration_hours,2,' h'),Number.isSafeInteger(m.completed_frames)?format(m.completed_frames,0,''):'—',format(m.rms_total_arcsec,3,'″')];
   const stopHome = require('./bkl050-home-requests.cjs')(page,base);
   try {
     await page.goto(base);
     await page.waitForSelector('[data-home-snapshot-state="ready"]');
   } catch (error) {
     console.log('BKL050_HOME_REQUESTS '+JSON.stringify(stopHome()));
     const state = await page.evaluate(() => {
       const board = document.querySelector('[data-dsg-home-snapshot]');
       const status = board?.dataset.homeSnapshotState;
       return {
         board: Boolean(board),
         state: ['ready','unavailable'].includes(status) ? status : 'other',
         loading: board?.dataset.homeSnapshotLoading === 'true',
         reload: board?.querySelector('[data-home-refresh]')?.dataset.homeReload === 'true',
         core: typeof window.DSG?.readProjectionJson === 'function'
       };
     }).catch(() => null);
     console.log('BKL050_HOME_STATE '+JSON.stringify(state));
     throw error;
   }
   stopHome();
   await page.waitForFunction(id=>document.querySelector('[data-sky-session]')?.textContent===id,id);
   assert.equal(await page.locator('[data-home-latest-session]').textContent(),id);
   const angle=latest.sky_view?.field_of_view_deg;
   const expectedFov=Number.isFinite(angle) && angle>0 && angle<=180 ? angle : 1.5;
   assert.equal(await page.locator('[data-sky-fov]').textContent(),format(expectedFov,1,'°'));
   console.log('Verified sky panel FOV',expectedFov);
   assert.deepEqual(await page.locator('.dsg-showcase__metrics strong').allTextContents(),expected);
   const detail=await page.locator('[data-home-latest-detail]').textContent();
   const frames=m.completed_frames??session.lightCompleted;
   const integration=format(m.integration_hours??session.integrationHours,2,' h');
   const rms=format(m.rms_total_arcsec??session.rmsTotalArcsec,3,' arcsec');
   const labels=detail.split(' · ');
   assert.equal(labels.at(-4),integration==='—'?'integrazione —':integration);
   assert.equal(labels.at(-3),Number.isSafeInteger(frames)&&frames>=0?format(frames,0,' light'):'light —');
   assert.equal(labels.at(-1),'RMS '+rms);
   await page.goto(base+'status/');
   await page.waitForFunction(id=>document.querySelector('[data-latest-scientific="session-id"]').textContent===id,id);
   const actual=await Promise.all(['integration','frames','rms'].map(key=>page.locator('[data-latest-scientific="'+key+'"]').textContent()));
   assert.deepEqual(actual,expected);
   console.log(engine,id,expected,'PASS');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
