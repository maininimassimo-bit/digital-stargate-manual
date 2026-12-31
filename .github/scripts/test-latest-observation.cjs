/* Isolated browser contract: no remote survey/provider or scientific mutation. */
const assert=require('node:assert/strict'),fs=require('node:fs'),http=require('node:http');
const engine=process.env.DSG_ENGINE||'chromium';
const imported=JSON.parse(fs.readFileSync('docs/data/realtime/latest-observation.json','utf8'));
const complete={...imported,target:{name:"Target non disponibile",ra_deg:null,dec_deg:null,epoch:null,coordinate_source:"unavailable"}};
const observed={...complete,session_id:'2026-10-14_2026-10-15',target:{name:'NGC 281',ra_deg:13.10416667,dec_deg:56.565,epoch:'J2000',coordinate_source:'nina-log'}};
const markup=`<!doctype html><html><head><meta charset="utf-8"></head><body><section class="dsg-latest-observation"><button data-latest-sky-refresh>Aggiorna vista astronomica</button><p data-latest-sky-note role="status"></p><div class="dsg-showcase__media"></div><div class="dsg-showcase__content"><h2></h2></div><div class="dsg-showcase__metrics"><strong></strong><strong></strong><strong></strong></div><span data-sky-session></span><span data-sky-survey></span><span data-sky-fov></span><span data-sky-ra></span><span data-sky-dec></span><span data-sky-source></span></section><script src="/dsg-enterprise-core.js"></script><script src="/latest-observation.js"></script></body></html>`;
(async()=>{
 let payload=structuredClone(complete),httpError=false,damaged=false,server,browser;
 try{
  server=http.createServer((req,res)=>{
   if(req.url.startsWith('/data/')){res.writeHead(httpError?503:200,{'Content-Type':'application/json'});const bytes=Buffer.from(JSON.stringify(payload));
     if(damaged)bytes[bytes.indexOf('NGC 281')]=0xff;
     res.end(bytes);}
   else if(req.url==='/dsg-enterprise-core.js'){res.setHeader('Content-Type','text/javascript');res.end(fs.readFileSync('docs/javascripts/dsg-enterprise-core.js'));}
   else if(req.url==='/latest-observation.js'){res.setHeader('Content-Type','text/javascript');res.end(fs.readFileSync('docs/javascripts/latest-observation.js'));}
   else {res.setHeader('Content-Type','text/html');res.end(markup);}
  });
  await new Promise(r=>server.listen(0,'127.0.0.1',r));
  const origin=`http://127.0.0.1:${server.address().port}`;
  browser=await require('playwright')[engine].launch({headless:true,...(process.env.DSG_BROWSER_CHANNEL?{channel:process.env.DSG_BROWSER_CHANNEL}:{})});
  // The viewer's injected CSS resolves relative to the document, not /styles/.
  const nested=await browser.newPage();
  const base=origin+'/digital-stargate-manual/';
  const photoURL=base+'assets/images/osservatorio-hero.jpg';
  const photos=[];
  let release;
  const held=new Promise(resolve=>{release=resolve;});
  await nested.route('**/*',async route=>{
    const url=route.request().url();
    if(url.endsWith('/osservatorio-hero.jpg')) {
      photos.push(url);
      return route.fulfill({contentType:'image/jpeg',body:fs.readFileSync('docs/assets/images/osservatorio-hero.jpg')});
    }
    if(url===base+'data/realtime/latest-observation.json'){
      await held;
      return route.fulfill({json:complete});
    }
    return new URL(url).origin===origin ? route.continue() : route.abort();
  });
  const pending=nested.waitForRequest(base+'data/realtime/latest-observation.json');
  await nested.goto(base,{waitUntil:'domcontentloaded'});
  await pending;
  const background=()=>nested.locator('#dsg-latest-sky').evaluate(el=>getComputedStyle(el).backgroundImage);
  const initialBackground=await background();
  const loaded=nested.waitForResponse(photoURL);
  release();
  assert.equal((await loaded).status(),200);
  assert((await background()).includes(photoURL));
  assert.equal(initialBackground,'none');
  assert.deepEqual(photos,[photoURL]);
  await nested.close();
  console.log('PASS: subpath, no pending photo and one local fallback without coordinates');
  const p=await browser.newPage(),errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await p.addInitScript(()=>{
   window.skyCalls=[];
   window.A={init:Promise.resolve(),aladin(selector,options){window.skyLog=options.log;window.activeFov=options.fov;window.skyCalls.push(['create',options.target]);document.querySelector(selector).textContent='Synthetic survey';return {gotoRaDec(ra,dec){window.skyCalls.push(['goto',ra,dec]);},setFoV(value){window.activeFov=value;},setBaseImageLayer(){if(window.failLayer)throw Error('Synthetic layer failure');}};}};
  });
  await p.clock.install();
  const archiveRequests=[];
  p.on('request',r=>{if(['/cgi-bin/dss_search','/hips-image-services/hips2fits'].includes(new URL(r.url()).pathname))archiveRequests.push(r.url());});
  await p.goto(origin);
  const wait=()=>p.waitForFunction(()=>!document.querySelector('[data-latest-sky-refresh]').disabled);
  await wait();
  // Missing-coordinate fixture stays valid when future imports contain coordinates.
  assert.equal(await p.locator('[data-sky-ra]').textContent(),'Non disponibile');
  assert.equal(await p.locator('[data-sky-dec]').textContent(),'Non disponibile');
  assert.equal(await p.locator('#dsg-latest-sky-canvas').isVisible(),false);
  assert.deepEqual(await p.evaluate(()=>window.skyCalls),[]);
  assert((await p.locator('[data-latest-sky-note]').textContent()).includes(complete.session_id));
  for (const invalid of [{schema_version:'2.0'},{session_id:[observed.session_id]},{session_id:'2026-02-29_2026-03-01'},{session_id:'2026-10-15_2026-10-14'}]) {
    payload={...observed,...invalid};
    await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
    assert.equal(await p.locator('[data-sky-session]').textContent(),'Non disponibile');
    assert.deepEqual(await p.evaluate(()=>window.skyCalls),[]);
  }
  payload=structuredClone(observed);
  await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
  assert.deepEqual(await p.evaluate(()=>window.skyCalls),[['create','13.10416667 56.565']]);
  assert.equal(await p.locator('[data-sky-ra]').textContent(),'13,1042°');
  assert.equal(await p.locator('[data-sky-session]').textContent(),observed.session_id);
  assert.equal(await p.evaluate(()=>window.skyLog),false,'Disable Aladin startup logging');
  await p.clock.runFor(4500);
  assert.deepEqual(archiveRequests,[],'Fast viewer must not fetch archive previews');
  // Simulate Aladin controls inserted after the first sky render.
  {
    await p.locator('.dsg-showcase__media').evaluate(el=>{el.style.cssText='position:relative;height:400px';});
    await p.evaluate(()=>{
      const controls=document.createElement('div');
      controls.innerHTML='<select name="cooFrame"><option>ICRS</option></select><div class="aladin-projection-control"><button type="button"><img>SIN</button></div><ul class="aladin-context-menu" hidden><li class="aladin-context-menu-item">Tangential</li><li class="aladin-context-menu-item">Mollweide</li></ul>';
      const button=controls.querySelector('button'),menu=controls.querySelector('ul');
      button.onclick=()=>{menu.hidden=!button.classList.toggle('toggled');};
      menu.onclick=()=>{button.innerHTML='<img>MOL';button.click();};
      document.querySelector('#dsg-latest-sky-canvas').append(controls);
    });
    const button=p.getByRole('button',{name:'Proiezione SIN'});
    assert.equal(await p.getByRole('combobox',{name:'Sistema di coordinate'}).count(),1);
    assert.equal(await button.locator('img').getAttribute('alt'),'');
    await button.focus();
    const press=async key=>{await p.keyboard.press(key);await p.clock.runFor(60);};
    const focused=()=>p.evaluate(()=>document.activeElement.textContent);
    await press('Enter');
    assert.equal(await button.getAttribute('aria-expanded'),'true');
    assert.equal(await p.getByRole('menuitem').count(),2);
    assert.equal(await focused(),'Tangential');
    await press('ArrowUp');assert.equal(await focused(),'Mollweide');
    await press('ArrowDown');assert.equal(await focused(),'Tangential');
    await press('Escape');assert.equal(await focused(),'SIN');
    assert.equal(await button.getAttribute('aria-expanded'),'false');
    await press('ArrowDown');await press('Tab');
    assert.equal(await button.getAttribute('aria-expanded'),'false');
    await button.focus();await press('Enter');await press('End');await press('Enter');
    const changed=p.getByRole('button',{name:'Proiezione MOL'});
    assert.equal(await changed.locator('img').getAttribute('alt'),'');
    assert.equal(await changed.getAttribute('aria-expanded'),'false');
    await changed.click({timeout:3000});await p.clock.runFor(60);
    assert.equal(await changed.getAttribute('aria-expanded'),'true');
    await p.locator('[data-sky-session]').evaluate(el=>{el.onclick=()=>{el.dataset.clicked='yes';};});
    await p.locator('[data-sky-session]').click({timeout:3000});await p.clock.runFor(60);
    assert.equal(await p.locator('[data-sky-session]').getAttribute('data-clicked'),'yes');
    assert.equal(await changed.getAttribute('aria-expanded'),'false');
  }
  // Same identity does not undo user panning; numeric zero is a legitimate coordinate.
  await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
  assert.equal((await p.evaluate(()=>window.skyCalls)).length,1);
  payload={...observed,session_id:'2026-10-16_2026-10-17',target:{...observed.target,ra_deg:0,dec_deg:0}};
  await p.clock.runFor(60001);await wait();
  assert.deepEqual((await p.evaluate(()=>window.skyCalls)).at(-1),['goto',0,0]);
  assert.equal(await p.locator('[data-sky-ra]').textContent(),'0,0000°');
  assert.equal(await p.locator('[data-sky-session]').textContent(),payload.session_id);
  for(const target of [{ra_deg:null},{ra_deg:''},{ra_deg:false},{ra_deg:'13.1'},{ra_deg:360},{dec_deg:91},{epoch:null}]){
   payload={...observed,target:{...observed.target,...target}};
   const before=await p.evaluate(()=>window.skyCalls.length);
   await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
   assert.equal(await p.locator('[data-sky-ra]').textContent(),'Non disponibile');
   assert.equal(await p.locator('#dsg-latest-sky-canvas').isVisible(),false);
   assert.equal(await p.evaluate(()=>window.skyCalls.length),before);
  }
  payload=structuredClone(observed);await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
  assert.equal(await p.locator('#dsg-latest-sky-canvas').isVisible(),true);
  const refreshSky=async()=>{await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();};
  const canvas=p.locator('#dsg-latest-sky-canvas');
  const panel=p.locator('[data-sky-fov]');
  const attempts=[];
  for(const field_of_view_deg of [-5,181,'3',null,0,180,2.5]){
    payload={...observed,sky_view:{...observed.sky_view,field_of_view_deg}};
    await refreshSky();
    const effective=await p.evaluate(()=>window.activeFov);
    attempts.push([field_of_view_deg,await panel.textContent(),effective]);
  }
  console.log('FOV',JSON.stringify(attempts));
  payload=structuredClone(observed);await refreshSky();
  await p.evaluate(()=>{window.failLayer=true;});
  payload={...observed,session_id:'2026-10-18_2026-10-19',target:{...observed.target,ra_deg:20}};
  await refreshSky();
  assert.equal(await canvas.isVisible(),false);
  await p.evaluate(()=>{window.failLayer=false;});
  payload=structuredClone(observed);await refreshSky();
  console.log('Recovery',await canvas.isVisible(),(await p.evaluate(()=>window.skyCalls)).at(-1));
  assert.equal(await canvas.isVisible(),true);
  assert.deepEqual((await p.evaluate(()=>window.skyCalls)).at(-1),['goto',13.10416667,56.565]);
  for(const [input,label,effective] of attempts){
    const expected=typeof input==='number' && input>0 && input<=180?input:1.5;
    assert.equal(effective,expected);
    assert.equal(label,expected.toLocaleString('it-IT',{minimumFractionDigits:1,maximumFractionDigits:1})+'°');
  }
  const metrics=p.locator('.dsg-showcase__metrics strong');
  for(const [value,expected] of [[0,['0,00 h','0','0,000″']],['0',['0,00 h','0','0,000″']],[-1,['—','—','—']],[0.25,['0,25 h','—','0,250″']],[null,['—','—','—']]]){
    payload.metrics={integration_hours:value,completed_frames:value,rms_total_arcsec:value};
    await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
    assert.deepEqual(await metrics.allTextContents(),expected);
  }
  payload=structuredClone(observed);
  damaged=true;
  await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
  assert.equal(await panel.textContent(),'Non disponibile');
  assert.equal(await p.locator('#dsg-latest-sky-canvas').isVisible(),false);
  damaged=false;
  await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
  assert.equal(await p.locator('[data-sky-session]').textContent(),observed.session_id);
  httpError=true;await p.getByRole('button',{name:'Aggiorna vista astronomica'}).click();await wait();
  assert.equal(await p.locator('[data-sky-ra]').textContent(),'Non disponibile');
  assert.equal(await p.locator('#dsg-latest-sky-canvas').isVisible(),false);
  assert.equal(await panel.textContent(),'Non disponibile');
  assert.equal(await p.locator('[data-sky-survey]').textContent(),'Non disponibile');
  assert.deepEqual(errors,[]);
  // No Aladin at all: static image still uses exact governed coordinates and both endpoints.
  httpError=false;payload=structuredClone(observed);
  const fallback=await browser.newPage();await fallback.clock.install();
  let holdCDS, releaseCDS;
  let urls=[],failPrimary=false,failBoth=false,mastFail=false;
  await fallback.route('**/*',async r=>{
    const url=new URL(r.request().url());
    if(url.origin===origin)return r.continue();
    if(url.pathname.endsWith('/hips2fits') || url.pathname.endsWith('/dss_search')){
      urls.push(url.href);
      if(holdCDS && url.hostname==='archive.stsci.edu')
        return r.fulfill({status:503,contentType:'text/html',body:'Unavailable'});
      if(holdCDS && url.hostname==='alasky.cds.unistra.fr')await holdCDS;
      if(failBoth || (mastFail&&url.hostname==='archive.stsci.edu') || (failPrimary&&url.hostname==='alasky.cds.unistra.fr'))return r.abort();
      return r.fulfill({contentType:'image/jpeg',body:fs.readFileSync('docs/assets/images/osservatorio-hero.jpg')});
    }
    return r.abort();
  });
  await fallback.goto(origin);
  await fallback.waitForFunction(()=>!document.querySelector('[data-latest-sky-refresh]').disabled);
  await fallback.waitForFunction(()=>document.querySelector('.dsg-sky-cutout')?.naturalWidth>0);
  assert.match(await fallback.locator('.dsg-showcase__sky-status').textContent(),/Campo DSS2/);
  const url=new URL(urls.at(-1));assert.equal(url.hostname,'archive.stsci.edu');assert.equal(url.searchParams.get('e'),'J2000');assert.equal(url.searchParams.get('h'),'60');
  const sex=value=>value.trim().split(/\s+/).map(Number).reduce((sum,v,i)=>sum+v/60**i,0);
  assert(Math.abs(sex(url.searchParams.get('r'))*15-13.10416667)<1e-7);assert(Math.abs(sex(url.searchParams.get('d'))-56.565)<1e-7);
  // The pending second provider must not inherit the failed first provider's attribution.
  holdCDS=new Promise(resolve=>{releaseCDS=resolve;});
  payload={...observed,session_id:'2026-10-15_2026-10-16',target:{...observed.target,ra_deg:14},sky_view:{...observed.sky_view,field_of_view_deg:1.5}};
  await fallback.getByRole('button',{name:'Aggiorna vista astronomica'}).click();
  await fallback.waitForFunction(()=>document.querySelector('.dsg-sky-cutout')?.src.includes('alasky.cds.') &&
    !document.querySelector('[data-latest-sky-refresh]').disabled);
  const note=fallback.locator('[data-latest-sky-note]');
  const pendingNote=await note.textContent();
  const pendingAlt=await fallback.locator('.dsg-sky-cutout').getAttribute('alt');
  releaseCDS();holdCDS=null;
  assert.equal(pendingAlt,'');
  assert.doesNotMatch(pendingNote,/STScI|FOV ripiego/);
  assert.match(pendingNote,/2026-10-15_2026-10-16.*caricamento/i);
  await fallback.waitForFunction(()=>document.querySelector('[data-latest-sky-note]').textContent.includes('DSS2 colore'));
  assert.match(await note.textContent(),/CDS.*1,5.*archivio/);
  assert.match(await fallback.locator('.dsg-sky-cutout').getAttribute('alt'),/CDS.*1,5/);
  mastFail=true;failPrimary=true;payload={...observed,session_id:'2026-10-16_2026-10-17',target:{...observed.target,ra_deg:0,dec_deg:0}};
  await fallback.getByRole('button',{name:'Aggiorna vista astronomica'}).click();
  await fallback.waitForFunction(()=>{
    const image=document.querySelector('.dsg-sky-cutout');
    return image?.complete && image.naturalWidth>0 && image.currentSrc===image.src &&
      image.src.includes('alaskybis') && image.src.includes('ra=0&');
  });
  assert.match(urls.at(-1),/alaskybis/);assert.equal(new URL(urls.at(-1)).searchParams.get('ra'),'0');
  await fallback.waitForFunction(()=>!document.querySelector('[data-latest-sky-refresh]').disabled);
  failBoth=true;payload={...observed,session_id:'2026-10-18_2026-10-19',target:{...observed.target,ra_deg:20}};
  await fallback.getByRole('button',{name:'Aggiorna vista astronomica'}).click();
  await fallback.waitForFunction(()=>document.querySelector('[data-sky-session]').textContent==='2026-10-18_2026-10-19' &&
    document.querySelector('[data-latest-sky-note]').textContent.includes('servizi astronomici non raggiungibili') &&
    !document.querySelector('.dsg-sky-cutout'));
  await fallback.waitForFunction(()=>!document.querySelector('[data-latest-sky-refresh]').disabled);
  assert.equal(await fallback.locator('.dsg-sky-cutout').count(),0);
  assert.match(await fallback.locator('[data-latest-sky-note]').textContent(),/servizi astronomici non raggiungibili/);
  httpError=true;await fallback.getByRole('button',{name:'Aggiorna vista astronomica'}).click();
  await fallback.waitForFunction(()=>!document.querySelector('[data-latest-sky-refresh]').disabled);
  assert.equal(await fallback.locator('.dsg-sky-cutout').count(),0);
  await fallback.close();
  httpError=false;payload=structuredClone(observed);
  const stalled=await browser.newPage();await stalled.clock.install();
  await stalled.addInitScript(()=>{window.A={init:new Promise(()=>{}),aladin(){throw Error('must not initialize');}};});
  await stalled.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():['/hips-image-services/hips2fits','/cgi-bin/dss_search'].includes(new URL(r.request().url()).pathname)?r.fulfill({contentType:'image/jpeg',body:fs.readFileSync('docs/assets/images/osservatorio-hero.jpg')}):r.abort());
  await stalled.goto(origin);await stalled.waitForFunction(()=>document.querySelector('.dsg-sky-cutout')?.naturalWidth>0);
  await stalled.clock.runFor(15001);
  await stalled.waitForFunction(()=>!document.querySelector('[data-latest-sky-refresh]').disabled);
  assert.match(await stalled.locator('.dsg-showcase__sky-status').textContent(),/Campo DSS2/);
  assert.equal(await stalled.locator('#dsg-latest-sky-canvas').isVisible(),false);
  await stalled.close();
  const slow=await browser.newPage();await slow.clock.install();
  await slow.addInitScript(()=>{window.A={init:new Promise(resolve=>{window.ready=resolve;}),aladin(){return {};}};});
  let requests=0;
  await slow.route('**/*',r=>{
    const url=new URL(r.request().url());
    if(url.origin===origin)return r.continue();
    if(url.hostname!=='archive.stsci.edu')return r.abort();
    requests++;
    return r.fulfill({contentType:'image/jpeg',body:fs.readFileSync('docs/assets/images/osservatorio-hero.jpg')});
  });
  await slow.goto(origin);
  await slow.waitForFunction(()=>document.querySelector('[data-sky-session]').textContent==='2026-10-14_2026-10-15');
  assert.match(await slow.locator('[data-latest-sky-note]').textContent(),/2026-10-14_2026-10-15.*caricamento/);
  await slow.clock.runFor(4100);
  await slow.waitForFunction(()=>document.querySelector('.dsg-sky-cutout')?.naturalWidth>0);
  const previousImage=await slow.locator('.dsg-sky-cutout').elementHandle();
  await slow.evaluate(()=>window.ready());
  await slow.waitForFunction(()=>document.querySelector('.dsg-showcase__media').classList.contains('is-ready'));
  assert.equal(await slow.locator('.dsg-sky-cutout').count(),0);
  assert.equal(requests,1);
  assert.deepEqual(await previousImage.evaluate(image=>[
    image.isConnected,image.hasAttribute('src'),image.onload===null,image.onerror===null
  ]),[false,false,true,true]);
  await previousImage.dispose();
  await slow.close();
  console.log('PASS: real missing latest coordinates, exact numeric target, manual and automatic refresh, unchanged-view preservation, real zero, invalid coordinate/epoch rejection, recovery and HTTP failure.');
 }finally{await browser?.close();await new Promise(r=>server?.close(r));}
})().catch(e=>{console.error(e);process.exitCode=1;});
