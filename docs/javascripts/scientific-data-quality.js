import { evidenceCoverageView, validateProjectionFreshness, validateRealEvidenceFreshness } from './scientific-data-quality-core.mjs';
import { renderQualityTrend } from './scientific-quality-trend.mjs';

const host = document.querySelector('[data-scientific-data-quality]');

if (host) {
  let renderedKey = null;
  const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
  const pct = value => Number.isFinite(value) ? `${Number(value).toLocaleString('it-IT', { maximumFractionDigits: 2 })}%` : '—';
  const number = value => Number.isFinite(value) ? Number(value).toLocaleString('it-IT', { maximumFractionDigits: 4 }) : '—';
  const date = value => {
    const parsed = new Date(value);
    return Number.isFinite(parsed.getTime()) ? parsed.toLocaleString('it-IT', { dateStyle: 'medium', timeStyle: 'short' }) : 'non disponibile';
  };
  const labels = { AVAILABLE: 'Disponibile', UNAVAILABLE: 'Non disponibile', INVALID: 'Fuori profilo' };
  const fail = message => {
    renderedKey = null;
    const trend = document.querySelector('[data-quality-trend]');
    if (trend) trend.innerHTML = `<h2>Score nel tempo</h2><p role="alert">Grafico non disponibile: ${esc(message)}</p>`;
    host.innerHTML = `<section class="dsg-dq-panel dsg-dq-fail" role="alert"><span>FAIL-CLOSED</span><h2>Quality projection non disponibile</h2><p>${esc(message || 'La verifica di freshness non è stata completata.')}</p><p>Nessuno score viene inferito o recuperato da dati precedenti.</p></section>`;
  };

  const bar = (label, value, suffix = '/ 100') => `<div class="dsg-dq-meter"><div><span>${esc(label)}</span><strong>${number(value)} ${esc(suffix)}</strong></div><div class="dsg-dq-meter__track"><i style="width:${Math.max(0, Math.min(100, Number(value) || 0))}%"></i></div></div>`;
  const dimension = item => `<tr><th scope="row">${esc(item.dimension)}</th><td>${esc(item.state)}</td><td>${number(item.rawValue)} ${esc(item.unit)}</td><td>${number(item.normalizedValue)}</td><td>${number(item.weight)}</td><td>${number(item.contribution)}</td><td>${esc(item.exclusionReason || '—')}</td></tr>`;
  const evidence = (item, limitations) => {
    const coverage = evidenceCoverageView(item, limitations);
    const label = coverage.state === 'AVAILABLE' ? `${item.dimension === 'GUIDING_STABILITY' ? 'copertura temporale' : 'coverage'} ${pct(coverage.value * 100)}`
      : coverage.reason === 'GUIDING_TEMPORAL_DENOMINATOR_MISSING' ? 'copertura temporale non disponibile' : 'copertura non disponibile';
    return `<li><strong>${esc(item.dimension)}</strong><span>${number(item.value)} ${esc(item.unit)} · ${esc(label)}</span></li>`;
  };

  const record = (item, limitations, temporal) => {
    const available = item.projectionRecordState === 'AVAILABLE';
    const assessment = item.assessment;
    const reasons = assessment?.decomposition?.filter(entry => entry.state !== 'AVAILABLE').map(entry => `${entry.dimension}: ${entry.exclusionReason}`) || [];
    if (item.generationError) reasons.push(`${item.generationError.code}: ${item.generationError.message}`);
    return `<article class="dsg-dq-record" data-session="${esc(item.sessionId)}" data-state="${esc(item.projectionRecordState)}" data-search="${esc(`${item.sessionId} ${item.target}`.toLowerCase())}">
      <header><div><span>${esc(item.sessionId)}</span><h3>${esc(item.target)}</h3></div><span class="dsg-dq-state is-${esc(item.projectionRecordState.toLowerCase())}">${esc(labels[item.projectionRecordState] || item.projectionRecordState)}</span></header>
      ${available ? `<div class="dsg-dq-score-grid">${bar('Score sperimentale', assessment.score.value)}${bar('Confidence evidence', assessment.confidence.value)}${bar('Evidence coverage', assessment.evidenceCoverage * 100, '%')}</div>` : `<div class="dsg-dq-unavailable"><strong>Nessun valore aggregato pubblicabile</strong><p>${esc(reasons.join(' · ') || 'Evidence required non disponibile.')}</p></div>`}
      <div class="dsg-dq-meta"><span>Aggiornata: ${esc(date(item.observedAt))}</span><a href="../scientific-session-detail/?sessionId=${encodeURIComponent(item.sessionId)}">Apri sessione →</a></div>
      <details><summary>Evidence e spiegazione</summary>
        <ul class="dsg-dq-evidence">${item.inputEvidence.map(entry => evidence(entry, limitations)).join('') || '<li>Nessuna evidence eleggibile.</li>'}</ul>
        ${item.inputEvidence.some(entry => evidenceCoverageView(entry, limitations).reason === 'GUIDING_TEMPORAL_DENOMINATOR_MISSING') ? '<p class="dsg-dq-coverage-note">RMS di guida disponibile; copertura temporale non determinabile dal catalogo. Il numero di campioni validi non indica la frazione della notte coperta. Questa lacuna resta considerata nella confidence e nella copertura complessiva del modello sperimentale.</p>' : ''}
        ${temporal ? `<p class="dsg-dq-method-note">${temporal.state === 'AVAILABLE' ? `Copertura temporale: ${number(temporal.coveredSeconds)} s coperti su ${number(temporal.lightSeconds)} s di esposizioni LIGHT. Continuità ricostruita tra campioni validi distanti al massimo tre esposizioni di guida; assestamenti e vuoti lunghi esclusi.` : `Copertura non calcolabile con i log disponibili: ${esc(temporal.reason)}.`} Metodo <code>${esc(temporal.methodVersion)}</code> · orologio locale condiviso richiesto.</p>` : ''}
        ${assessment ? `<div class="dsg-dq-table-wrap"><table><thead><tr><th>Dimensione</th><th>Stato</th><th>Raw</th><th>Normalizzato</th><th>Peso</th><th>Contributo</th><th>Esclusione</th></tr></thead><tbody>${assessment.decomposition.map(dimension).join('')}</tbody></table></div>` : ''}
        <p class="dsg-dq-source">Source: <code>${esc(item.sourceMetricsPath || 'UNAVAILABLE')}</code></p>
      </details>
    </article>`;
  };

  const render = (projection, validation, catalog, view) => {
    const items = [...projection.assessments].reverse();
    host.innerHTML = `<section class="dsg-dq-kpis" aria-label="Riepilogo quality projection">
      <article><span>SESSIONI</span><strong>${projection.summary.totalSessions}</strong></article>
      <article><span>SCORE DISPONIBILI</span><strong>${projection.summary.availableAssessments}</strong></article>
      <article><span>UNAVAILABLE</span><strong>${projection.summary.unavailableAssessments}</strong></article>
      <article><span>FUORI PROFILO</span><strong>${projection.summary.invalidAssessments}</strong></article>
    </section>
    <section class="dsg-dq-panel dsg-dq-validation"><div><span>F5 · REAL-EVIDENCE VALIDATION</span><h2>Capability sperimentale accettata · uso produttivo non pronto</h2><p>La cohort include tutte le ${validation.cohort.sessionCount} sessioni canoniche senza outcome filtering. ${validation.summary.failedCriteria}/${validation.summary.totalCriteria} gate di readiness produttiva non sono soddisfatti: nessun profilo produttivo è autorizzato.</p></div><span class="dsg-dq-state is-unavailable">${esc(validation.decision.productionReadiness)}</span></section>
    <section class="dsg-dq-panel dsg-dq-fresh"><div><span>FRESHNESS VERIFIED</span><h2>Projection allineata al catalogo</h2><p>Generata ${esc(date(projection.generatedAt))} · profilo <code>${esc(projection.profile.profileVersion)}</code> · digest <code>${esc(projection.projectionDigest.slice(0, 12))}…</code></p></div><span class="dsg-dq-fresh__badge">SHA-256 ✓</span></section>
    <section class="dsg-dq-panel"><div class="dsg-dq-toolbar"><div><label for="dq-search">Cerca sessione o target</label><input id="dq-search" type="search" placeholder="es. M 27 o 2026-09"></div><div><label for="dq-filter">Stato</label><select id="dq-filter"><option value="ALL">Tutti</option><option value="AVAILABLE">Disponibile</option><option value="UNAVAILABLE">Non disponibile</option><option value="INVALID">Fuori profilo</option></select></div></div><p class="dsg-dq-result" role="status" data-dq-result></p><div class="dsg-dq-records">${items.map(item => record(item, projection.limitations, catalog.sessions.find(session => session.sessionId === item.sessionId)?.guiding?.temporalCoverage)).join('')}</div></section>`;

    const search = host.querySelector('#dq-search');
    const filter = host.querySelector('#dq-filter');
    const result = host.querySelector('[data-dq-result]');
    search.value=view.query;
    filter.value=view.filter;
    const apply = () => {
      const query = search.value.trim().toLowerCase();
      let visible = 0;
      host.querySelectorAll('.dsg-dq-record').forEach(card => {
        const show = (!query || card.dataset.search.includes(query)) && (filter.value === 'ALL' || card.dataset.state === filter.value);
        card.hidden = !show;
        if (show) visible += 1;
      });
      result.textContent = `${visible} sessioni visualizzate`;
    };
    search.addEventListener('input', apply);
    filter.addEventListener('change', apply);
    apply();
  };

  const trend = document.querySelector('[data-quality-trend]') || document.createDocumentFragment();
  const pause = document.querySelector('[data-quality-pause]');
  const status = document.querySelector('[data-quality-status]');
  let loading=false, paused=false, pending=false;
  const announce = text => {
    if(status) status.textContent=paused
      ? 'Aggiornamenti sospesi. I dati visualizzati possono diventare obsoleti.'
      : text+' Verifica ogni 5 minuti a pagina visibile.';
  };

  function focusKey(el) {
    if (!el || !(host.contains(el) || trend?.contains(el))) return null;
    if (el.matches('.dsg-dq-fail h2')) return 'field:dq-search';
    if (el.id) return 'field:'+el.id;
    if (el.hasAttribute('data-toggle')) return 'setup:'+el.dataset.setup;
    const record=el.closest('[data-session]');
    if (record) return el.localName+':'+record.dataset.session;
    if (el.matches('summary')) return 'table';
    if (el.matches('a')) return (el.closest('svg')?'point:':'link:')+el.getAttribute('href');
    return null;
  }

  function capture() {
    const input=host.querySelector('#dq-search');
    return {
      query:input?.value || '', filter:host.querySelector('#dq-filter')?.value || 'ALL',
      selection:input && [input.selectionStart,input.selectionEnd,input.selectionDirection],
      open:new Set([...host.querySelectorAll('details[open]')].map(d=>d.closest('[data-session]').dataset.session)),
      hidden:new Set([...trend.querySelectorAll('[data-toggle][aria-pressed=false]')].map(b=>b.dataset.setup)),
      table:trend.querySelector('details')?.open,
      scrollTop:trend.querySelector('.dsg-trend-table')?.scrollTop,
      scrollLeft:trend.querySelector('.dsg-trend-table')?.scrollLeft,
      key:focusKey(document.activeElement), top:document.activeElement?.getBoundingClientRect().top
    };
  }

  function restore(view) {
    for(const card of host.querySelectorAll('[data-session]')){
      if(view.open.has(card.dataset.session))card.querySelector('details').open=true;
    }
    if(view.table && trend.querySelector('details')){
      trend.querySelector('details').open=true;
      const table=trend.querySelector('.dsg-trend-table');
      table.scrollTop=view.scrollTop;
      table.scrollLeft=view.scrollLeft;
    }
    if(!view.key)return;
    const controls=[...host.querySelectorAll('input,select,summary,a'),...trend.querySelectorAll('button,summary,a')];
    const next=controls.find(el=>focusKey(el)===view.key && el.getClientRects().length);
    if(!next){
      const fallback=host.querySelector('#dq-search');
      fallback.focus({preventScroll:true});
      fallback.scrollIntoView({block:'center',behavior:'instant'});
      return;
    }
    next.focus({preventScroll:true});
    if(next.id==='dq-search' && view.selection)next.setSelectionRange(...view.selection);
    const table=next.closest('.dsg-trend-table')?.getBoundingClientRect();
    const rect=next.getBoundingClientRect();
    if(table && (rect.top<table.top || rect.bottom>table.bottom || rect.left<table.left || rect.right>table.right)){
      next.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
    }else{
      window.scrollBy({top:rect.top-view.top,behavior:'instant'});
    }
  }
  const refresh = () => {
  if (loading || paused || !host.isConnected) return;
  loading = true;
  return Promise.all([
    fetch('../data/scientific-data-quality-projection.json', { cache: 'no-store' }),
    fetch('../data/scientific-session-catalog.json', { cache: 'no-store' }),
    fetch('../data/scientific-data-quality-f5-validation.json', { cache: 'no-store' })
  ]).then(async ([projectionResponse, catalogResponse, validationResponse]) => {
    if (!projectionResponse.ok || !catalogResponse.ok || !validationResponse.ok) throw new Error('Projection, catalogo o validation report repository assente.');
    const [projection, catalog, validation] = await Promise.all(
      [projectionResponse, catalogResponse, validationResponse].map(window.DSG.readProjectionJson)
    ).catch(() => { throw new Error('Dati JSON o codifica UTF-8 non validi.'); });
    await validateProjectionFreshness(projection, catalog);
    await validateRealEvidenceFreshness(validation, projection, catalog);
    if(paused || pending || !host.isConnected)return;
    const key = projection.projectionDigest + validation.validationDigest;
    if (key === renderedKey) {announce('Dati invariati.');return;}
    const view=capture();
    render(projection, validation, catalog, view);
    if (trend.isConnected) renderQualityTrend(trend, projection, catalog, view.hidden);
    restore(view);
    renderedKey = key;
    announce('Dati verificati.');
  }).catch(error => {
    const focused=host.contains(document.activeElement) || trend?.contains(document.activeElement);
    fail(error.message);
    announce('Dati non disponibili.');
    if(focused){
      const heading=host.querySelector('.dsg-dq-fail h2');
      heading.tabIndex=-1;
      heading.focus({preventScroll:true});
      heading.scrollIntoView({block:'center',behavior:'instant'});
    }
  }).finally(() => {
    loading=false;
    if(pause)pause.hidden=false;
    if(pending){pending=false;refresh();}
  });
  };
  pause?.addEventListener('click',()=>{
    paused=!paused;
    pause.textContent=paused?'Riprendi aggiornamenti':'Sospendi aggiornamenti';
    announce('Verifica in corso…');
    if(!paused){
      if(loading)pending=true;
      else refresh();
    }
  });
  refresh();
  const timer = setInterval(() => {
    if (!host.isConnected) { clearInterval(timer); return; }
    if (!document.hidden) refresh();
  }, 300000);
}
