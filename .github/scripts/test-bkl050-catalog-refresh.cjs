const assert=require('node:assert/strict');
const playwright=require('playwright');
const base=process.env.DSG_TEST_BASE_URL;
const engine=process.env.DSG_ENGINE||'chromium';

(async()=>{
  const browser=await playwright[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    for(const width of [390,1440]){
      const page=await browser.newPage({viewport:{width,height:800},reducedMotion:'reduce'});
      await page.clock.install();
      const url=base+'data/scientific-session-catalog.json';
      const original=await (await page.request.get(url)).json();
      let payload=original,requests=0,hold=null;
      const isCatalog=r=>r.url().split('?')[0]===url;
      await page.route('**/*',async route=>{
        if(isCatalog(route.request())){
          requests++;
          const response=payload;
          if(hold)await hold;
          if(Buffer.isBuffer(response))return route.fulfill({body:response,contentType:"application/json"});
          return response?route.fulfill({json:response}):route.fulfill({status:503,body:'unavailable'});
        }
        return new URL(route.request().url()).origin===new URL(base).origin?route.continue():route.abort();
      });
      await page.goto(base+'scientific-session-catalog/');
      const cards=page.locator('[data-session-grid] .dsg-session-card');
      const links=cards.locator('a[href*="scientific-session-detail"]');
      const wait=()=>page.waitForFunction(()=>document.querySelector('[data-session-refresh]:not(:disabled):not([aria-disabled="true"])')!==null);
      await links.first().waitFor();
      await wait();
      const refresh=async trigger=>{
        const ready=page.waitForResponse(isCatalog);
        await trigger();
        await ready;
        await wait();
      };
      const tick=()=>page.clock.fastForward(60001);
      const selected=links.nth(1);
      await selected.focus();
      const handle=await selected.elementHandle();
      const href=await selected.getAttribute('href');
      await refresh(tick);
      const result=await handle.evaluate(a=>({retained:a.isConnected,focused:a===document.activeElement,
        pause:!!document.querySelector('[data-session-pause]')}));
      console.log(engine,width,JSON.stringify(result));
      assert(result.retained && result.focused && result.pause);
      const pause=page.locator('[data-session-pause]');
      const manual=page.locator('[data-session-refresh]');
      const freshness=page.locator('[data-session-freshness]');
      const id=decodeURIComponent(href.split('sessionId=')[1]);
      const updated={...original,sessions:original.sessions.map(s=>s.sessionId===id?{...s,target:'BKL050 fixture'}:s)};
      payload=updated;
      await refresh(tick);
      assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('href')),href);
      assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),1);
      const visibility=()=>page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
      payload={...original,sessions:original.sessions.filter(s=>s.sessionId!==id)};
      await refresh(visibility);
      assert(await page.locator('[data-session-count]').evaluate(el=>el===document.activeElement));
      await pause.focus();
      await page.keyboard.press('Space');
      assert.match(await freshness.textContent(),/obsoleti/);
      const frozen=requests;
      await tick(); await visibility(); await tick();
      assert.equal(requests,frozen);
      payload=updated;
      await manual.focus();
      await refresh(()=>page.keyboard.press('Enter'));
      assert(await manual.evaluate(el=>el===document.activeElement),'Manual refresh must keep keyboard focus');
      assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),1);
      await tick();
      assert.equal(requests,frozen+1);
      payload=original;
      await refresh(()=>pause.click());
      assert.equal(requests,frozen+2);
      assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),0);
      assert.match(await freshness.textContent(),/60s/);
      await links.first().focus();
      payload=null;
      await refresh(tick);
      assert.equal(await cards.count(),0);
      assert(await page.locator('[data-session-count]').evaluate(el=>el===document.activeElement));
      const search=page.locator('[data-session-search]');
      await search.focus();
      payload=original;
      await refresh(tick);
      assert(await search.evaluate(el=>el===document.activeElement));
      assert(await cards.count()>0);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow');
      let release;
      hold=new Promise(resolve=>{release=resolve;});
      payload=updated;
      const started=page.waitForRequest(isCatalog);
      await tick();
      await started;
      await pause.click();
      assert.equal(await manual.getAttribute('aria-disabled'),'true');
      await manual.evaluate(el=>el.click());
      assert.equal(requests,9);
      const stale=page.waitForResponse(isCatalog);
      hold=null;
      release();
      await stale;
      await wait();
      assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),0);
      await refresh(()=>pause.click());
      assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),1);
      assert.equal(requests,10);
      const bytes=Buffer.from(JSON.stringify(updated));
      bytes[bytes.indexOf('BKL050 fixture')]=255;
      const first=original.sessions[0];
      for(const invalid of [bytes,{...original,sessions:[first,first]},
        {...original,sessions:[{...first,observationDate:'2000-01-01'}]}]){
        payload=invalid;
        await refresh(tick);
        assert.equal(await cards.count(),0);
        payload=updated;
        await refresh(tick);
        assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),1);
      }
      assert.equal(requests,16);
      // An automatic failure arriving after pause must not clear the frozen
      // cards or take focus away from a link the reader has reached.
      for(const invalid of [null,bytes]){
        const before=requests;
        hold=new Promise(resolve=>{release=resolve;});
        payload=invalid;
        const loading=page.waitForRequest(isCatalog);
        await tick();
        await loading;
        await pause.focus();
        await page.keyboard.press('Space');
        await selected.focus();
        const frozenLink=await selected.elementHandle();
        const response=page.waitForResponse(isCatalog);
        hold=null;
        release();
        await response;
        await wait();
        assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),1,'Late error cleared paused catalog');
        assert(await frozenLink.evaluate(el=>el.isConnected && el===document.activeElement));
        assert.match(await freshness.textContent(),/obsoleti/);
        await visibility();
        assert.equal(requests,before+1);
        // An explicitly requested check still has to report the same error.
        await manual.focus();
        await refresh(()=>page.keyboard.press('Enter'));
        assert.equal(await cards.count(),0);
        assert.match(await freshness.textContent(),/Catalogo non disponibile/);
        assert(await manual.evaluate(el=>el===document.activeElement));
        payload=updated;
        await refresh(()=>pause.click());
        assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),1);
        assert.equal(requests,before+3);
      }
      // Resume before the old response arrives. The superseded failure
      // must not remove focus even briefly before the replacement succeeds.
      const prior=requests;
      hold=new Promise(resolve=>{release=resolve;});
      payload=null;
      const loading=page.waitForRequest(isCatalog);
      await tick();
      await loading;
      await pause.click();
      await pause.click();
      await selected.focus();
      const retained=await selected.elementHandle();
      payload=updated;
      const recovered=page.waitForResponse(r=>isCatalog(r) && r.status()===200);
      hold=null;
      release();
      await recovered;
      await wait();
      assert.equal(requests,prior+2);
      assert(await retained.evaluate(el=>el.isConnected && el===document.activeElement));
      assert.equal(await cards.filter({hasText:'BKL050 fixture'}).count(),1);
      console.log(engine,width,'PASS catalog refresh',requests);
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
