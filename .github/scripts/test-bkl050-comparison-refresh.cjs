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
      const url=base+'data/session-comparison-projection.json';
      const original=await (await page.request.get(url)).json();
      let payload=original,requests=0,hold=null;
      await page.route('**/*',async route=>{
        const target=route.request().url();
        if(target===url){
          requests++;
          const response=payload;
          if(hold) await hold;
          return response ? route.fulfill({json:response}) : route.fulfill({status:503,body:'unavailable'});
        }
        return new URL(target).origin===new URL(base).origin?route.continue():route.abort();
      });
      await page.goto(base+'session-comparison/');
      const host=page.locator('[data-session-comparison]');
      const table=host.locator('.dsg-sky-table');
      const links=host.locator('[data-sky-session]');
      await host.locator('.dsg-sky-chart summary').click();
      await links.last().focus();
      const selected=await links.last().getAttribute('href');
      const scroll=await table.evaluate(e=>{e.scrollTop=e.scrollHeight;return e.scrollTop;});
      assert(scroll>0);
      const tick=()=>page.clock.fastForward(300001);
      const change=async id=>{
        payload={...original,projectionId:id};
        await tick();
        await host.getByText(id,{exact:true}).waitFor();
      };
      await change('refresh-test-1');
      const state=await host.evaluate(h=>({
        open:h.querySelector('.dsg-sky-chart details').open,
        selected:document.activeElement.getAttribute('href'),
        scroll:h.querySelector('.dsg-sky-table').scrollTop,
        pause:!!document.querySelector('[data-comparison-pause]')
      }));
      console.log(engine,width,JSON.stringify(state),'previousScroll',scroll);
      assert(state.open && state.selected===selected && Math.abs(state.scroll-scroll)<2 && state.pause);
      const toggle=page.locator('[data-comparison-pause]');
      const status=page.locator('[data-comparison-status]');
      await toggle.focus();
      await page.keyboard.press('Space');
      assert.match(await status.textContent(),/obsoleti/);
      const frozen=requests;
      await tick(); await tick();
      assert.equal(requests,frozen);
      assert.equal(await host.getByText('refresh-test-1',{exact:true}).count(),1);
      payload={...original,projectionId:'resume-test'};
      await page.keyboard.press('Enter');
      await host.getByText('resume-test',{exact:true}).waitFor();
      assert.equal(requests,frozen+1);
      assert(await toggle.evaluate(el=>document.activeElement===el));
      assert(await table.isVisible());
      await links.last().focus();
      const last=await links.last().elementHandle();
      await tick();
      await status.getByText('Dati invariati.').waitFor();
      assert(await last.evaluate(el=>el===document.activeElement && el.isConnected));
      const firstPoint=host.locator('[data-sky-point]').first();
      await firstPoint.focus();
      const pointHref=await firstPoint.getAttribute('href');
      await change('refresh-test-2');
      assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('href')),pointHref);
      assert(await page.evaluate(()=>document.activeElement.hasAttribute('data-sky-point')));
      const removed=decodeURIComponent(pointHref.split('sessionId=')[1]);
      payload={...original,projectionId:'removed-test',includedSessions:original.includedSessions.filter(s=>s.sessionId!==removed)};
      await tick();
      await host.getByText('removed-test',{exact:true}).waitFor();
      assert(await host.locator('.dsg-sky-chart summary').evaluate(el=>el===document.activeElement));
      await links.first().focus();
      payload=null;
      await tick();
      await host.locator('.dsg-sc-fail').waitFor();
      assert.equal(await links.count(),0);
      assert(await host.locator('.dsg-sc-fail h2').evaluate(el=>el===document.activeElement));
      await toggle.focus();
      await change('recovery-test');
      assert(await toggle.evaluate(el=>el===document.activeElement));
      payload={...original,authority:{...original.authority,actionAuthority:'INVALID'}};
      await tick();
      await host.locator('.dsg-sc-fail').waitFor();
      assert.equal(await host.locator('[data-sky-point]').count(),0);
      assert(await toggle.evaluate(el=>el===document.activeElement));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      await change('before-race');
      let release;
      hold=new Promise(resolve=>{release=resolve;});
      payload={...original,projectionId:'obsolete'};
      const started=page.waitForRequest(url);
      await tick();
      await started;
      await toggle.click();
      assert.match(await status.textContent(),/obsoleti/);
      await page.evaluate(()=>{
        window.seenObsolete=false;
        const host=document.querySelector('[data-session-comparison]');
        new MutationObserver(()=>{if(host.textContent.includes('obsolete'))window.seenObsolete=true;})
          .observe(host,{childList:true});
      });
      payload={...original,projectionId:'fresh'};
      await toggle.click();
      hold=null;
      release();
      await host.getByText('fresh',{exact:true}).waitFor();
      assert.equal(await page.evaluate(()=>window.seenObsolete),false);
      assert.equal(requests,12);
      console.log(engine,width,'PASS comparison refresh',requests);
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
