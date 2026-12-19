const assert=require('node:assert/strict');const engine=process.env.DSG_ENGINE||'chromium';const browserType=require('playwright')[engine];
(async()=>{const browser=await browserType.launch({headless:true,...(process.env.DSG_BROWSER_CHANNEL?{channel:process.env.DSG_BROWSER_CHANNEL}:{})});try{
 const base=process.env.DSG_TEST_BASE_URL||'http://127.0.0.1:8766/digital-stargate-manual/';const page=await browser.newPage({viewport:{width:1157,height:900}});await page.clock.install();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());await page.goto(base+'analytics/dashboard/');const host=page.locator('[data-executive-dashboard]');await host.waitFor();
 await page.evaluate(()=>document.fonts.ready.then(()=>undefined));
 // Allow fonts and Material layout to settle before filtering and changing breakpoints.
 const settle=()=>page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
 await settle();

 assert.equal(await host.locator('.dsg-kpi-card').count(),21);assert.equal(await host.locator('#executive-sessions tbody tr').count(),12);
 const matches=await host.locator('#executive-sessions tbody tr').evaluateAll(rows=>rows.filter(r=>r.textContent.includes('QUATTRO')).length);await host.locator('[data-executive-search]').fill('QUATTRO');assert.equal(await host.locator('#executive-sessions tbody tr:visible').count(),matches);await host.locator('[data-executive-search]').fill('');
 await settle();
 for(const width of [1440,1157,768,390]){await page.setViewportSize({width,height:900});await settle();for(const theme of ['dark','light']){await page.evaluate(t=>window.DSGThemeService.setTheme(t),theme);await settle();assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));}}
 if(process.env.DSG_EXEC_SCREENSHOT){await page.setViewportSize({width:1157,height:900});await page.evaluate(()=>{window.DSGThemeService.setTheme('dark');scrollTo(0,0)});await page.screenshot({path:process.env.DSG_EXEC_SCREENSHOT,fullPage:true});}
 await page.setViewportSize({width:390,height:900});
 const table=host.locator('#executive-sessions .dsg-table-wrap');
 assert.equal(await host.locator('[role="region"][tabindex="0"][aria-label]').count(),4);
 await table.focus();
 await page.keyboard.press('ArrowRight');
 await page.waitForFunction(()=>document.querySelector('#executive-sessions .dsg-table-wrap').scrollLeft>0,null,{timeout:5000});
 const search=host.locator('[data-executive-search]');
 await host.locator('details').evaluateAll(nodes=>nodes.forEach(node=>node.open=true));
 const verifyTables=async()=>{
   for(const [name,columns,key] of [['Ore di integrazione per target',6,1],['Prestazioni per configurazione',8,0],['Ultime sessioni osservative',10,0]]){
     const grid=host.getByRole('table',{name,exact:true});
     assert.equal(await grid.getByRole('columnheader').count(),columns,name);
     const rows=grid.locator('tbody tr:visible');
     assert.equal(await grid.getByRole('rowheader').count(),await rows.count(),name);
     assert(await rows.evaluateAll((list,index)=>list.every(row=>{
       const cell=row.cells[index];
       return cell.matches('th[scope="row"]') && cell.textContent.trim() && getComputedStyle(cell).position==='static';
     }),key),name);
   }
 };
 await settle();
 await verifyTables();
 await search.fill('QUATTRO');
 await search.evaluate(el=>el.setSelectionRange(1,4));
 let requests=0;
 const html=await(await page.request.get(base+'analytics/dashboard/')).text();await page.route('**/analytics/dashboard/',r=>{requests++;return r.fulfill({status:200,contentType:'text/html',body:html.replace(/data-snapshot="[^"]+"/,'data-snapshot="next"').replace('Dal cielo al dato.','Nuovo snapshot')});});await page.clock.fastForward(300001);await page.getByRole('heading',{name:'Nuovo snapshot',exact:true}).waitFor();
 const state=await search.evaluate(el=>({value:el.value,start:el.selectionStart,end:el.selectionEnd,focused:document.activeElement===el,open:document.querySelectorAll('[data-executive-dashboard] details[open]').length}));
 await settle();
 await verifyTables();
 console.log(engine,state);
 assert.deepEqual(state,{value:'QUATTRO',start:1,end:4,focused:true,open:2});
 assert.equal(await host.locator('#executive-sessions tbody tr:visible').count(),matches);
 const pause=page.locator('[data-executive-pause]');
 await pause.focus();
 await page.keyboard.press('Space');
 await page.clock.fastForward(600001);
 assert.equal(requests,1);
 await page.route('**/analytics/dashboard/',r=>r.fulfill({status:503,body:'unavailable'}));await pause.click();await page.getByText('Aggiornamento non verificabile:',{exact:false}).waitFor();assert.equal(await host.getAttribute('data-snapshot'),'next');
 assert.equal(await search.inputValue(),'QUATTRO');
 const publish=async body=>{
   await page.route('**/analytics/dashboard/',r=>r.fulfill({status:200,contentType:'text/html',body}));
   await page.clock.fastForward(300001);
 };
 const summary=host.locator('#executive-targets summary');
 await summary.focus();
 await publish(html.replace(/data-snapshot="[^"]+"/,'data-snapshot="restored"'));
 await page.waitForSelector('[data-snapshot="restored"]');
 assert(await summary.evaluate(el=>document.activeElement===el));
 assert.equal(await search.inputValue(),'QUATTRO');
 await publish(html.replace('data-executive-search','data-search-missing'));
 await page.getByText('Aggiornamento non verificabile:',{exact:false}).waitFor();
 assert.equal(await host.getAttribute('data-snapshot'),'restored');
 assert.equal(await host.locator('#executive-sessions tbody tr:visible').count(),matches);
 assert.deepEqual(errors,[]);console.log('PASS executive dashboard: preserved KPI/table counts, search, mobile/themes, new snapshot and failure notice');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
