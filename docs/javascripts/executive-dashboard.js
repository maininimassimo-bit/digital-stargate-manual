(()=>{
 const host=document.querySelector('[data-executive-dashboard]');
 if(!host)return;
 const search='[data-executive-search]';
 const bind=()=>{
   const input=host.querySelector(search);
   const filter=()=>{
     const term=input.value.toLocaleLowerCase();
     host.querySelectorAll('#executive-sessions tbody tr').forEach(row=>{
       row.hidden=!row.textContent.toLocaleLowerCase().includes(term);
     });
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
   next.querySelector('.dsg-ex-refresh').replaceWith(pause,status);
   host.replaceChildren(...next.childNodes);
   host.dataset.snapshot=next.dataset.snapshot;
   bind();
   if(focused){
     const control=target||pause;
     control.focus({preventScroll:true});
     window.scrollBy({top:control.getBoundingClientRect().top-top,behavior:'instant'});
   }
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
     const next=doc.querySelector('[data-executive-dashboard]');
     if(!next?.dataset.snapshot||!next.querySelector('.dsg-dashboard-footer')||
        !next.querySelector('.dsg-ex-refresh')||!next.querySelector(search)||
        !next.querySelector('#executive-sessions tbody'))throw Error('snapshot invalid');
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
