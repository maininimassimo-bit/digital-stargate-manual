(() => {
  'use strict';

  const labels = { completed: 'Completato', active: 'In corso', planned: 'Pianificato' };
  const escapeHtml = value => String(value ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));

  function itemMarkup(item) {
    return `<article class="dsg-roadmap-card is-${escapeHtml(item.status)}">
      <div class="dsg-roadmap-card__status">${labels[item.status] || escapeHtml(item.status)}</div>
      <div class="dsg-roadmap-card__body">
        <span class="dsg-roadmap-card__id">${escapeHtml(item.id)}</span>
        <h3>${escapeHtml(item.title)}</h3>
        ${item.note ? `<details><summary>Note del package</summary><p>${escapeHtml(item.note)}</p></details>` : ''}
        ${item.review ? `<span class="dsg-roadmap-card__review">Review ${escapeHtml(item.review)}</span>` : ''}
      </div>
    </article>`;
  }

  function renderOverview(overviewEl, { completed, active, planned, total, percent }) {
    const remaining = active + planned;
    // Fixed-size graphic: proportions follow the governed summary; no WebGL loop.
    const completedWidth = total ? completed / total * 100 : 0;
    const activeWidth = total ? active / total * 100 : 0;
    const plannedWidth = total ? planned / total * 100 : 0;
    overviewEl.innerHTML = `
      <div class="dsg-roadmap-meter" role="meter" aria-label="Avanzamento roadmap" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${percent}" aria-valuetext="${percent}% completato; ${completed} completati, ${active} in corso, ${planned} pianificati su ${total}">
        <div class="dsg-roadmap-meter__readout"><strong>${percent}<span>%</span></strong><div>COMPLETATO<small>${completed} / ${total} elementi</small></div></div>
        <div class="dsg-roadmap-meter__deck" aria-hidden="true"><div class="dsg-roadmap-meter__rail"><i class="is-completed" style="width:${completedWidth}%"></i><i class="is-active" style="width:${activeWidth}%"></i><i class="is-planned" style="width:${plannedWidth}%"></i></div><div class="dsg-roadmap-meter__scale"><span>0</span><span>25</span><span>50</span><span>75</span><span>100%</span></div></div>
      </div>
      <div class="dsg-roadmap-overview__stats">
        <article class="is-completed"><span>Completati</span><strong>${completed}</strong><small>Elementi roadmap conclusi</small></article>
        <article class="is-active"><span>In corso</span><strong>${active}</strong><small>Elementi attualmente attivi</small></article>
        <article class="is-planned"><span>Pianificati</span><strong>${planned}</strong><small>Elementi ancora da avviare</small></article>
        <article class="is-remaining"><span>Da completare</span><strong>${remaining}</strong><small>In corso più pianificati</small></article>
      </div>`;
  }

  function renderCurrent(currentEl, data, items) {
    if (!currentEl) return;
    const current = items.find(item => item.id === data.currentPackage) || items.find(item => item.status === 'active');
    if (!current) {
      currentEl.innerHTML = '<p>Nessun package corrente identificato nel registro.</p>';
      return;
    }
    currentEl.innerHTML = `
      <div><span>PACKAGE CORRENTE</span><strong>${escapeHtml(current.id)}</strong></div>
      <div><h2>${escapeHtml(current.title)}</h2><details><summary>Note e vincoli del package</summary><p>${escapeHtml(current.note || 'Stato derivato dal registro versionato.')}</p></details></div>
      <div class="dsg-roadmap-current__status is-${escapeHtml(current.status)}">${labels[current.status] || escapeHtml(current.status)}</div>`;
  }

  function renderNext(nextEl, data, items) {
    if (!nextEl) return;
    const candidates = items.filter(item => item.status !== 'completed').slice(0, 4);
    const cards = candidates.map(item => `
      <article class="is-${escapeHtml(item.status)}">
        <span>${escapeHtml(item.id)}</span>
        <strong>${escapeHtml(item.title)}</strong>
        <details><summary>Note e stato</summary><p>${escapeHtml(item.note || labels[item.status])}</p></details>
      </article>`).join('');
    nextEl.innerHTML = `${cards}
      <article class="is-governance">
        <span>PROSSIMA MILESTONE</span>
        <strong>${escapeHtml(data.nextMilestone)}</strong>
        <small>Fonte: ${escapeHtml(data.authority)}</small>
      </article>`;
  }

  const initialize = async ({ events } = {}) => {
    const root = document.querySelector('.dsg-roadmap-app');
    if (!root || root.dataset.dsgRoadmapReady === 'true') return;
    root.dataset.dsgRoadmapReady = 'true';

    const source = root.dataset.roadmapSource;
    const wavesEl = root.querySelector('[data-roadmap-waves]');
    const summaryEl = root.querySelector('[data-roadmap-summary]');
    const overviewEl = root.querySelector('[data-roadmap-overview]');
    const galleryEl = root.querySelector('[data-roadmap-gallery]');
    const currentEl = root.querySelector('[data-roadmap-current]');
    const nextEl = root.querySelector('[data-roadmap-next]');

    const render = data => {
      const items = data.waves.flatMap(wave => wave.items);
      const computedCompleted = items.filter(item => item.status === 'completed').length;
      const computedActive = items.filter(item => item.status === 'active').length;
      const computedPlanned = items.filter(item => item.status === 'planned').length;
      const computedTotal = items.length;
      const governedSummary = data.summary || {};
      const completed = Number.isFinite(governedSummary.completed) ? governedSummary.completed : computedCompleted;
      const active = Number.isFinite(governedSummary.active) ? governedSummary.active : computedActive;
      const planned = Number.isFinite(governedSummary.planned) ? governedSummary.planned : computedPlanned;
      const total = Number.isFinite(governedSummary.total) ? governedSummary.total : computedTotal;
      const percent = Number.isFinite(governedSummary.percentCompleted)
        ? governedSummary.percentCompleted
        : (total ? Math.round((completed / total) * 100) : 0);

      summaryEl.innerHTML = `
        <details class="dsg-roadmap-summary__long"><summary>Stato progetto · testo integrale</summary><p>${escapeHtml(data.projectStatus)}</p></details>
        <div><span>Package corrente</span><strong>${escapeHtml(data.currentPackage)}</strong></div>
        <div><span>Prossima milestone</span><strong>${escapeHtml(data.nextMilestone)}</strong></div>
        <details class="dsg-roadmap-summary__long"><summary>Target e vincoli · testo integrale</summary><p>${escapeHtml(data.target)}</p></details>`;

      renderCurrent(currentEl, data, items);
      renderOverview(overviewEl, { completed, active, planned, total, percent });
      renderNext(nextEl, data, items);

      wavesEl.innerHTML = data.waves.map(wave => `
        <section class="dsg-roadmap-wave is-${escapeHtml(wave.status)}">
          <header><span>${escapeHtml(wave.id.toUpperCase())}</span><h2>${escapeHtml(wave.title)}</h2></header>
          <div class="dsg-roadmap-grid">${wave.items.map(itemMarkup).join('')}</div>
        </section>`).join('');

      galleryEl.innerHTML = data.milestones.map(milestone => `
        <article class="dsg-roadmap-milestone is-${escapeHtml(milestone.status)}">
          ${milestone.image ? `<a href="${escapeHtml(milestone.image)}"><img src="${escapeHtml(milestone.image)}" alt="Roadmap della milestone ${escapeHtml(milestone.title)}" loading="lazy"></a>` : `<div class="dsg-roadmap-milestone__placeholder" aria-hidden="true">${escapeHtml(milestone.id)}</div>`}
          <div><span>${milestone.date ? escapeHtml(milestone.date) : labels[milestone.status]}</span><h3>${escapeHtml(milestone.title)}</h3><p>${escapeHtml(milestone.description)}</p></div>
        </article>`).join('');
    };

    try {
      const read = async () => {
        const response = await fetch(source, { cache: 'no-store' });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return window.DSG.readProjectionJson(response);
      };
      const roadmap = await (window.DSG?.initialRoadmap?.(source, 'page', read) ?? read());
      window.DSG.currentRoadmapItem(roadmap);
      render(roadmap);
      events?.emit('roadmap-ready', { source });
    } catch (error) {
      root.dataset.dsgRoadmapReady = 'error';
      summaryEl.textContent = 'Riepilogo roadmap non disponibile.';
      wavesEl.innerHTML = `<div class="admonition warning"><p class="admonition-title">Roadmap non disponibile</p><p>Impossibile caricare il registro dinamico: ${escapeHtml(error.message)}</p></div>`;
      if (overviewEl) overviewEl.innerHTML = '<p>Riepilogo grafico non disponibile.</p>';
      if (currentEl) currentEl.innerHTML = '<p>Package corrente non disponibile.</p>';
      if (nextEl) nextEl.innerHTML = '<p>Prossime attività non disponibili.</p>';
      events?.emit('roadmap-error', { source, error });
    }
  };

  if (window.DSG?.components) {
    window.DSG.components.register({
      name: 'roadmap-center',
      order: 70,
      initialize
    });
    return;
  }

  const fallback = () => initialize();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', fallback, { once: true });
  } else {
    fallback();
  }
  if (window.document$?.subscribe) window.document$.subscribe(fallback);
})();