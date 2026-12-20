const assert=require('node:assert/strict');
const engine=process.env.DSG_ENGINE||'chromium';
const base=process.env.DSG_TEST_BASE_URL;
(async()=>{
  const browser=await require('playwright')[engine].launch({channel:process.env.DSG_BROWSER_CHANNEL||undefined});
  try {
    const page=await browser.newPage({viewport:{width:320,height:800}});
    const errors=[];
    page.on('pageerror',e=>errors.push([page.url(),page.viewportSize().width,e.message]));
    await page.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());
    let total=0, tested=0;
    const root='operations/lte-manciano-2026-12-17/';
    const files=require('node:fs').readdirSync('docs/'+root,{recursive:true})
      .filter(f=>f.endsWith('.md')).map(f=>f.split(require('node:path').sep).join('/')).sort();
    const required=['TerB','TerA','Cbis','WANplex','B2B1','Visita-Manciano','Audit-router-2026-12-17',
      'index','E05','FA','FB','HA','profili','relazione-v10','riepilogo-v10','audit-v11'];
    for(const name of required) assert(files.includes(name+'.md'),name);
    for(const file of files){
      const slug=file.slice(0,-3);
      const route=file.replace(/(?:^|\/)index\.md$/,m=>m.startsWith('/')?'/':'').replace(/\.md$/,'/');
      const response=await page.goto(base+root+route);
      assert.equal(response.status(),200,slug);
      const source=await response.text();
      assert.equal((source.match(/data-dsg-shortcuts/g)||[]).length,1,slug);
      assert.equal(await page.locator('.md-footer [data-dsg-shortcuts]:enabled').count(),1,slug);
      if(required.includes(slug)){
        assert(source.includes('class="dsg-breadcrumb"') && source.includes('class="dsg-page-nav"'),slug);
        const navigation=await page.evaluate(()=>{
          const links=[...document.querySelectorAll('.md-nav--primary a.md-nav__link')]
            .filter(a=>a.getAttribute('href') && !a.getAttribute('href').startsWith('#') && a.textContent.trim());
          const index=links.findIndex(a=>a.href===location.href);
          const title=document.querySelector('article h1').cloneNode(true);
          title.querySelectorAll('.headerlink').forEach(el=>el.remove());
          return {
            index,
            title:title.textContent.trim(),
            crumbs:[...document.querySelectorAll('article .dsg-breadcrumb [aria-current]')].map(e=>e.textContent),
            expected:[links[index-1],links[index+1]].filter(Boolean).map(a=>[a.href,a.textContent.trim()]),
            actual:[...document.querySelectorAll('article .dsg-page-nav a')].map(a=>[a.href,a.querySelector('.dsg-page-nav__title').textContent])
          };
        });
        assert(navigation.index>=0,slug);
        assert.deepEqual(navigation.crumbs,[navigation.title],slug);
        assert.deepEqual(navigation.actual,navigation.expected,slug);
      }
      const tables=page.locator('article table');
      if(!required.includes(slug) && !await tables.count()) continue;
      const custom=['profili','relazione-v10','riepilogo-v10','audit-v11'].includes(slug);
      const wraps=page.locator('article .md-typeset__scrollwrap');
      if(!custom) {
        await wraps.first().waitFor();
        assert.equal(await wraps.count(),await tables.count(),slug);
        assert.equal(await page.locator('article [data-static-scroll]').count(),0,slug);
      } else {
        const closed=await page.locator('article details:not([open]) > summary').all();
        for(const item of closed.reverse()) await item.press('Enter');
      }
      const structure=await tables.evaluateAll(nodes=>nodes.map(t=>{
        const cols=Array.from(t.tHead.rows[0].cells);
        const rows=Array.from(t.tBodies[0].rows);
        const key=cols[0].textContent.trim()==='Priorità'?1:0;
        return {
          name:t.getAttribute('aria-label') || t.caption?.textContent.trim(),
          columns:cols.length,
          rows:rows.length,
          valid:cols.every(c=>c.matches('th[scope="col"]')) &&
            rows.every(r=>r.cells.length===cols.length && r.cells[key].matches('th[scope="row"]') &&
              r.cells[key].textContent.trim() && r.querySelectorAll('th').length===1)
        };
      }));
      assert(structure.length>0,slug);
      assert(structure.every(t=>t.valid && t.name && t.rows>0),slug+' '+JSON.stringify(structure));
      if(slug==='HA'){
        for(const label of ['Campioni e valori mediani del segnale per SIM','Proposte H-B e prove di accettazione']){
          assert(structure.some(t=>t.name===label),label);
        }
      }
      if(slug==='TerB'){
        assert(structure.some(t=>t.name==='Monitoraggio dei consumi e dei limiti per ciclo SIM' && t.columns===4));
        for(const label of ['Cronologia della verifica SMS del 19 dicembre 2026','Diagnosi dei consumi e della soglia SIM2']){
          assert(structure.some(t=>t.name===label && t.columns===2),label);
        }
      }
      assert.equal(new Set(structure.map(t=>t.name)).size,structure.length);
      const columns=structure.reduce((n,t)=>n+t.columns,0);
      const headers=structure.reduce((n,t)=>n+t.rows,0);
      assert.equal(await page.getByRole('rowheader').count(),headers);
      assert.equal(await page.getByRole('columnheader').count(),columns);
      if(engine==='chromium'){
        const session=await page.context().newCDPSession(page);
        const {nodes}=await session.send('Accessibility.getFullAXTree');
        const names=role=>nodes.filter(n=>!n.ignored && n.role.value===role).map(n=>n.name.value);
        assert.deepEqual(names('table'),structure.map(t=>t.name));
        assert.equal(names('rowheader').filter(Boolean).length,headers);
        assert.equal(names('columnheader').filter(Boolean).length,columns);
        await session.detach();
      }
      console.log('headers',slug||'index',columns,headers);
      total+=structure.length;
      // The profile and transcript regions have their own keyboard tests.
      if(custom) continue;
      const check=async width=>{
        await page.setViewportSize({width,height:800});
        await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))));
        const results=await wraps.evaluateAll(nodes=>nodes.map(w=>({
          wide:w.scrollWidth>w.clientWidth,
          stop:w.getAttribute('tabindex'),
          name:w.getAttribute('aria-label'),
          role:w.getAttribute('role')
        })));
        const names=new Set();
        for(const row of results){
          assert.equal(row.stop,row.wide?'0':null,slug+' '+width+' '+JSON.stringify(row));
          if(row.wide){
            assert.equal(row.role,'group');
            assert(row.name.includes(' · ') && !row.name.includes('¶') && !names.has(row.name));
            names.add(row.name);
          }else assert(!row.role && !row.name);
        }
        return results;
      };
      const rows=await check(320);

      for(const [i,row] of rows.entries()){
        if(!row.wide)continue;
        const wrap=wraps.nth(i);
        // Place a predictable Tab predecessor immediately before the scroll area.
        await wrap.evaluate(w=>{
          const before=document.createElement('button');
          before.textContent='Start';
          w.before(before);
          before.focus();
        });
        await page.keyboard.press('Tab');
        assert(await wrap.evaluate(w=>document.activeElement===w));
        await page.keyboard.press('ArrowRight');
        await page.waitForFunction(()=>document.activeElement.scrollLeft>0);
        await page.keyboard.press('Tab');
        assert(await wrap.evaluate(w=>document.activeElement!==w));
        await wrap.evaluate(w=>w.previousElementSibling.remove());
        tested++;
      }
      await check(1440);
      assert.deepEqual(await check(320),rows);
      console.log(slug||'index',rows.length,rows.filter(r=>r.wide).length);
    }
    assert(tested>0);
    assert.deepEqual(errors,[]);
    console.log(engine,total,tested,'PASS');
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
