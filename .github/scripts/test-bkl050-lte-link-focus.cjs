// Check the public HTML alternatives without activating links.
const playwright = require('playwright');
const engine = process.env.DSG_ENGINE || 'firefox';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const baseline = require('../../docs/project/evidence/BKL-050-FIREFOX-PDF-2026-12-19.json');
const published = 'https://maininimassimo-bit.github.io/digital-stargate-manual/';
const base = process.env.DSG_TEST_BASE_URL || published;
const prefix = 'operations/lte-manciano-2026-12-17/';

async function inspect(browser, file, width) {
  const page = await browser.newPage({viewport:{width,height:800},reducedMotion:'reduce'});
  const name = path.basename(file,'.pdf');
  const expected = JSON.parse(fs.readFileSync(path.resolve(process.argv[2],name+'.json'),'utf8'));
  try {
    await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base) ? r.continue() : r.abort());
    const response = await page.goto(base+prefix+name+'/',{waitUntil:'load'});
    assert.equal(response.status(),200);
    const links = page.locator('article a[href]');
    assert.equal(expected.length,baseline.results.find(row=>row.file===file).expectedLinks);
    const original = {
      'audit-v11': 'Audit-router-2026-12-17.pdf',
      'relazione-v10': 'Relazione-tecnica.pdf',
      'riepilogo-v10': 'Riepilogo-tecnico.pdf',
      profili: 'Profili-DEM-Fresnel.pdf'
    };
    const intro = [[published+prefix+original[name],name==='profili'?'PDF dei profili':'PDF originale']];
    if (name!=='profili') intro.push([published+prefix,'studio LTE']);
    const positions = await links.evaluateAll((els,{refs,base,published})=>{
      const destination = a => a.href.startsWith(base) ? published+a.href.slice(base.length) : a.href;
      const result=[];
      let start=0;
      for (const [url,title] of refs) {
        const pos=els.findIndex((a,i)=>i>=start && destination(a)===url && a.textContent.trim()===title);
        if (pos<0) throw Error('Missing link '+title);
        result.push(pos);
        start=pos+1;
      }
      return result;
    },{refs:[...intro,...expected],base,published});
    const first = links.nth(positions[0]);
    await first.focus();
    await page.keyboard.press('Shift+Tab');
    const hidden=[];
    for (const [i,pos] of positions.entries()) {
      const current = links.nth(pos);
      for (let k=0;k<60;k++) {
        await page.keyboard.press('Tab');
        if (await current.evaluate(a=>a===document.activeElement)) break;
      }
      const visible = await current.evaluate(async a=>{
        if (a!==document.activeElement) throw Error('Unreachable '+a.textContent);
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
        return [...a.getClientRects()].some(r=>{
          const x=(Math.max(0,r.left)+Math.min(innerWidth,r.right))/2;
          const y=(Math.max(0,r.top)+Math.min(innerHeight,r.bottom))/2;
          return a.contains(document.elementFromPoint(x,y));
        });
      });
      if (!visible) hidden.push(i+1);
    }
    await page.keyboard.press('Tab');
    const last=links.nth(positions.at(-1));
    const exit=await last.evaluate(a=>document.activeElement!==a);
    await page.keyboard.press('Shift+Tab');
    const back=await last.evaluate(a=>document.activeElement===a);
    assert.deepEqual(hidden,[],file+' '+width);
    assert(exit && back,file+' '+width);
    return {file,width,links:expected.length,introLinks:intro.length,hidden,exit,back};
  } finally {await page.close();}
}
(async()=>{
  const headed = process.env.DSG_PDF_HEADED === '1';
  const browser=await playwright[engine].launch({headless:!headed,
    channel:engine==='chromium' ? process.env.DSG_BROWSER_CHANNEL : undefined});
  try {
    const results=[];
    for (const width of [1280,390]) {
      for (const {file,expectedLinks} of baseline.results) {
        if (expectedLinks) results.push(await inspect(browser,file,width));
      }
    }
    assert.equal(results.length,8);
    console.log(JSON.stringify({engine,version:browser.version(),headed,results}));
  } finally {await browser.close();}
})();
