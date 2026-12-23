(() => {
  'use strict';

  const initialize = async ({ events } = {}) => {
    const root = document.querySelector('[data-session-catalog]');
    if (!root || root.dataset.dsgSessionExplorerReady === 'true') return;

    const engine = window.DSGScientificDataEngine;
    if (!engine) {
      console.error('Scientific Data Engine is not available.');
      events?.emit('scientific-session-explorer-error', { reason: 'engine-unavailable' });
      return;
    }

    root.dataset.dsgSessionExplorerReady = 'true';
    root.classList.add('is-loading');

    const source = root.dataset.sessionCatalog;
    const grid = root.querySelector('[data-session-grid]');
    const kpis = root.querySelector('[data-session-kpis]');
    const count = root.querySelector('[data-session-count]');
    const search = root.querySelector('[data-session-search]');
    const year = root.querySelector('[data-session-year]');
    const target = root.querySelector('[data-session-target]');
    const quality = root.querySelector('[data-session-quality]');
    const reset = root.querySelector('[data-session-reset]');
    const showTechnical = root.querySelector('[data-session-technical]');
    const hasAcquisition = session => session.lightStarted > 0 || session.lightCompleted > 0;

    const state = { sessions: [], filtered: [], transfers: new Map(), available:false };

    const esc = (value) => String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');

    const dec = (value, digits = 2) => typeof value==='number' && Number.isFinite(value) ? value.toFixed(digits).replace('.', ',') : 'Non disponibile';
    const unit=(value,suffix,digits=2)=>typeof value==='number'&&Number.isFinite(value)?`${dec(value,digits)}${suffix}`:'Non disponibile';
    const coordinate = (value) => {
      const number = Number(value);
      return Number.isFinite(number) ? `${number.toFixed(4).replace('.', ',')}°` : 'Non disponibile';
    };
    const formatDate = (value) => {
      const date = new Date(`${value}T00:00:00`);
      return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat('it-IT', { dateStyle: 'medium' }).format(date);
    };

    const statusLabel = (session) => {
      if(session.lightStarted===0 && session.lightCompleted===0)return 'Pacchetto senza LIGHT';
      if (session.qualityState === 'VALIDATED_ANALYTICS') return 'Validated analytics';
      if (session.qualityState === 'METADATA_INCOMPLETE') return 'Metadata incomplete';
      return 'Attention required';
    };

    const governedCoordinates = (session) => {
      const ra = session.raDeg ?? session.ra_deg;
      const decValue = session.decDeg ?? session.dec_deg;
      if (typeof ra!=='number'||typeof decValue!=='number'||!Number.isFinite(ra)||!Number.isFinite(decValue)||ra<0||ra>=360||decValue< -90||decValue>90) return null;
      return { ra, dec: decValue, source: session.coordinateSource || 'governed-registry' };
    };

    const renderKpis = () => {
      const sessions = state.sessions.filter(hasAcquisition);
      const targets = new Set(sessions.map(session => session.target).filter(value => value && !['UNKNOWN','N/A','NA','NOT_AVAILABLE'].includes(String(value).trim().toUpperCase())));
      const hours = sessions.reduce((sum, session) => sum + (session.integrationHours || 0), 0);
      const validated = sessions.filter(session => session.qualityState === 'VALIDATED_ANALYTICS').length;
      const display = [String(sessions.length),String(targets.size),`${dec(hours)} h`,`${validated}/${sessions.length}`];
      [...kpis.querySelectorAll('strong')].forEach((node, index) => { node.textContent = display[index]; });
      const label=root.querySelector('[data-session-acquisition-count]');
      if(label)label.textContent=`${state.sessions.length - sessions.length} pacchetti senza acquisizioni consultabili con il filtro`;
    };

    let previousOptions=null;
    const populateFilters = (years, targets) => {
      const signature=JSON.stringify([years,targets]);
      if(signature===previousOptions)return;
      const selectedYear=year.value, selectedTarget=target.value;
      year.innerHTML='<option value="">Tutti</option>';target.innerHTML='<option value="">Tutti</option>';
      years.forEach((value) => year.insertAdjacentHTML('beforeend', `<option value="${esc(value)}">${esc(value)}</option>`));
      targets.forEach((value) => target.insertAdjacentHTML('beforeend', `<option value="${esc(value)}">${esc(value)}</option>`));
      if(years.includes(selectedYear))year.value=selectedYear;
      if(targets.includes(selectedTarget))target.value=selectedTarget;
      previousOptions=signature;
    };

    const card = (session) => {
      const tone = session.qualityState === 'VALIDATED_ANALYTICS' ? 'is-green' : 'is-red';
      const detailUrl = `../scientific-session-detail/?sessionId=${encodeURIComponent(session.sessionId)}`;
      const coords = governedCoordinates(session);
      const sqmMedian = session.sqm?.medianMagArcsec2;
      const sqmMetric = typeof sqmMedian==='number'&&Number.isFinite(sqmMedian) ? `
            <div><span>SQM mediano</span><strong>${esc(dec(sqmMedian, 2))} mag/arcsec²</strong></div>` : '';
      const coordinateMetrics = coords ? `
            <div><span>RA (J2000)</span><strong>${esc(coordinate(coords.ra))}</strong></div>
            <div><span>DEC (J2000)</span><strong>${esc(coordinate(coords.dec))}</strong></div>` : '';
      const coordinateState = coords ? `<span>Coordinate: ${esc(coords.source)}</span>` : '';
      const analyticsState = session.severity ? `<span>Analytics: ${esc(session.severity)}</span>` : '';
      const sqmState = session.sqm?.state ? `<span>SQM: ${esc(session.sqm.state)}</span>` : '';
      const receipt=state.transfers.get(session.sessionId);
      const transfer=!receipt || receipt.state==='UNAVAILABLE' ? 'Non disponibile'
        : receipt.state==='INVALID' ? 'Manifest non valido'
        : `${receipt.state} · ${receipt.verifiedFileCount}/${receipt.fileCount} file`;
      return `
        <article class="dsg-session-card ${tone}">
          <div class="dsg-session-card__topline"><span>${esc(session.sessionId)}</span><span class="dsg-session-badge">${esc(statusLabel(session))}</span></div>
          <h2>${esc(session.target)}</h2>
          <p class="dsg-session-card__date">${esc(formatDate(session.observationDate))}</p>
          <div class="dsg-session-card__metrics">
            <div><span>Telescopio</span><strong>${esc(session.telescope)}</strong></div>
            <div><span>Camera</span><strong>${esc(session.camera)}</strong></div>
            <div><span>Filtro</span><strong>${esc(session.filter)}</strong></div>
            <div><span>Esposizione</span><strong>${session.exposureSeconds==null?'Non disponibile':`${esc(session.exposureSeconds)} s`}</strong></div>
            <div><span>Integrazione</span><strong>${unit(session.integrationHours,' h')}</strong></div>
            <div><span>Completamento</span><strong>${unit(session.completionPct,'%')}</strong></div>
            <div><span>RMS</span><strong>${unit(session.rmsTotalArcsec,'″',3)}</strong></div>
            <div><span>Light</span><strong>${esc(session.lightCompleted)} / ${esc(session.lightStarted)}</strong></div>${sqmMetric}${coordinateMetrics}
          </div>
          <div class="dsg-session-card__states">
            <span>Evidence: ${esc(session.evidenceState)}</span><span>Manifest: ${esc(session.manifestState)}</span><span>Transfer pacchetto: ${esc(transfer)}</span>${analyticsState}${sqmState}${coordinateState}
          </div>
          <a href="${detailUrl}">Apri sessione →</a>
        </article>`;
    };

    let previousCards=null;
    const updateGrid = markup => {
      if(markup===previousCards)return;
      const active=document.activeElement;
      const focused=grid.contains(active);
      const href=focused && active.getAttribute('href');
      const top=focused && active.getBoundingClientRect().top;
      grid.innerHTML=markup;
      previousCards=markup;
      if(!focused)return;
      const link=[...grid.querySelectorAll('a')].find(a=>a.getAttribute('href')===href);
      if(link){
        link.focus({preventScroll:true});
        window.scrollBy({top:link.getBoundingClientRect().top-top,behavior:'instant'});
      }else{
        count.tabIndex=-1;
        count.focus({preventScroll:true});
        count.scrollIntoView({block:'center',behavior:'instant'});
      }
    };

    const render = () => {
      if(!state.available)return;
      const sessions = showTechnical.checked ? state.sessions : state.sessions.filter(hasAcquisition);
      state.filtered = engine.filterSessions(sessions, {query: search.value,year: year.value,target: target.value,quality: quality.value});
      const label = showTechnical.checked ? `${state.filtered.length} registrazioni visualizzate su ${sessions.length} · inclusi i pacchetti tecnici` : `${state.filtered.length} sessioni scientifiche visualizzate su ${sessions.length}`;
      if(count.textContent!==label)count.textContent=label;
      updateGrid(state.filtered.length ? state.filtered.map(card).join('') : '<article class="dsg-session-empty">Nessuna sessione corrisponde ai filtri selezionati.</article>');
      events?.emit('scientific-session-explorer-filtered', {source,visible: state.filtered.length,total: state.sessions.length});
    };

    [search, year, target, quality, showTechnical].forEach((control) => control.addEventListener('input', render));
    reset.addEventListener('click', () => {search.value='';year.value='';target.value='';quality.value='';showTechnical.checked=false;render();});

    let loading=false, paused=false, resumePending=false;
    const pause=root.querySelector('[data-session-pause]');
    const freshness=root.querySelector('[data-session-freshness]');
    const automaticLabel=freshness?.textContent;
    const pausedLabel='Aggiornamenti sospesi. I dati possono diventare obsoleti. Puoi usare Aggiorna catalogo.';
    const refreshButton=root.querySelector('[data-session-refresh]');
    const refresh=async(manual=false)=>{
    if(loading||!root.isConnected)return;
    const canApply=()=>root.isConnected && (manual || (!paused && !resumePending));
    loading=true;
    // Keep a keyboard user's position while the loading guard rejects repeats.
    refreshButton?.setAttribute('aria-disabled','true');
    if(manual && freshness)freshness.textContent='Verifica del catalogo in corso…';
    const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),12000);
    try {
      const [sessions,collection] = await Promise.all([engine.getSessions(source,{force:true,signal:controller.signal}),engine.getSessionTransferCollection().catch(()=>null)]);
      const [years, targets] = await Promise.all([engine.getYears(source),engine.getTargets(source)]);
      if(!canApply())return;
      state.sessions = sessions;
      state.available=true;
      state.transfers=new Map((collection?.records||[]).map(receipt=>[receipt.sessionId,receipt]));
      renderKpis();
      populateFilters(years,targets);
      render();
      root.classList.remove('is-loading', 'is-error');
      root.classList.add('is-ready');
      events?.emit('scientific-session-explorer-ready', {source,sessions:sessions.length,metrics:engine.getMetrics?.() || null});
    } catch (error) {
      if(!canApply())return;
      state.available=false;state.sessions=[];state.transfers.clear();
      console.error(error);
      root.classList.remove('is-loading', 'is-ready');
      root.classList.add('is-error');
      count.textContent = 'Catalogo non disponibile';
      updateGrid('<article class="dsg-session-empty is-error">Impossibile caricare il catalogo delle sessioni. Verificare il dataset versionato.</article>');
      kpis.querySelectorAll('strong').forEach(node=>{node.textContent='—';});
      const label=root.querySelector('[data-session-acquisition-count]');if(label)label.textContent='Acquisizioni non disponibili';
      events?.emit('scientific-session-explorer-error', {source,message:error.message});
    } finally {
      clearTimeout(timeout);
      loading=false;
      refreshButton?.removeAttribute('aria-disabled');
      if(manual && freshness){
        const outcome=state.available?'Verifica completata. ':'Catalogo non disponibile. ';
        freshness.textContent=outcome+(paused?pausedLabel:automaticLabel);
      }
      if(pause)pause.hidden=false;
      if(resumePending){
        resumePending=false;
        if(!paused && !document.hidden)refresh();
      }
    }
    };
    refreshButton?.addEventListener('click',()=>refresh(true));
    pause?.addEventListener('click',()=>{
      paused=!paused;
      pause.textContent=paused?'Riprendi aggiornamenti':'Sospendi aggiornamenti';
      if(freshness)freshness.textContent=paused?pausedLabel:automaticLabel;
      if(!paused){
        if(loading)resumePending=true;
        else refresh();
      }
    });
    const visible=()=>{if(!paused && !document.hidden)refresh();};
    document.addEventListener('visibilitychange',visible);
    const timer=setInterval(()=>{if(!root.isConnected){clearInterval(timer);document.removeEventListener('visibilitychange',visible);return;}visible();},60000);
    await refresh();
  };

  if (window.DSG?.components) {window.DSG.components.register({name:'scientific-session-explorer',order:65,initialize});return;}
  const fallback = () => initialize();
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fallback, { once: true }); else fallback();
  if (window.document$?.subscribe) window.document$.subscribe(fallback);
})();
