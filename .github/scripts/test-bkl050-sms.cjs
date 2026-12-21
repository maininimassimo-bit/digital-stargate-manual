'use strict';
const assert=require('node:assert/strict');
const pw=require('playwright');
const base=new URL(process.env.DSG_TEST_BASE_URL);
assert.equal(base.hostname,'127.0.0.1');
(async()=>{
  const engine=process.env.DSG_ENGINE||'chromium';
  const browser=await pw[engine].launch(engine==='chromium'?{channel:process.env.DSG_BROWSER_CHANNEL}:{});
  try{
    for(const width of [320,1280]){
      const page=await browser.newPage({viewport:{width,height:800}});
      await page.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
      const response=await page.goto(new URL('operations/continuita-ups-avvisi-sms/',base).href);
      assert.equal(response.status(),200);
      const article=page.locator('article.md-content__inner');
      assert.equal(await article.locator('h2').count(),6);
      assert.equal(await article.locator('table').count(),6);
      const result=await article.evaluate(node=>{
        const tables=[...node.querySelectorAll('table')];
        return {overflow:document.documentElement.scrollWidth-innerWidth,
          cells:tables.map(t=>t.querySelectorAll('td').length),
          valid:tables.every(t=>t.caption?.innerText.trim() &&
            [...t.tHead.rows[0].cells].every(c=>c.scope==='col') &&
            [...t.tBodies[0].rows].every(row=>row.cells[0].scope==='row' &&
              row.cells.length===t.tHead.rows[0].cells.length))};
      });
      console.log(width,result);
      assert(result.overflow<=1 && result.valid);
      assert.deepEqual(result.cells,[15,6,2,3,6,10]);
      const links=article.locator('a[href^="https://"],a[href$="DSG-Notifiche-SMS.pdf"]');
      assert.equal(await links.count(),5);
      assert(await links.evaluateAll(items=>items.every(a=>a.getAttribute('tabindex')==='0')));
      await links.first().focus();
      await page.keyboard.press('Shift+Tab');
      await page.keyboard.press('Tab');
      assert(await links.first().evaluate(a=>a===document.activeElement));
      for(let i=1;i<5;i++){
        for(let j=0;j<60;j++){
          await page.keyboard.press('Tab');
          if(await links.nth(i).evaluate(a=>a===document.activeElement))break;
        }
        assert(await links.nth(i).evaluate(a=>a===document.activeElement),'Keyboard link '+i);
      }
      await page.close();
    }
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
