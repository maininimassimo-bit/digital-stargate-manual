const assert = require('node:assert/strict');
const openTables = require('./bkl050-open-table-details.cjs');
const pw = require('playwright');
const base = process.env.DSG_TEST_BASE_URL || 'https://maininimassimo-bit.github.io/digital-stargate-manual/';
const docs = require('../../docs/project/evidence/BKL-050-NATIVE-PDF-2026-12-19.json').results;

async function test(engine) {
  const browser = await pw[engine].launch(engine==='chromium' ? {channel:process.env.DSG_BROWSER_CHANNEL||undefined} : {});
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
    const table = '<table><tr><td>1</td></tr></table>';
    await page.setContent('<article><details hidden><summary>Hidden</summary></details>'+
      '<details><summary>Outer</summary><details><summary>Inner</summary>'+table+'</details></details>'+
      '<details open><summary>Open</summary>'+table+'</details></article>');
    assert.equal(await openTables(page),2);
    assert.equal(await openTables(page),0);
    await page.setContent('<article><details hidden><summary>Hidden table</summary>'+table+'</details></article>');
    await assert.rejects(openTables(page), /Inaccessible/);
    const results=[];
    const routes = ['analytics/dashboard/', 'operations/lte-manciano-2026-12-17/Audit-router-2026-12-17/',
      ...docs.map(row=>row.html.route)];
    assert.equal(new Set(routes).size,33);
    for(const route of routes){
      const response=await page.goto(base+route);
      assert.equal(response.status(),200);
      await page.evaluate(()=>{
        window.summaryClicks=[];
        document.addEventListener('click',e=>{
          const s=e.target.closest('summary');
          if(s)window.summaryClicks.push(s===document.activeElement && !!s.parentElement.querySelector('table'));
        },true);
      });
      const opened=await openTables(page);
      const clicks=await page.evaluate(()=>window.summaryClicks);
      assert.deepEqual(clicks,Array(opened).fill(true),route);
      assert.equal(await openTables(page),0);
      const tables=await page.locator('article table').count();
      assert(tables>0 && tables===await page.locator('article table:visible').count(),route);
      if(route==='analytics/dashboard/')assert.equal(tables,3);
      results.push({route,tables,opened});
    }
    assert.equal(results.reduce((sum,r)=>sum+r.tables,0),78);
    console.log(JSON.stringify({engine,version:browser.version(),results}));
  } finally {await browser.close();}
}
test(process.env.DSG_ENGINE || 'firefox').catch(e=>{console.error(e);process.exitCode=1;});
