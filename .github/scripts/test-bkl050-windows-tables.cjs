// Read Windows UI Automation only in the browser window with a unique random title.
const {chromium,firefox}=require('playwright');
const channel=process.env.DSG_BROWSER_CHANNEL||'chrome';
const {execFileSync}=require('node:child_process');
const path=require('node:path');
const assert=require('node:assert/strict');
const baseline=require('../../docs/project/evidence/BKL-050-PDF-READING-2026-12-19.json').results;
const site=process.env.DSG_UIA_SITE;
const base='https://maininimassimo-bit.github.io/digital-stargate-manual/';
assert(/^DSG_BKL050_[0-9a-f]{32}$/.test(process.env.DSG_UIA_DESKTOP || ''),'Use the Windows desktop launcher');
const normalize=value=>value.normalize('NFC').replace(/\s+/g,' ').trim();
(async()=>{
  assert(['chrome','msedge','firefox'].includes(channel));
  const browser=channel==='firefox'
    ? await firefox.launch({headless:false,firefoxUserPrefs:{'accessibility.force_disabled':-1}})
    : await chromium.launch({channel,headless:false,args:['--force-renderer-accessibility']});
  try{
    const results=[];
    const scope=process.env.DSG_UIA_SCOPE||'alternatives';
    const offline=scope==='offline';
    if(offline)assert(site,'Set DSG_UIA_SITE to the extracted review folder');
    const offlineDocs=offline?require('../../docs/project/evidence/BKL-050-R6-CELLS-2026-12-30.json')
      .results.map(x=>({document:x.file})):[];
    const extra={incidents:'operations/incidents/',eagle:'operations/incidents/INC-20261222-EAGLE3/',ups:'operations/collaudo-powerwalker-vevor/',sms:'operations/continuita-ups-avvisi-sms/',
      dashboard:'analytics/dashboard/',router:'operations/lte-manciano-2026-12-17/Audit-router-2026-12-17/'};
    assert(['alternatives','power','offline'].includes(scope)||Object.hasOwn(extra,scope));
    for(const entry of offline?offlineDocs:scope==='alternatives'?baseline:scope==='power'?[{document:'ups'},{document:'sms'}]:[{document:scope}]){
      const name=path.basename(entry.document,'.pdf');
      const route=extra[name]||(/^\d/.test(name)?'session-reports/'+name.slice(0,4)+'/'+name.slice(5,7)+'/'+name+'/report-sessione/':
        'operations/lte-manciano-2026-12-17/'+name+'/');
      const page=await browser.newPage({serviceWorkers:'block',offline});
      if(offline){
        const address=require('node:url').pathToFileURL(path.resolve(site,name+'.html')).href;
        await page.route(/^https?:/,r=>r.abort());
        await page.goto(address);
        assert.equal(page.url(),address);
        assert(await page.evaluate(()=>document.styleSheets.length===1 && getComputedStyle(document.body).color==='rgb(17, 40, 60)'));
      }else{
        await page.route('**/*',r=>r.request().method()==='GET' && r.request().url().startsWith(base)?r.continue():r.abort());
        if(site){
          if(['ups','sms','incidents','eagle'].includes(name)){
            await page.route(base+'styles/extra.css*',r=>r.fulfill({
              path:path.resolve(site,'styles/extra.css'),contentType:'text/css'
            }));
          }
          await page.route(base+route,r=>r.fulfill({
            path:path.resolve(site,route,'index.html'),contentType:'text/html; charset=utf-8'
          }));
        }
        const response=await page.goto(base+route);
        assert.equal(response.status(),200);
      }
      const marker='BKL050-'+require('node:crypto').randomUUID();
      await page.evaluate(m=>document.title=m,marker);

      await require('./bkl050-open-table-details.cjs')(page);
      if(scope==='dashboard')await page.locator('table[data-executive-records]').first().scrollIntoViewIfNeeded();
      const expected=await page.locator('article table').evaluateAll(tables=>tables.map(t=>[...t.rows].map(r=>[...r.cells].map(c=>c.innerText))));
      assert(expected.length);
      if(['ups','sms','incidents','eagle'].includes(name)){
        assert(await page.locator('article th').evaluateAll(headers=>
          headers.every(h=>h.innerText.trim()===h.textContent.trim())),'Changed header capitalization');
      }
      const offsets=await page.locator('article table').evaluateAll(tables=>tables.map(t=>{
        const labels=[...t.rows].slice(1).map(r=>{
          const headers=r.querySelectorAll('th[scope="row"]');
          if(headers.length!==1)throw Error('Missing or ambiguous row label');
          return headers[0].cellIndex;
        });
        if(new Set(labels).size!==1)throw Error('Nonuniform header position');
        return labels[0];
      }));
      await page.waitForTimeout(500);
      const actual=JSON.parse(execFileSync('powershell.exe',['-NoProfile','-NonInteractive','-File',
        path.join(__dirname,'bkl050-windows-tables.ps1'),marker,offsets.join(',')],{timeout:600000,maxBuffer:8000000,encoding:'utf8'}));
      assert.equal(actual.length,expected.length,name);
      const digest=require('node:crypto').createHash('sha256');
      let cells=0;
      for(const [i,t] of actual.entries()){
        const rows=expected[i];
        assert.equal(t.height,rows.length);
        assert.equal(t.width,rows[0].length);
        assert.equal(t.cells.length,(t.height-1)*(t.width-1));
        for(const [k,item] of t.cells.entries()){
          const r=1+Math.floor(k/(t.width-1)), label=offsets[i], j=k%(t.width-1), c=j<label?j:j+1;
          assert.deepEqual([item.row,item.column,item.value].map(normalize),
            [rows[r][label],rows[0][c],rows[r][c]].map(normalize),[name,i,r,c].join(' '));
          digest.update(JSON.stringify([i,r,c,...[item.row,item.column,item.value].map(normalize)])+'\n');
          cells++;
        }
      }
      if(name==='ups'||name==='sms'){
        const empty=actual.flatMap(t=>t.cells).filter(c=>normalize(c.value)==='').length;
        assert.deepEqual([actual.length,cells,empty],name==='ups'?[3,65,60]:[6,48,0]);
      }
      if(name==='incidents')assert(actual.length===1 && cells>=3);
      if(name==='eagle')assert.deepEqual([actual.length,cells],[3,30]);
      results.push({name,tables:actual.length,cells,sha256:digest.digest('hex')});
      console.error(name,actual.length,cells);
      await page.close();
    }
    if(offline){
      assert.equal(new Set(results.map(x=>x.name)).size,33);
      assert.equal(results.reduce((n,x)=>n+x.tables,0),73);
      assert.equal(results.reduce((n,x)=>n+x.cells,0),12130);
    }
    console.log(JSON.stringify({scope,html:offline?'offline':site?'local':'published',channel,version:browser.version(),windows:require('node:os').release(),results}));
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
