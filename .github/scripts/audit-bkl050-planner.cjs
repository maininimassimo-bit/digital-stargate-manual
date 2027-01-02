// Check the projection actually fetched by the published Planner, not a second GET.
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const published='https://maininimassimo-bit.github.io/digital-stargate-manual/';
const path='data/observation-planner-f9-current-night.json';
const maxAge=18*3600000;
function classify(d,view){
  const f=d.forecast;
  assert.equal(d.projectionType,'BKL031_F9_REPEATABLE_CURRENT_NIGHT');
  assert.equal(d.authority,'NONE');
  assert.equal(d.consumerMode,'READ_ONLY');
  assert.equal(f.providerId,'METEOHUB');
  assert.equal(f.upstreamAuthorityId,'ITALIAMETEO_ARPAE');
  assert.equal(f.modelId,'ICON_2I');
  assert.equal(f.freshnessState,'FRESH');
  const times=[f.runInitialisationUtc,f.retrievedAtUtc,d.generatedAtUtc,d.nightWindow.toUtcExclusive];
  assert(times.every(t=>typeof t==='string' && t.endsWith('Z') && Number.isFinite(Date.parse(t))));
  const [run,retrieved,generated,end]=times.map(Date.parse);
  assert(run<=retrieved && retrieved===generated && generated<=view.now && generated-run<=maxAge);
  if(view.now-run>maxAge || view.now>=end){
    assert.equal(view.reason,view.now-run>maxAge?'forecast non corrente o timestamp non valido':'finestra notturna terminata o non valida');
    assert.equal(view.results,0);
    assert.deepEqual(view.samples,[]);
    assert.equal(view.sky,'unknown');
    assert.equal(view.heading,'Planner corrente non disponibile');
    assert(view.status.startsWith('Previsione non disponibile.'));
    return 'expired_hidden';
  }
  assert.equal(view.results,1);
  assert.equal(view.heading,'Planner della notte corrente');
  assert(view.status.startsWith('Previsione disponibile.'));
  assert(d.hourly.length && d.hourly.every(h=>Number.isFinite(Date.parse(h.validAtUtc))));
  const distance=(h,t)=>Math.abs(Date.parse(h.validAtUtc)-t);
  // A sample midpoint can pass between fetch and the DOM check.
  const nearest=t=>d.hourly.reduce((a,b)=>distance(b,t)<distance(a,t)?b:a).validAtUtc;
  assert.equal(view.samples.length,1);
  assert([nearest(view.started),nearest(view.now)].includes(view.samples[0]));
  return 'current';
}
async function inspect(browser,base,fixture,time){
  const page=await browser.newPage({serviceWorkers:'block'});
  try{
    if(fixture)await page.clock.setFixedTime(new Date(time));
    await page.route('**/*',r=>{
      const req=r.request();
      if(!req.url().startsWith(base)||req.method()!=='GET')return r.abort();
      if(fixture && req.url()===base+path)return r.fulfill({json:fixture});
      return r.continue();
    });
    const started=fixture?time:Date.now();
    const [response,html]=await Promise.all([
      page.waitForResponse(r=>r.url()===base+path,{timeout:20000}),
      page.goto(base+'observation-planner/',{waitUntil:'domcontentloaded',timeout:30000})
    ]);
    assert.equal(html.status(),200);
    assert.equal(page.url(),base+'observation-planner/');
    assert.equal(response.status(),200);
    const d=await response.json();
    await page.waitForFunction(()=>document.querySelector('[data-f9-refresh-state]')?.textContent.startsWith('Previsione '),null,{timeout:10000});
    const view=await page.evaluate(started=>({
      started,now:Date.now(),
      reason:document.querySelector('[data-observation-planner-f9] h2 + p')?.innerText,
      heading:document.querySelector('[data-observation-planner-f9] h2')?.innerText,
      results:document.querySelectorAll('#dsg-f9-results').length,
      samples:Array.from(document.querySelectorAll('[data-f9-sample]'),el=>el.dataset.f9Sample),
      sky:document.querySelector('[data-weather-sky]')?.dataset.skyState,
      status:document.querySelector('[role="status"][data-f9-refresh-state]')?.innerText
    }),started);
    return {d,view,outcome:classify(d,view)};
  }finally{await page.close();}
}
async function run(){
  const local=process.argv[2]==='--test';
  const base=local?process.env.DSG_TEST_BASE_URL:published;
  if(local)assert.equal(new URL(base).hostname,'127.0.0.1');
  else assert.equal(process.argv.length,2);
  const browser=await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try{
    if(local){
      const d=require('../../docs/'+path);
      const now=Date.parse(d.generatedAtUtc);
      const fresh=await inspect(browser,base,d,now);
      assert.equal(fresh.outcome,'current');
      const stale=await inspect(browser,base,d,Date.parse(d.forecast.runInitialisationUtc)+maxAge+1);
      assert.equal(stale.outcome,'expired_hidden');
      const ended=structuredClone(d);
      ended.nightWindow.toUtcExclusive=d.generatedAtUtc;
      const atEnd=await inspect(browser,base,ended,now);
      assert.equal(atEnd.outcome,'expired_hidden');
      for(const change of [{reason:'network error'},{results:1},{sky:'clear'},{samples:fresh.view.samples},{status:fresh.view.status}]){
        assert.throws(()=>classify(d,{...stale.view,...change}));
      }
      assert.throws(()=>classify(d,{...fresh.view,samples:['wrong']}));
      assert.throws(()=>classify(d,{...fresh.view,results:0}));
      assert.throws(()=>classify(d,{...fresh.view,now:now-1}));
      assert.throws(()=>classify({...d,authority:'invalid'},fresh.view));
      assert.throws(()=>classify({...d,nightWindow:{toUtcExclusive:d.generatedAtUtc}},fresh.view));
      console.log('PASS current, expired and negative Planner controls');
      return;
    }
    const {d,view,outcome}=await inspect(browser,base);
    console.log('BKL050_PLANNER '+JSON.stringify({outcome,utc:new Date(view.now).toISOString(),
      run:new Date(d.forecast.runInitialisationUtc).toISOString(),end:new Date(d.nightWindow.toUtcExclusive).toISOString()}));
    if(outcome==='expired_hidden' && process.env.GITHUB_ACTIONS==='true')
      console.log('::warning::Planner forecast expired. Current results correctly withheld.');
  }finally{await browser.close();}
}
run().catch(err=>{
  if(process.argv[2]==='--test')console.error(err);
  else console.log('BKL050_PLANNER '+JSON.stringify({outcome:'check_failed',utc:new Date().toISOString()}));
  process.exitCode=1;
});
