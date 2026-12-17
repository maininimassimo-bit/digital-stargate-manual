const { chromium } = require('playwright');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const root = path.resolve(process.argv[2]);
const output = process.argv[3];
const types = { '.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml','.woff2':'font/woff2' };
const server = http.createServer((request,response) => {
  let target = path.resolve(root,'.'+decodeURIComponent(new URL(request.url,'http://127.0.0.1').pathname));
  if(target!==root&&!target.startsWith(root+path.sep)){response.writeHead(403);response.end();return;}
  if(fs.existsSync(target)&&fs.statSync(target).isDirectory())target=path.join(target,'index.html');
  if(!fs.existsSync(target)){response.writeHead(404);response.end();return;}
  response.setHeader('Content-Type',types[path.extname(target)]||'application/octet-stream');fs.createReadStream(target).pipe(response);
});
const assert = require('node:assert/strict');
(async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = 'http://127.0.0.1:' + server.address().port + '/';
  const browser = await chromium.launch({channel:process.env.DSG_BROWSER_CHANNEL || undefined});
  const rows = [];
  try {
    for (const width of [390,1440]) {
      for (const route of ['', 'roadmap/', 'status/', 'analytics/']) {
        console.log(width,route); const page = await browser.newPage({viewport:{width,height:900},colorScheme:'light'});
        await page.route('**/*', r => r.request().url().startsWith(base) ? r.continue() : r.abort());
        await page.addInitScript(() => {
          localStorage.setItem('dsg-theme-preference','light'); window.events = [];
          new PerformanceObserver(list => {
            for (const e of list.getEntries()) if (e.interactionId)
              window.events.push({name:e.name,id:e.interactionId,duration:e.duration,start:e.startTime});
          }).observe({type:'event',durationThreshold:16});
        });
        await page.goto(base+route);
        await page.waitForTimeout(1000);
        const measure = async (action,perform,verify) => {
          const start = await page.evaluate(() => performance.now());
          await perform();
          await page.waitForFunction(verify,null,{timeout:5000});
          await page.waitForTimeout(800);
          const events = await page.evaluate(t => window.events.filter(e => e.start >= t),start);
          rows.push({width,route,action,verified:true,maxObservedMs:events.length ? Math.max(...events.map(e=>e.duration)) : null,events});
        };
        if (width===390) {
          await measure('drawer',()=>page.locator('header label[for="__drawer"]').click(),()=>document.querySelector('#__drawer').checked);
        } else {
          await measure('theme',()=>page.locator('[data-dsg-theme]').first().click(),()=>document.body.dataset.mdColorScheme==='slate');
          const search = page.locator('.md-search__input');
          await page.locator('[data-dsg-search]').click(); await search.click();
          await measure('search',()=>search.pressSequentially('roadmap',{delay:100}),()=>document.querySelector('.md-search-result__link') && document.querySelector('.md-search__input').value==='roadmap');
        }
        await page.close();
      }
    }
    assert.equal(rows.length,12);
    fs.writeFileSync(output,JSON.stringify({scope:'Synthetic Chromium, local build, unthrottled desktop and narrow viewport. Event Timing >=16ms. Null means no qualifying event observed. Not field INP.',browser:browser.version(),rows},null,2));
    console.table(rows.map(({events,...row})=>row));
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>server.close());
