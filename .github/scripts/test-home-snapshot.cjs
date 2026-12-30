/* Consumer regression: synthetic projections, no provider or scientific writes. */
const assert=require('node:assert/strict'), fs=require('node:fs'), http=require('node:http');
const engine=process.env.DSG_ENGINE||'chromium';
const fields=['current-package','current-detail','latest-session','latest-detail','session-count','session-totals','session-records','freshness','latest-freshness','refresh-status'];
const html=`<!doctype html><meta charset="utf-8"><section data-dsg-home-snapshot><button data-home-refresh>Aggiorna riepilogo</button>${fields.map(x=>`<p data-home-${x}></p>`).join('')}<a data-home-latest-link></a></section><script src="/javascripts/dsg-enterprise-core.js"></script><script src="/homepage-effects.js"></script>`;
const row=(sessionId,target,lightStarted,lightCompleted,integrationHours)=>({sessionId,target,lightStarted,lightCompleted,integrationHours});
const id='2026-10-14_2026-10-15';
const initial={
 'roadmap.json':{updatedAt:'2026-10-13',currentPackage:'BKL-051',summary:{total:1,completed:0,active:1,planned:0,percentCompleted:0},waves:[{items:[{id:'BKL-051',title:'Ricerca',status:'active'}]}]},
 'home-session-summary.json':{sessions:[row(id,'NGC 281',58,58,9.67),row('2026-09-19_2026-09-20','M27',16,16,2),row('2026-10-15_2026-10-16','UNKNOWN',0,0,0),row('2026-08-10_2026-08-11','M27',0,0,0)]},
 'latest-observation.json':{schema_version:'1.2',session_id:id,generated_at:'2026-10-16T13:15:05+02:00',target:{name:'NGC 281'},metrics:{}}
};
(async()=>{
 let server,browser,payload=structuredClone(initial),fail=false,damaged,requests=0;
 try{
  let attempts=0;
  server=http.createServer((req,res)=>{
   if(req.url.startsWith('/data/')){requests++;res.writeHead(fail?503:200,{'Content-Type':'application/json'});const name=req.url.split('/').at(-1);
     const bytes=Buffer.from(JSON.stringify(payload[name]));
     if(name===damaged)bytes[bytes.indexOf('NGC 281')]=0xff;
     res.end(bytes);}
   else if(req.url==='/javascripts/dsg-enterprise-core.js' && ++attempts===1){res.writeHead(503,{'Content-Type':'text/javascript'});res.end('');}
   else if(req.url==='/javascripts/dsg-enterprise-core.js'){res.setHeader('Content-Type','text/javascript');res.end(fs.readFileSync('docs/javascripts/dsg-enterprise-core.js'));}
   else if(req.url==='/homepage-effects.js'){res.setHeader('Content-Type','text/javascript');res.end(fs.readFileSync('docs/javascripts/homepage-effects.js'));}
   else {res.setHeader('Content-Type','text/html');res.end(html);}
  });
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  browser=await require('playwright')[engine].launch({headless:true,...(process.env.DSG_BROWSER_CHANNEL?{channel:process.env.DSG_BROWSER_CHANNEL}:{})});
  // A projection refresh cannot load a missing core script.
  const isolated=await browser.newPage();
  const base='http://127.0.0.1:'+server.address().port+'/';
  const capture=require('./bkl050-home-requests.cjs')(isolated,base);
  await isolated.goto(base);
  const board=isolated.locator('[data-dsg-home-snapshot]');
  await isolated.waitForSelector('[data-home-snapshot-state="unavailable"]');
  assert.match(await isolated.locator('[data-home-refresh-status]').textContent(),/Ricarica pagina/);
  assert.equal(requests,0);
  assert.equal(attempts,1);
  const core=capture()['javascripts/dsg-enterprise-core.js'];
  console.log('Core 503 event',core);
  assert.equal(core.requests,1);
  assert.equal(core.status,503);
  await isolated.getByRole('button',{name:'Ricarica pagina'}).press('Enter');
  await isolated.waitForSelector('[data-home-snapshot-state="ready"]');
  assert.equal(attempts,2);
  assert.equal(await board.locator('[data-home-latest-session]').textContent(),id);
  assert.equal(await board.locator('[data-home-refresh]').textContent(),'Aggiorna riepilogo');
  await isolated.close();
  console.log('PASS: missing core, explicit keyboard reload, validated recovery');
  const p=await browser.newPage(), errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.clock.install();await p.goto(`http://127.0.0.1:${server.address().port}`);
  const wait=()=>p.waitForFunction(()=>document.querySelector('[data-dsg-home-snapshot]').dataset.homeSnapshotLoading==='false');
  const text=k=>p.locator(`[data-home-${k}]`).textContent();
  const refresh=async()=>{await p.getByRole('button',{name:'Aggiorna riepilogo'}).click();await wait();};
  await wait();
  assert.equal(await text('session-count'),'2 sessioni con LIGHT');
  assert.equal(await text('session-records'),'Catalogo: 4 registrazioni · 2 senza LIGHT');
  assert.equal(await text('session-totals'),'11,67 h · 74 light · 2 target identificati');
  assert.equal(await text('freshness'),'Roadmap aggiornata: 13/10/2026');
  assert.match(await text('latest-freshness'),/Acquisizione: 14\/10\/2026–15\/10\/2026 · Aggiornamento dati: 16\/10\/26, 13:15/);
  const publishedIds=JSON.parse(fs.readFileSync('docs/data/scientific-session-catalog.json','utf8')).sessions.map(s=>s.sessionId);
  assert(publishedIds.length>0);
  assert(await p.evaluate(ids=>ids.every(window.DSG.validSessionId),publishedIds));
  console.log('Valid catalog IDs',publishedIds.length);
  const invalidIds=[undefined,null,42,[id],'2026-02-29_2026-03-01','2026-04-30_2026-04-31',
    '2026-12-01_2026-11-30','0000-01-01_0000-01-02','2026-10-12_2026-10-13\n'];
  for(damaged of ['home-session-summary.json','latest-observation.json']){
    await refresh();
    assert.equal(await text('latest-session'),'UNKNOWN',damaged);
    assert.equal(await text('current-package'),'BKL-051');
    assert.equal(await text('session-count'),'\u2014');
    const saved=damaged;
    damaged=null;
    await refresh();
    assert.equal(await text('latest-session'),id);
    console.log('Rejected damaged UTF-8 and recovered',saved);
  }
  const other=payload['home-session-summary.json'].sessions[1];
  const old=other.sessionId;
  const accepted=[];
  for(const value of invalidIds){
    other.sessionId=value;
    await refresh();
    if(await text('latest-session')!=='UNKNOWN')accepted.push(value);
    assert.equal(await text('current-package'),'BKL-051');
  }
  console.log('Invalid IDs accepted',accepted.length,'of',invalidIds.length);
  assert.equal(accepted.length,0);
  other.sessionId=old;
  for(const value of ['2024-02-29_2024-03-01','2025-12-31_2026-01-01']){
    other.sessionId=value;
    await refresh();
    assert.equal(await text('latest-session'),id);
  }
  other.sessionId=old;
  const latest=payload['latest-observation.json'];
  const sample=payload['home-session-summary.json'].sessions[0];
  for(const schema_version of [undefined,1.2,'2.0']){
    latest.schema_version=schema_version;
    await refresh();
    assert.equal(await text('latest-session'),'UNKNOWN');
    assert.equal(await text('session-count'),'—');
  }
  latest.schema_version='1.2';
  latest.session_id=[id];
  await refresh();
  assert.equal(await text('latest-session'),'UNKNOWN');
  latest.session_id=id;
  await refresh();
  assert.equal(await text('latest-session'),id);
  const target={ra_deg:0,dec_deg:0,epoch:'J2000'};
  latest.target=target;
  latest.metrics={integration_hours:0,completed_frames:0,rms_total_arcsec:0};
  await refresh();
  assert.match(await text('latest-detail'),/RA 00h 00m 00s.*Dec \+00°.*J2000.*0,00 h · 0 light.*RMS 0,000/);
  latest.metrics={integration_hours:false,completed_frames:0.25,rms_total_arcsec:' '};
  latest.target={ra_deg:false,dec_deg:91};
  await refresh();
  console.log('Invalid row',await text('latest-detail'));
  const catalog=payload['home-session-summary.json'];
  catalog.sessions=[row(id,'NGC 281',null,null,null)];
  await refresh();
  console.log('Missing totals',await text('session-totals'),await text('session-count'));
  assert.match(await text('latest-detail'),/Coordinate non disponibili.*integrazione — · light —.*RMS —/);
  assert.match(await text('session-totals'),/^— h · — light/);
  assert.equal(await text('session-count'),'—');
  catalog.sessions=[row(id,'NGC 281',0,0,null)];
  latest.metrics={integration_hours:'0',completed_frames:'0',rms_total_arcsec:'0'};
  await refresh();
  assert.match(await text('latest-detail'),/0,00 h · 0 light.*RMS 0,000/);
  assert.match(await text('session-totals'),/^— h · 0 light/);
  assert.equal(await text('session-count'),'0 sessioni con LIGHT');
  catalog.sessions=[sample];latest.metrics={};
  for(const invalid of [{ra_deg:'0'},{ra_deg:360},{ra_deg:-1},{dec_deg:-91},{epoch:null},{epoch:'B1950'}]){
    latest.target={...target,...invalid};await refresh();
    assert.match(await text('latest-detail'),/Coordinate non disponibili.*9,67 h · 58 light/);
  }
  payload=structuredClone(initial);await refresh();
  // New import must update the entire summary on its timer, without reloading.
  const next='2026-10-16_2026-10-17';
  payload['home-session-summary.json'].sessions.push(row(next,'LDN1320',2,0,0));
  payload['latest-observation.json']={...payload['latest-observation.json'],session_id:next};
  payload['roadmap.json'].updatedAt='2026-10-17';
  await p.clock.runFor(60001);await wait();
  assert.equal(await text('latest-session'),next);
  assert.equal(await text('session-count'),'3 sessioni con LIGHT'); // Failed LIGHT attempts are acquisitions.
  assert.match(await text('session-totals'),/3 target identificati/);
  assert.match(await text('freshness'),/17\/10\/2026/);
  assert.match(await p.locator('[data-home-latest-link]').getAttribute('href'),new RegExp(next));
  // Unknown counters are neither zero nor acquisitions, and totals are explicitly partial.
  payload['home-session-summary.json'].sessions.push(row('2026-10-17_2026-10-18','N/A',null,null,null));
  payload['roadmap.json'].updatedAt=null;payload['latest-observation.json'].generated_at=null;
  await refresh();assert.match(await text('session-records'),/1 con acquisizione non determinabile/);
  assert.match(await text('session-totals'),/3 target identificati · totali parziali/);
  assert.equal(await text('freshness'),'Roadmap aggiornata: —');
  assert.match(await text('latest-freshness'),/Aggiornamento dati: non disponibile/);
  fail=true;await refresh();assert.equal(await text('latest-session'),'UNKNOWN');
  assert.equal(await text('session-count'),'—');assert.match(await p.locator('[data-home-latest-link]').getAttribute('href'),/scientific-session-catalog\/$/);
  fail=false;await refresh();assert.equal(await text('latest-session'),next);
  payload['home-session-summary.json'].sessions[0].lightCompleted=false;
  await refresh();assert.equal(await text('session-count'),'—');
  payload=structuredClone(initial);await refresh();
  // Visibility return refreshes; hidden tabs skip their periodic requests.
  await p.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));});
  const before=requests;await p.clock.runFor(60001);assert.equal(requests,before);
  await p.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,value:false});document.dispatchEvent(new Event('visibilitychange'));});
  await wait();assert.equal(requests,before+3);
  assert.deepEqual(errors,[]);
  console.log('PASS: acquisition/technical/unknown counts, known targets, separate source dates, timer/manual/visibility refresh, partial totals, failure/recovery and invalid counters.');
 }finally{await browser?.close();if(server)await new Promise(r=>server.close(r));}
})().catch(e=>{console.error(e);process.exitCode=1;});
