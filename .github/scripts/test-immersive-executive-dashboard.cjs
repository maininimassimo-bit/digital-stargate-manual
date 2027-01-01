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
 const verifyMonths=async()=>{
   const months=host.locator('#executive-months');
   const bars=await months.locator('svg rect').evaluateAll(nodes=>nodes.map(bar=>{
     const title=bar.querySelector('title').textContent;
     const [name,hours]=title.split(': ');
     const count=bar.nextElementSibling.nextElementSibling.nextElementSibling.textContent;
     return {name,hours,count};
   }));
   assert(bars.length>0);
   assert.equal(await months.getByRole('article').count(),bars.length);
   for(const {name,hours,count} of bars){
     const card=months.getByRole('article',{name,exact:true});
     const tree=await card.ariaSnapshot();
     assert(tree.includes(hours+' di integrazione') && tree.includes(count),tree);
     const meter=card.getByRole('meter',{name:'Efficienza '+name,exact:true});
     assert.equal(await meter.getAttribute('aria-valuetext'),(await card.locator('span').last().textContent()).split(' ')[0]);
   }
 };
 const verifyContext=async()=>{
   const notes=host.locator('.dsg-kpi-note,[data-executive-coverage]');
   assert.equal(await notes.count(),22);
   assert(await host.locator('.dsg-ex-months article').evaluateAll(cards=>cards.every(card=>
     card.clientWidth>0 && card.scrollWidth<=card.clientWidth+1 && card.scrollHeight<=card.clientHeight+1)));
   assert.equal(await host.getByText(/^Sessioni con dati: [0-9]+ su [0-9]+$/).count(),2);
   assert(await notes.evaluateAll(items=>items.every(el=>{
     const box=el.getBoundingClientRect();
     return box.width>0 && box.height>0 && el.scrollWidth<=el.clientWidth+1 &&
       el.scrollHeight<=el.clientHeight+1 && getComputedStyle(el).visibility==='visible';
   })));
 };
 for(const width of [1440,1157,768,390,320]){
   await page.setViewportSize({width,height:900});
   await settle();
   for(const theme of ['dark','light']){
     await page.evaluate(t=>window.DSGThemeService.setTheme(t),theme);
     await settle();
     assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
     await verifyContext();
   }
 }
 if(process.env.DSG_EXEC_SCREENSHOT){await page.setViewportSize({width:1157,height:900});await page.evaluate(()=>{window.DSGThemeService.setTheme('dark');scrollTo(0,0)});await page.screenshot({path:process.env.DSG_EXEC_SCREENSHOT,fullPage:true});}
 await page.setViewportSize({width:390,height:900});
 await settle();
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
 await verifyMonths();
 await verifyContext();
 const results=host.locator('#executive-sessions [data-executive-results][role="status"][aria-atomic="true"]');
 assert.equal(await results.count(),1);
 assert.equal(await results.textContent(),'Sessioni visualizzate: 12');
 const boundary=await host.locator('#executive-sessions tbody tr').evaluateAll(rows=>{
   const cells=rows.flatMap(row=>[...row.cells].map(cell=>cell.textContent.trim().toLowerCase()));
   for(const row of rows){
     const left=row.cells[0].textContent.trim().slice(-2);
     const right=row.cells[1].textContent.trim().slice(0,7).toLowerCase();
     const term=left+right;
     if(right.length>=4&&!cells.some(text=>text.includes(term)))return term;
   }
 });
 assert(boundary,'Expected distinct adjacent session and setup fields');
 await search.pressSequentially(boundary);
 assert.equal(await host.locator('#executive-sessions tbody tr:visible').count(),0);
 await search.fill('');
 await search.pressSequentially('quattro');
 assert.equal(await results.textContent(),'Sessioni visualizzate: '+matches);
 await search.fill('nessun-risultato-12345');
 assert.equal(await host.locator('#executive-sessions tbody tr:visible').count(),0);
 assert.equal(await results.textContent(),'Nessuna sessione trovata. Modifica o cancella la ricerca.');
 assert(await results.isVisible());
 assert(await search.evaluate(el=>document.activeElement===el));
 await search.fill('  quattro  ');
 assert.equal(await results.textContent(),'Sessioni visualizzate: '+matches);
 await search.fill('QUATTRO');
 await search.evaluate(el=>el.setSelectionRange(1,4));
 await settle();
 let requests=0;
 const version=id=>html.replace(/data-snapshot="[^"]+"/,'data-snapshot="'+id.repeat(64)+'"');
 const html=await(await page.request.get(base+'analytics/dashboard/')).text();await page.route('**/analytics/dashboard/',r=>{requests++;return r.fulfill({status:200,contentType:'text/html',body:version('a').replace('Dal cielo al dato.','Nuovo snapshot')});});await page.clock.fastForward(300001);await page.getByRole('heading',{name:'Nuovo snapshot',exact:true}).waitFor();
 const state=await search.evaluate(el=>({value:el.value,start:el.selectionStart,end:el.selectionEnd,focused:document.activeElement===el,open:document.querySelectorAll('[data-executive-dashboard] details[open]').length}));
 await settle();
 await verifyTables();
 await verifyMonths();
 await verifyContext();
 assert.equal(await results.count(),1);
 assert.equal(await results.textContent(),'Sessioni visualizzate: '+matches);
 console.log(engine,state);
 assert.deepEqual(state,{value:'QUATTRO',start:1,end:4,focused:true,open:2});
 assert.equal(await host.locator('#executive-sessions tbody tr:visible').count(),matches);
 const pause=page.locator('[data-executive-pause]');
 await pause.focus();
 await page.keyboard.press('Space');
 await page.clock.fastForward(600001);
 assert.equal(requests,1);
 await page.route('**/analytics/dashboard/',r=>r.fulfill({status:503,body:'unavailable'}));await pause.click();await page.getByText('Aggiornamento non verificabile:',{exact:false}).waitFor();assert.equal(await host.getAttribute('data-snapshot'),'a'.repeat(64));
 assert.equal(await search.inputValue(),'QUATTRO');
 const publish=async body=>{
   await page.route('**/analytics/dashboard/',r=>r.fulfill({status:200,contentType:'text/html',body}));
   await page.clock.fastForward(300001);
 };
 const summary=host.locator('#executive-targets summary');
 await summary.focus();
 await publish(version('b'));
 await page.waitForSelector('[data-snapshot="'+'b'.repeat(64)+'"]');
 assert(await summary.evaluate(el=>document.activeElement===el));
 assert.equal(await search.inputValue(),'QUATTRO');
 const notice=host.locator('.dsg-ex-refresh');
 for(const [selector,action] of [
   ['#executive-targets tbody td','missing-headers'],
   ['#executive-targets tbody td','wrong-row'],
   ['#executive-targets tbody td','wrong-col'],
   ['#executive-targets tbody th','missing-id'],
   ['#executive-targets thead th','duplicate-id'],
   ['#executive-targets tbody th','duplicate-id'],
   ['.dsg-ex-months meter','aria'],['.dsg-ex-months meter','value'],
   ['.dsg-ex-months meter','label'],['.dsg-ex-months meter','empty'],
   ['.dsg-ex-months meter','range'],['.dsg-ex-months meter','remove-value'],
   ['.dsg-ex-months meter','visible'],['.dsg-ex-months meter','duplicate'],
   ['[data-executive-duration]','remove'],['[data-executive-duration]','empty'],
   ['.dsg-kpi-card','remove'],['#executive-targets table','remove'],
   ['#executive-setups tbody td','remove'],['#executive-sessions tbody','empty'],
   ['[data-month-hours]','empty'],['[data-month-count]','remove'],
   ['.dsg-ex-months article','remove'],['#executive-months svg','remove'],['[data-executive-search]','remove'],
   ['.dsg-dashboard-footer','empty'],['[data-executive-dashboard]','duplicate'],
   ['[data-executive-dashboard]','bad-id']
 ]){
   const broken=await page.evaluate(([source,selector,action])=>{
     const doc=new DOMParser().parseFromString(source,'text/html');
     const node=doc.querySelector(selector);
     if(!node)throw Error('Missing fixture '+selector);
     if(action==='missing-headers')node.removeAttribute('headers');
     else if(action==='wrong-row')node.setAttribute('headers','dsg-target-col-0 dsg-target-row-1');
     else if(action==='wrong-col')node.setAttribute('headers','dsg-target-col-2 dsg-target-row-0');
     else if(action==='missing-id')node.removeAttribute('id');
     else if(action==='duplicate-id')doc.querySelector('.dsg-kpi-card').id=node.id;
     else if(action==='duplicate')node.after(node.cloneNode(true));
     else if(action==='aria')node.setAttribute('aria-valuetext','99,9%');
     else if(action==='value')node.setAttribute('value','99.9');
     else if(action==='label')node.setAttribute('aria-label','Efficienza mese errato');
     else if(action==='range')node.setAttribute('max','200');
     else if(action==='remove-value')node.removeAttribute('value');
     else if(action==='visible')node.previousElementSibling.textContent='99,9% efficienza';
     else if(action==='bad-id')node.dataset.snapshot='invalid';
     else if(action==='empty')node.replaceChildren();
     else node.remove();
     return doc.documentElement.outerHTML;
   },[html,selector,action]);
   await notice.evaluate(el=>el.textContent='Pending');
   await publish(broken);
   await page.waitForFunction(()=>document.querySelector('.dsg-ex-refresh').textContent!=='Pending',null,{timeout:5000});
   assert.equal(await host.getAttribute('data-snapshot'),'b'.repeat(64),selector+' '+action);
   assert.match(await notice.textContent(),/Aggiornamento non verificabile/,selector);
   assert.equal(await host.locator('#executive-sessions tbody tr:visible').count(),matches);
   assert(await summary.evaluate(el=>document.activeElement===el));
 }
 for(const pct of ['0','100','35,1']){
   const valid=await page.evaluate(([source,pct])=>{
     const doc=new DOMParser().parseFromString(source,'text/html');
     const node=doc.querySelector('.dsg-ex-months meter');
     node.setAttribute('value',pct==='35,1'?'35.055':pct);
     node.setAttribute('aria-valuetext',pct+'%');
     node.textContent=pct+'%';
     node.previousElementSibling.textContent=pct+'% efficienza';
     return doc.documentElement.outerHTML;
   },[version(pct==='0'?'d':pct==='100'?'e':'f'),pct]);
   await publish(valid);
   await page.waitForFunction(p=>document.querySelector('.dsg-ex-months meter').textContent===p+'%',pct,{timeout:5000});
 }
 const empty=await page.evaluate(source=>{
   const doc=new DOMParser().parseFromString(source,'text/html');
   doc.querySelector('#executive-targets tbody').innerHTML='<tr><td colspan="6" class="dsg-empty-cell">Nessun target disponibile.</td></tr>';
   doc.querySelector('#executive-months .dsg-ex-plot').outerHTML='<p>Nessun mese con dati disponibili.</p>';
   doc.querySelector('#executive-months .dsg-ex-months').remove();
   return doc.documentElement.outerHTML;
 },version('c'));
 await publish(empty);
 await host.locator('#executive-targets .dsg-empty-cell').waitFor();
 assert.equal(await host.getAttribute('data-snapshot'),'c'.repeat(64));
 await publish(html);
 await host.locator('#executive-targets tbody th').first().waitFor();

 await page.waitForFunction(()=>document.querySelector('.dsg-ex-refresh').textContent.startsWith('Snapshot della pipeline'),null,{timeout:5000});
 await verifyTables();
 await verifyMonths();
 await verifyContext();
 assert.deepEqual(errors,[]);console.log('PASS executive dashboard: preserved KPI/table counts, search, mobile/themes, new snapshot and failure notice');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
