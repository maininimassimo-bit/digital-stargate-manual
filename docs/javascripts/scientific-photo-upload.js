(() => {
  'use strict';
  const el=(tag,text,parent)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;parent?.append(node);return node;};
  const initialize=async()=>{
    const host=document.querySelector('[data-photo-upload]');
    if(!host || host.dataset.initialized)return;
    host.dataset.initialized='true';
    const api=window.DSGPhotoApi, q=name=>host.querySelector(`[data-photo-${name}]`);
    const status=q('status'), fields=q('fields'), form=q('form'), target=q('target'), sessionsBox=q('sessions');
    let alive=true, busy=false, signedIn=false, activationPending=false, archive=[], selectedUpload=null, review=null, imageUrl=null, catalogSha256, frozenRequest=null,historicalUploadEnabled=false;
    const sessionSource=new URL('data/scientific-session-catalog.json',api.base).href;
    const historical=()=>q('origin').value==='HISTORICAL';
    const selectedTarget=()=>historical()?q('historical-target').value.trim():target.value;
    const sourceLabel=context=>context.source==='HISTORICAL_OWNER_DECLARATION'?'Riprese storiche dichiarate dall’autore; sessioni non importate.':`Sessioni: ${context.sessions.map(s=>s.sessionId).join(', ')}`;
    const pendingKey='dsg-photo-upload-v1';
    const message=text=>{if(alive)status.textContent=text;};
    const fileRules={
      original:{label:'Originale',max:1073741824,limit:'1 GiB',extensions:['xisf','fits','fit']},
      preview:{label:'Anteprima',max:33554432,limit:'32 MiB',extensions:['jpg','jpeg','png']},
      workflow:{label:'Workflow',max:2097152,limit:'2 MiB',extensions:['js','txt']}
    };
    let fieldError=null;
    const clearFieldError=()=>{
      if(!fieldError)return;
      const {input,hint}=fieldError;
      if(status.textContent===hint.textContent)message('Dati modificati. Ripeti la verifica.');
      input.removeAttribute('aria-invalid');
      input.removeAttribute('aria-describedby');
      hint.remove();
      fieldError=null;
    };
    const invalid=(role,text)=>{
      const input=role==='sessions'?sessionsBox.querySelector('input') || target:q(role);
      const hint=el('p',text);
      hint.id='dsg-photo-error-'+role;
      if(role==='sessions')sessionsBox.before(hint);
      else input.closest('label').after(hint);
      input.setAttribute('aria-invalid','true');
      input.setAttribute('aria-describedby',hint.id);
      fieldError={input,hint,role};
      throw new Error(text);
    };
    const changed=event=>{
      if(!fieldError)return;
      if(event.target===fieldError.input ||
         (fieldError.role==='sessions' && (sessionsBox.contains(event.target) || event.target===target)) ||
         (event.target===q('origin') && ['sessions','historical-target','provenance','historical-attest'].includes(fieldError.role)))
        clearFieldError();
    };
    form.addEventListener('input',changed);
    form.addEventListener('change',changed);
    form.addEventListener('reset',clearFieldError);
    const validateSource=sessionIds=>{
      if(frozenRequest)return;
      if(!historical() && !sessionIds.length)
        invalid('sessions','Seleziona almeno una sessione di origine per l\'oggetto osservato.');
      if(historical()){
        const name=selectedTarget();
        if(!name || ['UNKNOWN','UNSPECIFIED','N/A'].includes(name.toUpperCase()) || /[\x00-\x1f]/.test(name))
          invalid('historical-target','Indica il nome dell\'oggetto delle riprese storiche, ad esempio M31. Non usare UNKNOWN, UNSPECIFIED o N/A.');
        const provenance=q('provenance').value.trim();
        if(!provenance || /[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(provenance))
          invalid('provenance','Descrivi la provenienza delle riprese storiche con testo leggibile.');
        if(!q('historical-attest').checked)
          invalid('historical-attest','Conferma la dichiarazione delle riprese storiche.');
      }
      const title=q('title').value;
      if(!title.trim() || /[\x00-\x1f]/.test(title))
        invalid('title','Inserisci un titolo leggibile per la foto, senza caratteri di controllo.');
    };
    const validateFiles=files=>{
      for(const [role,file] of Object.entries(files)){
        const rule=fileRules[role];
        let issue='';
        if(!file)issue='seleziona un file.';
        else if(!file.size)issue='il file \u00e8 vuoto. Seleziona un file con contenuto.';
        else if(file.size>rule.max)issue='seleziona un file di massimo '+rule.limit+'.';
        else if(!file.name.includes('.') || !rule.extensions.includes(file.name.split('.').pop().toLowerCase()))
          issue='formato non ammesso. Scegli un file con estensione '+rule.extensions.map(ext=>'.'+ext).join(', ')+'.';
        if(issue)invalid(role,rule.label+' \u2014 '+issue);
      }
    };
    const clearReview=()=>{
      review=null;
      q('review').hidden=true;
      q('rights').checked=false;
      for(const name of ['summary','steps','public-review'])q(name).replaceChildren();
      if(imageUrl)URL.revokeObjectURL(imageUrl);
      imageUrl=null;
      q('review-image').hidden=true;
      q('review-image').removeAttribute('src');
    };
    const lock=value=>{busy=value;fields.disabled=value || !signedIn || activationPending;q('save').disabled=value || activationPending;q('new').disabled=value || activationPending;q('recheck').disabled=value || activationPending;q('publish').disabled=value || activationPending || !review?.publicationEligible || !q('rights').checked;
      const readOnly=value || activationPending || !review || review.state==='PUBLISHED';
      q('rights').disabled=readOnly || !review?.publicationEligible;
      for(const step of q('steps').querySelectorAll('[data-step]')){
        step.disabled=readOnly;
        for(const param of step.closest('div').querySelectorAll('[data-param]'))
          param.disabled=readOnly || !step.checked;
      }
      for(const name of ['origin','historical-target','provenance','historical-attest','target','title','date','version','attest'])q(name).disabled=Boolean(frozenRequest);
      sessionsBox.querySelectorAll('input').forEach(input=>{input.disabled=Boolean(frozenRequest);});};
    const warning=el('p');
    warning.setAttribute('role','status');
    status.after(warning);
    let expiresAt=0, expiryTimer, expired=false;
    // The local deadline only limits the view. Authentication stays on the server.
    const deadline=credential=>{
      try{
        const part=credential.split('.')[1].replace(/-/g,'+').replace(/_/g,'/');
        const {exp}=JSON.parse(atob(part));
        if(Number.isSafeInteger(exp) && exp>0)return exp*1000;
      }catch{}
      return 0;
    };
    const clearSession=()=>{
      clearTimeout(expiryTimer);
      warning.textContent='';
      expiresAt=0;
      api.setCredential('');
      signedIn=false;
      archive=[];
      selectedUpload=null;
      frozenRequest=null;
      clearReview();
      clearFieldError();
      form.reset();
      for(const option of target.querySelectorAll('[data-restored]'))option.remove();
      if(q('origin').options[0].disabled)q('origin').value='HISTORICAL';
      renderOrigin();
      renderSessions();
      q('archive').textContent='Accedi per consultare il tuo archivio.';
      q('new').hidden=true;
      q('progress').hidden=true;
      q('progress').value=0;
    };
    const expiryMessage='Accesso scaduto. Accedi di nuovo e riseleziona i file locali. Verifica lo stato dei caricamenti in archivio.';
    const checkExpiry=()=>{
      if(!alive || !expiresAt)return;
      clearTimeout(expiryTimer);
      const remaining=expiresAt-Date.now();
      if(remaining>0){
        if(remaining<=120000 && !warning.textContent)
          warning.textContent="L'accesso scade entro due minuti. Accedi di nuovo per conservare i dati locali non inviati.";
        expiryTimer=setTimeout(checkExpiry,Math.min(remaining>120000?remaining-120000:remaining,2147483647));
        return;
      }
      expired=true;
      const hadFocus=host.contains(document.activeElement);
      clearSession();
      lock(busy);
      message(expiryMessage);
      if(hadFocus){status.tabIndex=-1;status.focus();}
    };
    const ensureCurrent=()=>{
      checkExpiry();
      if(!alive || expired)throw new Error(expiryMessage);
    };
    const privateRequest=async(...args)=>{
      ensureCurrent();
      const result=await api.request(...args);
      ensureCurrent();
      return result;
    };
    let pendingLogin=null;
    const run=async action=>{if(busy)return;lock(true);try{await action();}catch(error){
      if(!alive)return;
      if(expired){message(expiryMessage);return;}
      if(error.code==='ACCESS_DENIED'){
        clearSession();
        message(error.message);
        status.tabIndex=-1;
        status.focus();
      }else if(error.code==='REVIEW_CHANGED' || error.code==='PUBLICATION_NOT_ALLOWED'){
        clearReview();
        message(error.message+(error.code==='PUBLICATION_NOT_ALLOWED'?' Riapri il caricamento per verificare lo stato.':''));
        q('status').tabIndex=-1;
        q('status').focus();
      }else message(error.message);
    }finally{
      const resume=pendingLogin;
      pendingLogin=null;
      if(alive){
        lock(false);
        if(resume)await resume();
      }
    }};
    const selection=()=>review.steps.filter(s=>host.querySelector(`[data-step="${s.stepId}"]`).checked).map(s=>({stepId:s.stepId,processId:s.processId,
      parameters:s.parameters.filter((_,i)=>host.querySelector(`[data-param="${s.stepId}-${i}"]`).checked).map(p=>({name:p.name,valueSha256:p.valueSha256}))}));
    const publicReview=()=>{
      if(!review)return;
      const box=q('public-review');box.replaceChildren();el('h3',review.state==='PUBLISHED'?'Pubblicazione corrente':'Contenuto che sarà pubblico',box);
      el('p',`${review.title} · ${review.target} · elaborazione ${review.processingDate}`,box);
      el('p',sourceLabel(review.sessionContext),box);
      const steps=selection();el('p',`${steps.length} processi selezionati. Storia ${steps.length?'parziale':'non disponibile'}. Esecuzione non verificata.`,box);
      steps.forEach(s=>{el('p',s.processId,box);s.parameters.forEach(p=>{const source=review.steps.find(x=>x.stepId===s.stepId).parameters.find(x=>x.name===p.name);el('pre',`${p.name}: ${source.lexicalJson}`,box);});});
      lock(busy);
    };
    const updateSelection=()=>{
      if(q('rights').checked){
        q('rights').checked=false;
        message('Selezione modificata. Verifica i campi e conferma di nuovo i diritti prima di pubblicare.');
      }
      publicReview();
    };
    const loadArchive=async()=>{
      archive=(await privateRequest('/v1/archive')).items;
      const box=q('archive');box.replaceChildren();
      if(!archive.length)el('p','Nessun caricamento ancora archiviato.',box);
      const labels={UPLOADING:'Caricamento da completare',REVIEW:'Da verificare',SAVED_PRIVATE:'Privato',PUBLISHED:'Pubblicato',WITHDRAWN:'Ritirato'};
      for(const item of [...archive].reverse()){
        const card=el('article',undefined,box);el('strong',item.title,card);el('p',`${item.target} · ${labels[item.state] || item.state} · ${item.createdAt}`,card);
        if(item.state!=='WITHDRAWN'){
          const open=el('button',item.state==='UPLOADING'?'Riprendi caricamento':'Apri revisione',card);open.type='button';
          open.disabled=activationPending;
          open.addEventListener('click',()=>run(async()=>{
            selectedUpload=item.uploadId;
            if(item.state==='UPLOADING'){
              clearReview();q('new').hidden=false;
              await restoreUpload(selectedUpload);
              message('Riseleziona gli stessi tre file per riprendere. La ripresa conserva il catalogo e la selezione originali; per modificarli inizia un nuovo caricamento.');form.scrollIntoView();
            }else await showReview(item.uploadId);
          }));
        }
        if(item.state==='PUBLISHED'){
          const withdraw=el('button','Ritira pubblicazione',card);withdraw.type='button';
          withdraw.disabled=activationPending;
          withdraw.addEventListener('click',()=>run(async()=>{await privateRequest(`/v1/uploads/${item.uploadId}/withdraw`,{method:'POST',body:{}});if(selectedUpload===item.uploadId)clearReview();message('Pubblicazione ritirata. I file privati restano conservati.');await loadArchive();}));
        }
      }
      renderVersions();
      let pending;try{pending=JSON.parse(sessionStorage.getItem(pendingKey));}catch{}
      if(!review && !frozenRequest && archive.some(item=>item.uploadId===pending?.uploadId && item.state==='UPLOADING'))await restoreUpload(pending.uploadId);
    };
    const renderVersions=()=>{
      const select=q('version'), old=frozenRequest?.imageId || select.value;select.replaceChildren();const fresh=el('option','Nuova immagine',select);fresh.value='';
      const seen=new Set();for(const item of archive){if(item.target!==selectedTarget() || !['SAVED_PRIVATE','PUBLISHED','WITHDRAWN'].includes(item.state) || seen.has(item.imageId))continue;seen.add(item.imageId);const option=el('option',`Nuova versione di ${item.title}`,select);option.value=item.imageId;}
      select.value=seen.has(old)?old:'';
      if(frozenRequest?.imageId && !seen.has(old)){const option=el('option','Versione conservata',select);option.value=old;select.value=old;}
    };
    let sessions=[];
    const renderSessions=(selected=[])=>{
      sessionsBox.replaceChildren();for(const session of sessions.filter(s=>s.target===target.value)){
        const label=el('label',undefined,sessionsBox);label.className='dsg-photo-upload__check';const check=el('input',undefined,label);check.type='checkbox';check.value=session.sessionId;check.checked=selected.includes(session.sessionId);check.dataset.sessionChoice='';
        label.append(document.createTextNode(`${session.observationDate} · ${session.sessionId}`));
      }renderVersions();
    };
    const renderOrigin=()=>{
      const old=historical();q('imported-fields').hidden=old;q('historical-fields').hidden=!old;
      target.required=!old;
      for(const name of ['historical-target','provenance','historical-attest'])q(name).required=old;
      q('attest-label').textContent=old?'Confermo che l’anteprima deriva dall’originale caricato.':'Confermo che l’anteprima deriva dall’originale e che le sessioni selezionate sono quelle di origine.';
      renderVersions();
    };
    const freezeUpload=saved=>{
      frozenRequest=structuredClone(saved.request);selectedUpload=saved.id;
      const oldTarget=saved.target;
      q('origin').value=frozenRequest.historicalSource?'HISTORICAL':'IMPORTED';
      q('historical-target').value=frozenRequest.historicalSource?.target || '';
      q('provenance').value=frozenRequest.historicalSource?.provenance || '';
      q('historical-attest').checked=frozenRequest.historicalSource?.attested===true;renderOrigin();
      if(![...target.options].some(option=>option.value===oldTarget)){const option=el('option',`${oldTarget} · selezione conservata`,target);option.value=oldTarget;option.dataset.restored='';}
      target.value=oldTarget;q('title').value=frozenRequest.title;q('date').value=frozenRequest.processingDate;q('attest').checked=frozenRequest.previewAttested;
      sessionsBox.replaceChildren();for(const session of saved.frozenSessionContext){
        const label=el('label',undefined,sessionsBox);label.className='dsg-photo-upload__check';const check=el('input',undefined,label);check.type='checkbox';check.value=session.sessionId;check.checked=true;check.dataset.sessionChoice='';
        label.append(document.createTextNode(`${session.observationDate || 'Data non disponibile'} · ${session.sessionId} · selezione conservata`));
      }
      renderVersions();q('version').value=frozenRequest.imageId || '';q('new').hidden=false;
      sessionStorage.setItem(pendingKey,JSON.stringify({idempotencyKey:frozenRequest.idempotencyKey,uploadId:saved.id}));lock(busy);
    };
    const restoreUpload=async uploadId=>{
      freezeUpload(await privateRequest(`/v1/uploads/${uploadId}`));message('Caricamento conservato: riseleziona gli stessi tre file per riprendere. Per cambiare sessioni o metadati, inizia un nuovo caricamento.');
    };
    const showReview=async (uploadId,recheck=false)=>{
      clearReview();
      const next=await privateRequest(`/v1/uploads/${uploadId}/review`,{method:'POST',body:recheck?{recheck:true}:{}});
      if(!alive)return;
      const preview=next.sanitizedPreview?await privateRequest('/v1/uploads/'+uploadId+'/preview',{binary:true}):null;
      if(!alive)return;
      selectedUpload=uploadId;
      review=next;
      q('new').hidden=false;
      q('rights').closest('label').hidden=review.state==='PUBLISHED';
      q('recheck').hidden=review.state==='PUBLISHED';q('save').hidden=review.state==='PUBLISHED';q('publish').hidden=review.state==='PUBLISHED';
      el('p',`${review.title} · ${review.target} · ${review.imageVersionId}`,q('summary'));
      el('p',sourceLabel(review.sessionContext),q('summary'));
      if(review.sessionContext.historicalSource)el('p',`Provenienza privata: ${review.sessionContext.historicalSource.provenance}`,q('summary'));
      el('p',review.publicationEligible?'Controlli dei file superati. Anteprima pronta per la revisione.':'File conservati in quarantena. La pubblicazione è bloccata finché i controlli non sono superati.',q('summary'));
      if(preview){imageUrl=URL.createObjectURL(preview);q('review-image').src=imageUrl;q('review-image').hidden=false;}
      for(const step of review.steps){
        const group=el('div',undefined,q('steps')),label=el('label',undefined,group);
        label.className='dsg-photo-upload__check';
        const details=el('details',undefined,group);
        el('summary','Parametri del passaggio '+step.ordinal+' ('+step.parameters.length+')',details);
        const published=review.publishedFields?.steps.find(s=>s.sourceOrdinal===step.ordinal && s.processId===step.processId);
        const selected=el('input',undefined,label);selected.type='checkbox';selected.checked=review.state==='PUBLISHED'?Boolean(published):true;selected.disabled=review.state==='PUBLISHED';selected.dataset.step=step.stepId;label.append(document.createTextNode(` ${step.ordinal}. ${step.processId}`));selected.addEventListener('change',()=>{
          if(!selected.checked)for(const param of details.querySelectorAll('[data-param]'))param.checked=false;
          updateSelection();
        });
        for(const [i,param] of step.parameters.entries()){
          const label=el('label',undefined,details);label.className='dsg-photo-upload__check';const check=el('input',undefined,label);check.type='checkbox';check.checked=Boolean(published?.parameters.some(p=>p.name===param.name));check.disabled=review.state==='PUBLISHED';check.dataset.param=`${step.stepId}-${i}`;label.append(document.createTextNode(`Pubblica ${param.name}`));el('pre',param.lexicalJson,details);check.addEventListener('change',updateSelection);
        }
      }
      if(!review.steps.length)el('p','Passaggi non disponibili. La fonte originale del workflow è conservata privatamente.',q('steps'));
      if(review.unlistedParameterCount)el('p',`${review.unlistedParameterCount} parametri voluminosi non sono selezionabili qui; restano conservati nella fonte privata.`,q('steps'));
      publicReview();
      q('review').hidden=false;
      const heading=q('review').querySelector('h2');
      heading.tabIndex=-1;
      heading.focus({preventScroll:true});
      heading.scrollIntoView({block:'center'});
      message(review.state==='PUBLISHED'?'Pubblicazione corrente in sola lettura.':'Verifica il contenuto, poi scegli come salvarlo.');
    };
    target.addEventListener('change',()=>renderSessions());q('rights').addEventListener('change',publicReview);
    q('origin').addEventListener('change',renderOrigin);q('historical-target').addEventListener('input',renderVersions);
    q('new').addEventListener('click',()=>{if(busy)return;sessionStorage.removeItem(pendingKey);selectedUpload=null;clearReview();frozenRequest=null;q('new').hidden=true;form.reset();renderOrigin();renderSessions();lock(false);message('Nuovo caricamento.');});
    form.addEventListener('submit',event=>{event.preventDefault();if(activationPending)return;run(async()=>{
      clearFieldError();
      let pending;try{pending=JSON.parse(sessionStorage.getItem(pendingKey));}catch{}
      if(pending?.uploadId && !frozenRequest)await restoreUpload(pending.uploadId);
      if(!frozenRequest&&historical()&&!historicalUploadEnabled)throw new Error('Il caricamento da riprese storiche non è attivo. I caricamenti già conservati restano accessibili.');
      const sessionIds=frozenRequest?.sessionIds || (historical()?[]:[...sessionsBox.querySelectorAll('input:checked')].map(node=>node.value));
      validateSource(sessionIds);
      const files={original:q('original').files[0],preview:q('preview').files[0],workflow:q('workflow').files[0]};
      validateFiles(files);
      const extension=file=>file.name.split('.').pop().toLowerCase(), descriptors={};
      const types={xisf:'application/x-xisf',fits:'application/fits',fit:'application/fits',jpg:'image/jpeg',jpeg:'image/jpeg',png:'image/png',js:'text/plain',txt:'text/plain'};
      for(const [role,file] of Object.entries(files)){
        message(`Verifica di integrità: ${role==='original'?'originale':role==='preview'?'anteprima':'workflow'}…`);
        descriptors[role]={byteSize:file.size,mediaType:types[extension(file)],sha256:await window.DSGPhotoFileHash.hashFile(file)};
        ensureCurrent();
      }
      if(!pending){pending={idempotencyKey:crypto.randomUUID()};sessionStorage.setItem(pendingKey,JSON.stringify(pending));}
      q('new').hidden=false;
      if(frozenRequest)for(const role of Object.keys(files))for(const key of ['byteSize','mediaType','sha256'])if(descriptors[role][key]!==frozenRequest.files[role][key])throw new Error('Questa ripresa richiede gli stessi tre file. Per caricare file diversi, inizia un nuovo caricamento.');
      const request=frozenRequest || {idempotencyKey:pending.idempotencyKey,catalogSha256:historical()?null:catalogSha256,imageId:q('version').value||null,sessionIds,title:q('title').value,processingDate:q('date').value,files:descriptors,previewAttested:q('attest').checked,
        ...(historical()?{historicalSource:{target:selectedTarget(),provenance:q('provenance').value.trim(),attested:q('historical-attest').checked}}:{})};
      clearReview();
      const created=await privateRequest('/v1/uploads',{method:'POST',body:request});
      sessionStorage.setItem(pendingKey,JSON.stringify({idempotencyKey:pending.idempotencyKey,uploadId:created.uploadId}));
      selectedUpload=created.uploadId;const saved=await privateRequest(`/v1/uploads/${selectedUpload}`);
      if(saved.state==='UPLOADING')freezeUpload(saved);
      q('progress').hidden=false;
      if(saved.state==='UPLOADING'){
        const total=Object.values(files).reduce((sum,f)=>sum+f.size,0);let sent=0;
        for(const [role,file] of Object.entries(files))for(let offset=0,index=0;offset<file.size;offset+=4194304,index++){
          const piece=file.slice(offset,offset+4194304);
          if(!saved.received[role].includes(index))await privateRequest(`/v1/uploads/${selectedUpload}/${role}/${index}`,{method:'PUT',body:piece,binary:true});
          sent+=piece.size;q('progress').value=100*sent/total;message(`Caricamento ${Math.round(100*sent/total)}%. I file già ricevuti sono conservati.`);
        }
      }
      message('Lettura del workflow e controlli dei file…');await showReview(selectedUpload);await loadArchive();
    }).then(()=>{if(alive && !busy && fieldError)fieldError.input.focus();});});
    const commit=publish=>{
      if(activationPending || !review || q('review').hidden || review.state==='PUBLISHED')return;
      if(publish && (!review.publicationEligible || !q('rights').checked))return;
      return run(async()=>{
        const result=await privateRequest(`/v1/uploads/${selectedUpload}/commit`,{method:'POST',body:{reviewSha256:review.reviewSha256,publish,rightsConfirmed:q('rights').checked,steps:publish?selection():[]}});
        if(result.state==='PUBLISHED')clearReview();
        sessionStorage.removeItem(pendingKey);frozenRequest=null;message(result.state==='PUBLISHED'?'Immagine e workflow pubblicati.':'Immagine e workflow salvati privatamente.');await loadArchive();
      });
    };
    q('save').addEventListener('click',()=>commit(false));q('publish').addEventListener('click',()=>commit(true));
    q('recheck').addEventListener('click',()=>run(async()=>{await showReview(selectedUpload,true);await loadArchive();}));
    try{
      activationPending=(await api.config()).deploymentState==='OWNER_LOGIN_OAT_PENDING';
      if(!window.DSGScientificDataEngine){await new Promise((resolve,reject)=>{const script=el('script');script.src=new URL('javascripts/scientific-data-engine.js',api.base);script.onload=resolve;script.onerror=reject;document.head.append(script);});}
      try{const context=await window.DSGScientificDataEngine.getPhotoUploadContext(sessionSource);sessions=context.sessions;catalogSha256=context.catalogSha256;}
      catch{q('origin').options[0].disabled=true;q('origin').value='HISTORICAL';}
      const initial=sessions.find(s=>s.sessionId===new URLSearchParams(location.search).get('sessionId'));
      [...new Set(sessions.map(s=>s.target))].sort().forEach(name=>{const option=el('option',name,target);option.value=name;});if(initial)target.value=initial.target;
      renderSessions(initial?[initial.sessionId]:[]);renderOrigin();
      const health=await api.request('/health',{publicRead:true});
      historicalUploadEnabled=health.historicalUploadEnabled===true;q('origin').options[1].disabled=!historicalUploadEnabled;
      if(!/^[A-Za-z0-9.-]+\.apps\.googleusercontent\.com$/.test(health.googleClientId))throw new Error('Accesso Google non configurato.');
      if(!window.google?.accounts?.id)await new Promise((resolve,reject)=>{const script=el('script');script.src='https://accounts.google.com/gsi/client';script.onload=resolve;script.onerror=reject;document.head.append(script);});
      if(!alive)return;
      const signIn=(response,outcome)=>run(async()=>{
        clearTimeout(expiryTimer);
        warning.textContent='';
        expired=false;
        expiresAt=deadline(response.credential);
        api.setCredential(response.credential);
        await loadArchive();
        signedIn=true;
        if(outcome){message(outcome+' Accesso rinnovato.');return;}
        message(activationPending?'Accesso Owner verificato. Caricamento in attesa dell’ultima verifica.':frozenRequest?'Caricamento conservato: riseleziona gli stessi tre file per riprendere.':'Accesso eseguito. Seleziona le sessioni e i file.');
      });
      google.accounts.id.initialize({client_id:health.googleClientId,callback:response=>{
        if(!alive)return;
        if(!busy)return signIn(response);
        // Keep only the latest explicit login. Never replay a transfer or a commit.
        pendingLogin=()=>signIn(response,signedIn && !expired ? status.textContent : null);
        warning.textContent="Nuovo accesso in attesa della fine dell'operazione in corso.";
      }});
      google.accounts.id.renderButton(q('signin'),{theme:'outline',size:'large'});message(activationPending?'Verifica finale: accedi con il tuo account Google. I caricamenti saranno abilitati dopo questa prova.':'Accedi con il tuo account Google per caricare le immagini.');
    }catch(error){message(error.message);}
    window.addEventListener('pageshow',checkExpiry);
    document.addEventListener('visibilitychange',checkExpiry);
    const cleanup=()=>{if(!host.isConnected){
      alive=false;
      pendingLogin=null;
      clearTimeout(expiryTimer);
      window.removeEventListener('pageshow',checkExpiry);
      document.removeEventListener('visibilitychange',checkExpiry);
      if(imageUrl)URL.revokeObjectURL(imageUrl);subscription?.unsubscribe();}};
    const subscription=window.document$?.subscribe(cleanup);
  };
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',initialize);else initialize();
  window.document$?.subscribe(initialize);
})();
