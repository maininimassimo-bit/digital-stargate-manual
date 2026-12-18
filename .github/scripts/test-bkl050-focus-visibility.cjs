const playwright = require('playwright');
const fs = require('node:fs');
const base = process.env.DSG_TEST_BASE_URL;
const engine = process.env.DSG_ENGINE || 'chromium';

(async () => {
  const browser = await playwright[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL || undefined});
  const rows = [];
  try {
    for (const width of [390,1440]) {
      const page = await browser.newPage({viewport:{width,height:720},reducedMotion:'reduce'});
      await page.route('**/*',r => new URL(r.request().url()).origin === new URL(base).origin ? r.continue() : r.abort());
      for (const path of ['','roadmap/','documentation/','status/','analytics/']) {
        await page.goto(base+path,{waitUntil:'domcontentloaded'});
        await page.waitForFunction(() => document.querySelector('link[data-dsg-enterprise-navigation]')?.sheet != null);
        if (path === 'documentation/') await page.waitForFunction(() => window.DSGEnterpriseSearch?.getResults().length > 0);
        if (path === 'roadmap/') await page.waitForSelector('[data-roadmap-waves] details',{state:'attached'});
        await page.keyboard.press('Tab');
        await page.waitForFunction(() => document.activeElement.matches('.md-skip'));
        await page.keyboard.press('Enter');
        await page.waitForFunction(() => location.hash && document.getElementById(location.hash.slice(1))?.closest('main'));
        await page.waitForTimeout(300);
        const row = {path,width,forward:0,backward:0,hidden:[],partial:0};
        for (const key of ['Tab','Shift+Tab']) {
          const forward = key === 'Tab';
          const limit = forward ? 25 : row.forward;
          for (let i=0;i<limit;i++) {
            await page.keyboard.press(key);
            await page.waitForTimeout(70);
            const sample = () => page.evaluate(() => {
              const e=document.activeElement;
              if (!e.closest('main')) return null;
              const points=[];
              for (const r of e.getClientRects()) {
                for (const dx of [.1,.5,.9]) for (const dy of [.1,.5,.9]) {
                  const hit=document.elementFromPoint(r.x+r.width*dx,r.y+r.height*dy);
                  points.push(e.contains(hit)?'self':hit?.className?.toString().slice(0,55)||'outside');
                }
              }
              const r=e.getBoundingClientRect();
              return {tag:e.tagName,cls:e.className,label:(e.getAttribute('aria-label')||e.innerText||e.id||'').trim().slice(0,50),
                y:Math.round(r.y),h:Math.round(r.height),hits:points.filter(x=>x==='self').length,total:points.length,cover:[...new Set(points)]};
            });
            let result = await sample();
            if (result && result.hits < result.total) {
              // Wait for native focus scrolling and the floating button to settle.
              await page.waitForTimeout(500);
              result = await sample();
            }
            if (!result) break;
            row[forward?'forward':'backward']++;
            if (!result.hits) row.hidden.push({key,i,...result});
            else if (result.hits<result.total) {
              row.partial++;
              (row.edges ??= []).push({key,i,...result});
            }
          }
        }
        console.log(width,path||'/',row.forward,row.backward,row.hidden.length,row.partial);
        rows.push(row);
      }
      await page.close();
    }
  } finally {await browser.close();}
  if (process.env.DSG_AX_OUTPUT) fs.writeFileSync(process.env.DSG_AX_OUTPUT,JSON.stringify(rows,null,2)+'\n');
  if (rows.some(r=>!r.forward||!r.backward||r.hidden.length)) throw Error('Review keyboard visibility results');
})().catch(err=>{console.error(err);process.exitCode=1;});
