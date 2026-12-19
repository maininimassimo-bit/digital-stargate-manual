// Compare the font fallback with a delayed, empty provider response. No external traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const playwright = require('playwright');
const origin='http://127.0.0.1:8766/';
const [before,after] = process.argv.slice(2).map(p=>fs.realpathSync(p));
const cases=['','status/','analytics/','roadmap/'];
async function visit(browser,dir,route,width,delay) {
  const page=await browser.newPage({viewport:{width,height:844},serviceWorkers:'block',reducedMotion:'reduce'});
  let requests=0;
  try {
    await page.route('**/*',async r=>{
      const url=new URL(r.request().url());
      if (url.hostname==='fonts.googleapis.com') {
        requests++;
        if (delay) await new Promise(resolve=>setTimeout(resolve,delay));
        return r.fulfill({contentType:'text/css',body:'/* offline */'});
      }
      if (!url.href.startsWith(origin) || !['document','stylesheet'].includes(r.request().resourceType())) return r.abort();
      const f=path.resolve(dir,'.'+decodeURIComponent(url.pathname)+(url.pathname.endsWith('/')?'index.html':''));
      if (!f.startsWith(dir+path.sep) || !fs.statSync(f,{throwIfNoEntry:false})?.isFile()) return r.abort();
      if (f.endsWith('.html')) return r.fulfill({contentType:'text/html; charset=utf-8',body:fs.readFileSync(f,'utf8').replace(/<link rel="preconnect" href="https:\/\/fonts.gstatic.com" crossorigin>/g,'')});
      return r.fulfill({path:f,contentType:'text/css'});
    });
    await page.goto(origin+route,{waitUntil:'load'});
    await page.waitForTimeout(300);
    const sample=await page.evaluate(()=>{
      const title=document.querySelector('article h1');
      const el=title || document.querySelector('article');
      const rect=el.getBoundingClientRect();
      const root=document.documentElement;
      return {fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,
        width:root.scrollWidth,box:[rect.x,rect.y,rect.width,rect.height],
        family:getComputedStyle(el).fontFamily,
        hints:document.querySelectorAll('link[href*="fonts.googleapis.com"],link[href*="fonts.gstatic.com"]').length};
    });
    assert.equal(requests,dir===before?1:0);
    if (dir===after) assert.equal(sample.hints,0);
    if(dir===after) assert(sample.width<=width,JSON.stringify({route,width,sample}));
    return {requests,...sample};
  } finally {await page.close();}
}
(async()=>{
  const results=[];
  for (const engine of ['chromium','firefox','webkit']) {
    const browser=await playwright[engine].launch({channel:engine==='chromium'?'chrome':undefined});
    try {
      for (const route of cases) for (const width of [390,1440]) {
        const a=await visit(browser,before,route,width,0);
        const b=await visit(browser,after,route,width,0);
        assert.equal(a.family,b.family);
        assert.deepEqual(a.box,b.box);
        results.push({engine,version:browser.version(),route,width,before:a.width,after:b.width,box:b.box,family:b.family});
      }
      if (engine==='chromium') {
        for (const variant of 'ABBABAAB') {
          const sample=await visit(browser,variant==='A'?before:after,'',390,2500);
          assert(sample.fcp>0);
          results.push({engine,variant,...sample});
        }
      }
    } finally {await browser.close();}
  }
  console.log(JSON.stringify(results));
})();
