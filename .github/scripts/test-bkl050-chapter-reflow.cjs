const assert = require('node:assert/strict');
const fs = require('node:fs');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
const routes = fs.readdirSync('docs/chapters').filter(f=>f.endsWith('.md'))
  .map(f=>f==='index.md'?'':f.slice(0,-3)+'/');

(async()=>{
  const browser = await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    for (const javaScriptEnabled of [false,true]) {
      const page = await browser.newPage({viewport:{width:320,height:640},javaScriptEnabled,serviceWorkers:'block'});
      await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
      let tables=0, moves=0;
      const errors=[];
      for (const route of routes) {
        const response=await page.goto(base+'chapters/'+route);
        assert.equal(response.status(),200,route);
        for(let n=0;n<50 && await page.evaluate(()=>document.fonts.status==='loading');n++) await page.waitForTimeout(100);
        const info=await page.evaluate(()=>({
          width:document.documentElement.scrollWidth,
          tables:document.querySelectorAll('article table').length,
          static:document.querySelectorAll('article [data-static-scroll]').length,
          fonts:document.fonts.status,
          overflow:document.documentElement.scrollWidth>320 ?
            [...document.querySelectorAll('article *')].filter(el=>el.getBoundingClientRect().right>320 &&
              el.parentElement.getBoundingClientRect().right<=320 && !el.closest('[data-static-scroll],.md-typeset__scrollwrap'))
              .slice(0,8).map(el=>[el.tagName,el.className,el.getBoundingClientRect().right]) : []
        }));
        tables+=info.tables;
        if(info.width>320 || info.fonts!=='loaded' || (javaScriptEnabled && info.static)) errors.push({route,...info});
        const containers=page.locator(javaScriptEnabled?'article .md-typeset__scrollwrap':'article [data-static-scroll]');
        for (const wrap of await containers.all()) {
          if (!await wrap.evaluate(el=>el.clientWidth && el.scrollWidth>el.clientWidth)) continue;
          assert.equal(await wrap.getAttribute('tabindex'),'0',route);
          assert((await wrap.getAttribute('aria-label')).includes('frecce'),route);
          await wrap.focus();
          await page.keyboard.press('ArrowRight');
          for(let n=0;n<30 && !await wrap.evaluate(el=>el.scrollLeft>0);n++) await page.waitForTimeout(50);
          assert(await wrap.evaluate(el=>el.scrollLeft>0 && window.scrollX===0),route);
          moves++;
        }
      }
      console.log(JSON.stringify({engine,javaScriptEnabled,pages:routes.length,tables,moves,errors}));
      assert(routes.length>=44 && tables>=176 && moves>=41);
      assert.deepEqual(errors,[]);
      await page.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
