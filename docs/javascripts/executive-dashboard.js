(()=>{
 const host=document.querySelector('[data-executive-dashboard]');
 if(!host)return;
 const search='[data-executive-search]';
 const regions=[
   ['.dsg-ex-plot','Grafico delle ore mensili'],
   ['#executive-targets .dsg-table-wrap','Tabella dei target'],
   ['#executive-setups .dsg-table-wrap','Tabella delle configurazioni'],
   ['#executive-sessions .dsg-table-wrap','Tabella delle ultime sessioni']
 ];
 const bind=()=>{
   for(const [selector,label] of regions){
     const region=host.querySelector(selector);
     if(!region)continue;
     region.tabIndex=0;
     region.setAttribute('role','region');
     region.setAttribute('aria-label',label);
   }
   const input=host.querySelector(search);
   const result=document.createElement('p');
   result.setAttribute('role','status');
   result.setAttribute('aria-atomic','true');
   result.dataset.executiveResults='';
   (input.closest('label')||input).after(result);
   const filter=()=>{
     const term=input.value.trim().toLocaleLowerCase();
     let count=0;
     host.querySelectorAll('#executive-sessions tbody tr').forEach(row=>{
       row.hidden=![...row.cells].some(cell=>cell.textContent.toLocaleLowerCase().includes(term));
       if(!row.hidden&&!row.querySelector('.dsg-empty-cell'))count++;
     });
     const message=count?'Sessioni visualizzate: '+count:
       term?'Nessuna sessione trovata. Modifica o cancella la ricerca.':'Nessuna sessione disponibile.';
     if(result.textContent!==message)result.textContent=message;
   };
   input.addEventListener('input',filter);
   filter();
 };
 bind();
 const pause=document.createElement('button');
 pause.type='button';
 pause.className='md-button';
 pause.dataset.executivePause='';
 pause.textContent='Sospendi aggiornamenti';
 const status=host.querySelector('.dsg-ex-refresh');
 status.before(pause);
 const publish=next=>{
   const input=host.querySelector(search);
   const active=document.activeElement;
   const focused=host.contains(active);
   const top=focused && active.getBoundingClientRect().top;
   const replacement=next.querySelector(search);
   replacement.value=input.value;
   replacement.setSelectionRange(input.selectionStart,input.selectionEnd,input.selectionDirection);
   let target=active===input?replacement:null;
   for(const id of ['executive-targets','executive-setups']){
     const prior=host.querySelector('#'+id+' details');
     const detail=next.querySelector('#'+id+' details');
     if(prior && detail){
       detail.open=prior.open;
       if(prior.querySelector('summary')===active)target=detail.querySelector('summary');
     }
   }
   if(focused && active.matches('a[href]')){
     target=[...next.querySelectorAll('a[href]')].find(link=>link.getAttribute('href')===active.getAttribute('href'));
   }
   const offsets=[];
   for(const [selector] of regions){
     const prior=host.querySelector(selector);
     const region=next.querySelector(selector);
     if(!prior||!region)continue;
     if(active===prior)target=region;
     offsets.push([region,prior.scrollLeft,prior.scrollTop]);
   }
   next.querySelector('.dsg-ex-refresh').replaceWith(pause,status);
   host.replaceChildren(...next.childNodes);
   host.dataset.snapshot=next.dataset.snapshot;
   bind();
   for(const [region,x,y] of offsets)region.scrollTo(x,y);
   if(focused){
     const control=target||pause;
     control.focus({preventScroll:true});
     window.scrollBy({top:control.getBoundingClientRect().top-top,behavior:'instant'});
   }
 };
 const one=(root,selector)=>{
   const nodes=root?.querySelectorAll(selector);
   return nodes?.length===1?nodes[0]:null;
 };
 const text=node=>node?.textContent.trim();
 // A rank precedes its row header. Preserve both explicit associations on refresh.
 const validTargetHeaders=(next,cols,rows)=>{
   const ids=new Map();
   for(const node of next.querySelectorAll('[id]'))ids.set(node.id,(ids.get(node.id)||0)+1);
   const unique=node=>node.id&&!/\s/.test(node.id)&&ids.get(node.id)===1;
   if(!Array.from(cols).every(unique))return false;
   return Array.from(rows).every(row=>{
     const label=row.cells[1];
     if(!label||!unique(label))return false;
     return Array.from(row.cells).every((cell,i)=>{
       if(i===1)return true;
       const refs=cell.headers.trim().split(/\s+/);
       return refs.length===2&&refs.includes(cols[i].id)&&refs.includes(label.id);
     });
   });
 };
 const validTable=(next,id,width,key)=>{
   const section=one(next,id);
   const table=one(section,'.dsg-table-wrap table[data-executive-records]');
   if(!table||!table.getAttribute('aria-label')?.trim()||table.tBodies.length!==1)return false;
   if(id!=='#executive-sessions'&&!one(section,'details summary'))return false;
   const cols=one(table,'thead tr')?.cells;
   const expected=host.querySelector(id+' thead tr')?.cells;
   if(cols?.length!==width||expected?.length!==width||
      !Array.from(cols).every((cell,i)=>cell.matches('th[scope="col"]')&&text(cell)===text(expected[i])))return false;
   const rows=table.tBodies[0].rows;
   if(!rows.length)return false;
   const first=rows[0].cells[0];
   if(rows.length===1&&rows[0].cells.length===1)
     return first.matches('td.dsg-empty-cell')&&first.colSpan===width&&!!text(first);
   return Array.from(rows).every(row=>row.cells.length===width&&text(row.cells[key])&&
     Array.from(row.cells).every((cell,i)=>cell.colSpan===1&&cell.rowSpan===1&&
       cell.matches(i===key?'th[scope="row"]':'td')))&&
     (id!=='#executive-targets'||validTargetHeaders(next,cols,rows));
 };
 const validEfficiency=(card,label)=>{
   const meter=one(card,'meter');
   const pct=meter?.getAttribute('aria-valuetext');
   const value=meter?.getAttribute('value');
   if(!meter||meter.getAttribute('min')!=='0'||meter.getAttribute('max')!=='100'||
      meter.getAttribute('aria-label')!=='Efficienza '+label||
      !/^\d{1,3}(?:,\d)?%$/.test(pct)||!value?.trim()||
      !Number.isFinite(Number(value))||Number(value)!==meter.value)return false;
   // The renderer rounds to a tenth and omits decimals close to whole numbers.
   const shown=Number(pct.slice(0,-1).replace(',','.'));
   return shown<=100&&Math.abs(shown-meter.value)<=0.050000000001&&
     text(meter)===pct&&meter.previousElementSibling?.matches('span')&&
     text(meter.previousElementSibling)===pct+' efficienza';
 };
 const validSnapshot=next=>{
   // The identifier is a version marker. Its source inputs are not part of this HTML.
   if(!/^[a-f0-9]{64}$/.test(next?.dataset.snapshot)||!text(one(next,'.dsg-dashboard-footer'))||
      !one(next,'.dsg-ex-refresh[role="status"]')||!one(next,search)?.matches('input[type="search"]'))return false;
   const cards=next.querySelectorAll('.dsg-kpi-card');
   const prior=host.querySelectorAll('.dsg-kpi-card');
   if(!cards.length||cards.length!==prior.length||!Array.from(cards).every((card,i)=>
     text(one(card,'.dsg-kpi-value'))&&text(one(card,'.dsg-kpi-label'))===text(one(prior[i],'.dsg-kpi-label'))))return false;
   const months=one(next,'#executive-months');
   if(!text(one(months,'[data-executive-duration]')))return false;
   const plot=one(months,'.dsg-ex-plot svg[role="img"]');
   const cardsByMonth=months?.querySelectorAll('.dsg-ex-months article');
   if(plot){
     const bars=plot.querySelectorAll('rect title');
     if(!bars.length||bars.length!==cardsByMonth.length)return false;
     for(const [i,card] of cardsByMonth.entries()){
       const name=one(card,'strong');
       const hours=text(one(card,'[data-month-hours]'));
       if(!name?.id||card.getAttribute('aria-labelledby')!==name.id||
          !hours||text(bars[i])+' di integrazione'!==text(name)+': '+hours||
          !text(one(card,'[data-month-count]'))||!validEfficiency(card,text(name)))return false;
     }
   }else if(cardsByMonth?.length||text(one(months,':scope > p:not(.dsg-section-intro)'))!=='Nessun mese con dati disponibili.')return false;
   return validTable(next,'#executive-targets',6,1)&&validTable(next,'#executive-setups',8,0)&&
     validTable(next,'#executive-sessions',10,0);
 };
 let paused=false,request=null;
 const refresh=async()=>{
   if(!host.isConnected){clearInterval(timer);return;}
   if(document.hidden||paused||request)return;
   const controller=new AbortController();
   request=controller;
   try{
     const response=await fetch(location.pathname,{cache:'no-store',signal:controller.signal});
     if(!response.ok)throw Error('snapshot unavailable');
     const doc=new DOMParser().parseFromString(await response.text(),'text/html');
     if(controller.signal.aborted||!host.isConnected)return;
     const next=one(doc,'[data-executive-dashboard]');
     if(!validSnapshot(next))throw Error('snapshot invalid');
     if(next.dataset.snapshot!==host.dataset.snapshot)publish(next);
     status.textContent='Snapshot della pipeline verificato. Ricontrollo automatico ogni 5 minuti.';
   }catch{
     if(!controller.signal.aborted)status.textContent='Aggiornamento non verificabile: restano visibili i dati dello snapshot datato a fondo pagina.';
   }finally{
     if(request===controller)request=null;
   }
 };
 const timer=setInterval(refresh,300000);
 pause.addEventListener('click',()=>{
   paused=!paused;
   pause.textContent=paused?'Riprendi aggiornamenti':'Sospendi aggiornamenti';
   if(paused){
     request?.abort();
     request=null;
     status.textContent='Aggiornamenti sospesi. I dati dello snapshot potrebbero essere superati.';
   }else{
     status.textContent='Verifica dello snapshot in corso…';
     refresh();
   }
 });
})();
