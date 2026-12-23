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
      const url=base+'data/scientific-data-quality-f5-validation.json';
      const original=await (await page.request.get(url)).json();
      let payload=original,requests=0, damaged=null;
      await page.route('**/*',async route=>{
        if(route.request().url()===damaged){
          if(damaged===url)requests++;
          const source=await (await route.fetch()).body();
          // Duplicate a real key so JSON.parse keeps the original value and all digests still match.
          const first=Object.keys(JSON.parse(source))[0];
          const prefix=Buffer.from('{'+JSON.stringify(first)+':"');
          const body=Buffer.concat([prefix,Buffer.from([0xff,34,44]),source.subarray(source.indexOf(123)+1)]);
          assert.deepEqual(JSON.parse(body),JSON.parse(source));
          return route.fulfill({contentType:'application/json',body});
        }
        if(route.request().url()===url){
          requests++;
          return payload?route.fulfill({json:payload}):route.fulfill({status:503,body:'unavailable'});
        }
        return new URL(route.request().url()).origin===new URL(base).origin?route.continue():route.abort();
      });
      await page.goto(base+'scientific-data-quality/');
      const search=page.locator('#dq-search'),filter=page.locator('#dq-filter');
      const chart=page.locator('[data-quality-trend]');
      const series=chart.locator('[data-toggle]').first();
      const summary=chart.locator('summary');
      await series.click();
      await summary.click();
      await filter.selectOption('AVAILABLE');
      const card=page.locator('.dsg-dq-record:not([hidden])').first();
      const id=await card.locator('header span').first().innerText();
      await search.fill(id);
      await card.locator('summary').first().click();
      await search.focus();
      await search.evaluate(el=>el.setSelectionRange(2,6));
      const tick=()=>page.clock.fastForward(300001);
      const changed=async stamp=>{
        payload=await page.evaluate(async ({original,stamp})=>{
          const {sha256}=await import(new URL('../javascripts/scientific-data-quality-core.mjs',location.href));
          const copy={...original,generatedAt:stamp};
          delete copy.validationDigest;
          copy.validationDigest=await sha256(copy);
          return copy;
        },{original,stamp});
        const old=await search.elementHandle();
        await tick();
        await page.waitForFunction(el=>!el.isConnected,old);
        await search.waitFor();
      };
      await changed('2026-12-17T10:00:00Z');
      const result=await page.evaluate(()=>{
        const s=document.querySelector('#dq-search');
        return {query:s.value,filter:document.querySelector('#dq-filter').value,focus:s===document.activeElement,
          selection:[s.selectionStart,s.selectionEnd],open:document.querySelectorAll('.dsg-dq-record details[open]').length,
          table:document.querySelector('[data-quality-trend] details').open,
          pressed:document.querySelector('[data-quality-trend] [data-toggle]').getAttribute('aria-pressed')};
      });
      console.log(engine,width,JSON.stringify(result));
      assert.deepEqual(result,{query:id,filter:'AVAILABLE',focus:true,selection:[2,6],open:1,table:true,pressed:'false'});
      assert.equal(await chart.getAttribute('role'),'group');
      assert.equal(await chart.locator('[data-series]').first().evaluate(el=>getComputedStyle(el).display),'none');
      const tableLink=chart.locator('.dsg-trend-table a').last();
      await tableLink.focus();
      const sessionHref=await tableLink.getAttribute('href');
      await changed('2026-12-17T10:30:00Z');
      assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('href')),sessionHref);
      assert(await tableLink.evaluate(a=>a===document.activeElement));
      const pause=page.locator('[data-quality-pause]');
      const status=page.locator('[data-quality-status]');
      await pause.focus();
      await page.keyboard.press('Space');
      assert.match(await status.innerText(),/obsoleti/);
      const frozen=requests;
      await tick();await tick();
      assert.equal(requests,frozen);
      await page.keyboard.press('Enter');
      await page.getByText(/^Dati invariati\./).waitFor();
      assert.equal(requests,frozen+1);
      assert(await pause.evaluate(el=>el===document.activeElement));
      await series.focus();
      await changed('2026-12-17T11:00:00Z');
      assert(await series.evaluate(el=>el===document.activeElement && el.getAttribute('aria-pressed')==='false'));
      await series.click();
      const point=chart.locator('[data-readout]').first();
      await point.focus();
      const href=await point.getAttribute('href');
      await changed('2026-12-17T12:00:00Z');
      assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('href')),href);
      await card.locator('summary').first().focus();
      await changed('2026-12-17T13:00:00Z');
      assert(await card.locator('summary').first().evaluate(el=>el===document.activeElement));
      payload={...original,validationDigest:'0'.repeat(64)};
      await tick();
      const fail=page.locator('.dsg-dq-fail h2');
      await fail.waitFor();
      assert(await fail.evaluate(el=>el===document.activeElement));
      assert.equal(await chart.locator('svg').count(),0);
      assert.equal(await page.locator('.dsg-dq-record').count(),0);
      payload=original;
      await tick();
      await search.waitFor();
      assert(await search.evaluate(el=>el===document.activeElement));
      await pause.focus();
      payload=null;
      await tick();
      await fail.waitFor();
      assert(await pause.evaluate(el=>el===document.activeElement));
      assert.equal(await chart.locator('svg').count(),0);
      payload=original;
      await tick();
      await search.waitFor();
      assert(await pause.evaluate(el=>el===document.activeElement));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow');
      assert.equal(requests,11);
      for(const file of ['scientific-data-quality-projection','scientific-session-catalog','scientific-data-quality-f5-validation']){
        damaged=base+'data/'+file+'.json';
        await search.focus();
        await tick();
        await fail.waitFor({timeout:4000});
        assert.match(await page.locator('.dsg-dq-fail').innerText(),/UTF-8/);
        assert(await fail.evaluate(el=>el===document.activeElement));
        assert.equal(await chart.locator('svg').count(),0);
        assert.equal(await page.locator('.dsg-dq-record').count(),0);
        damaged=null;
        await tick();
        await search.waitFor({timeout:4000});
        assert(await search.evaluate(el=>el===document.activeElement));
        assert(await chart.locator('svg').count()>0);
        assert(await page.locator('.dsg-dq-record').count()>0);
        console.log(engine,width,'PASS UTF-8 recovery',file);
      }
      assert.equal(requests,17);
      console.log(engine,width,'PASS quality refresh',requests);
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
