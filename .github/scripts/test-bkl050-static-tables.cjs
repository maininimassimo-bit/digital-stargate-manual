const assert = require('node:assert/strict');
const engine = process.env.DSG_ENGINE || 'chromium';
const base = process.env.DSG_TEST_BASE_URL;
const lte = 'operations/lte-manciano-2026-12-17/';
const pages = ['session-reports/',lte,...['Audit-router-2026-12-17','B2B1','Cbis','E05','FA','FB',
  'HA','TerA','TerB','Visita-Manciano','WANplex'].map(name=>lte+name+'/')];

(async()=>{
  const browser = await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    const page = await browser.newPage({viewport:{width:320,height:640},javaScriptEnabled:false,serviceWorkers:'block'});
    await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
    let total=0, scrolled=0;
    for (const path of pages) {
      const response=await page.goto(base+path);
      assert.equal(response.status(),200);
      const tables=page.locator('article table');
      const count=await tables.count();
      assert(count>0,path);
      const width=await page.evaluate(()=>document.documentElement.scrollWidth);
      assert(width<=321,path+' width '+width);
      for (const table of await tables.all()) {
        const wrap=table.locator('..');
        assert.equal(await wrap.getAttribute('tabindex'),'0',path);
        assert.equal(await wrap.getAttribute('role'),path==='session-reports/'?'region':'group');
        assert((await wrap.getAttribute('aria-label')).includes('frecce'));
        total++;
        if (await wrap.evaluate(el=>el.scrollWidth<=el.clientWidth)) continue;
        await wrap.focus();
        assert(await wrap.evaluate(el=>document.activeElement===el));
        await page.keyboard.press('ArrowRight');
        for(let n=0;n<30 && !await wrap.evaluate(el=>el.scrollLeft>0);n++) await page.waitForTimeout(50);
        assert(await wrap.evaluate(el=>el.scrollLeft>0 && window.scrollX===0),path);
        scrolled++;
      }
    }
    assert(total>=50 && scrolled>0);
    console.log(engine,pages.length,'pages',total,'tables',scrolled,'horizontal scrolls PASS');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
