// Compare local Pages builds without wrapping ResizeObserver or filtering page errors.
const assert = require('node:assert/strict');
const {webkit} = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
assert.equal(new URL(base).hostname,'127.0.0.1');
(async()=>{
  const browser=await webkit.launch();
  try {
    const page=await browser.newPage({viewport:{width:320,height:800}});
    await page.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
    const errors=[];
    page.on('pageerror',err=>errors.push(err.message));
    for (let trial=1;trial<=12;trial++) {
      const response=await page.goto(base+'session-reports/2026/07/2026-07-14_2026-07-15/report-sessione/');
      assert.equal(response.status(),200);
      await page.waitForSelector('.dsg-breadcrumb');
      await page.waitForTimeout(500);
      const layout=await page.evaluate(()=>({
        current:document.querySelector('.dsg-breadcrumb [aria-current]').textContent,
        rows:document.querySelectorAll('article table tbody tr').length,
        scroll:document.documentElement.scrollWidth,
        top:document.querySelector('article table').getBoundingClientRect().top
      }));
      console.log(JSON.stringify({trial,...layout,errors:errors.splice(0)}));
      assert.equal(layout.rows,29);
      assert.equal(layout.scroll,320);
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
