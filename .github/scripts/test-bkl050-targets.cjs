const assert = require('node:assert/strict');
const playwright = require('playwright');
const base = process.env.DSG_TEST_BASE_URL;
const engine = process.env.DSG_ENGINE || 'chromium';

async function checkTargets(links) {
  const count = await links.count();
  assert(count > 0);
  for (let i=0;i<count;i++) {
    const link=links.nth(i);
    const info=await link.evaluate(el=>{
      el.scrollIntoView({block:'center',inline:'center',behavior:'instant'});
      const r=el.getBoundingClientRect();
      const cx=r.x+r.width/2, cy=r.y+r.height/2;
      const hit=[-11,0,11].every(x=>[-11,0,11].every(y=>el.contains(document.elementFromPoint(cx+x,cy+y))));
      return {hit,width:r.width,height:r.height,text:el.innerText};
    });
    assert(info.width>=44 && info.height>=44 && info.hit,JSON.stringify(info));
  }
  return count;
}

(async()=>{
  const browser=await playwright[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    for(const width of [320,390,1440]) {
      const page=await browser.newPage({viewport:{width,height:800},hasTouch:width<1000,reducedMotion:'reduce'});
      await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
      await page.goto(base+'portal-map/');
      const quick=await checkTargets(page.locator('#accessi-rapidi + ul a'));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Directory overflow');
      await page.goto(base+'session-comparison/');
      const chart=page.locator('.dsg-sky-chart');
      await chart.waitFor();
      const control=chart.locator('summary');
      if(width<1000) await control.tap(); else await control.click();
      const links=chart.locator('[data-sky-session]');
      const urls=await links.evaluateAll(nodes=>nodes.map(a=>[a.innerText.trim(),a.getAttribute('href')]));
      const points=await chart.locator('[data-sky-point]').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href')));
      const data=await (await page.request.get(base+'data/session-comparison-projection.json')).json();
      assert.deepEqual(urls.map(([id])=>id).sort(),data.includedSessions.map(s=>s.sessionId).sort());
      assert.deepEqual(urls.map(([,href])=>href),points);
      for(const [id,href] of urls) assert.equal(href,'../scientific-session-detail/?sessionId='+encodeURIComponent(id));
      const nights=await checkTargets(links);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Comparison overflow');
      const destination=new URL(points.at(-1),page.url()).href;
      if(width<1000) await links.last().tap(); else await links.last().click();
      await page.waitForURL(destination,{waitUntil:'domcontentloaded'});
      console.log(engine,width,quick,nights,'detail opened');
      await page.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
