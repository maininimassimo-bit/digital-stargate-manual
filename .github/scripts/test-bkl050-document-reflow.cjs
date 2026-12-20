const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
const routes = [
  'analytics/dashboard.html','analytics/history-validation/',
  'architecture/alarm-and-incident-model/','project/BACKLOG/',
  'operations/allsky-meteor-shadow/','ui/design-system/',
  'appendices/registro-revisioni/','releases/2026-10-14-session-lineage-and-brand/',
  'developer/platform-contracts/'
];

(async()=>{
  const browser = await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    for (const javaScriptEnabled of [false,true]) {
      const page = await browser.newPage({viewport:{width:320,height:640},javaScriptEnabled,serviceWorkers:'block'});
      await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
      let moves=0;
      for (const route of routes) {
        const response=await page.goto(base+route);
        assert.equal(response.status(),200,route);
        for(let n=0;n<50 && await page.evaluate(()=>document.fonts.status==='loading');n++) await page.waitForTimeout(100);
        assert.equal(await page.evaluate(()=>document.fonts.status),'loaded',route);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),320,route);
        const standalone=route.endsWith('.html');
        if(javaScriptEnabled) assert.equal(await page.locator('[data-static-scroll]').count(),0,route);
        const containers=page.locator(standalone?'.chart,.table-wrap':
          javaScriptEnabled?'article .md-typeset__scrollwrap':'article [data-static-scroll]');
        if(standalone) assert.equal(await containers.count(),4);
        const previous=moves;
        for(const wrap of await containers.all()){
          if(!await wrap.evaluate(el=>el.clientWidth && el.scrollWidth>el.clientWidth)) continue;
          assert.equal(await wrap.getAttribute('tabindex'),'0',route);
          assert((await wrap.getAttribute('aria-label')).includes('frecce'),route);
          await wrap.focus();
          await page.keyboard.press('ArrowRight');
          for(let n=0;n<30 && !await wrap.evaluate(el=>el.scrollLeft>0);n++) await page.waitForTimeout(50);
          assert(await wrap.evaluate(el=>el.scrollLeft>0 && window.scrollX===0),route);
          moves++;
        }
        assert(moves>previous,route);
      }
      console.log(JSON.stringify({engine,javaScriptEnabled,pages:routes.length,moves}));
      await page.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
