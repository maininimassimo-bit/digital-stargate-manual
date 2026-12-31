(() => {
  'use strict';

  const resolveSiteRoot = () => {
    const logo = document.querySelector('.md-header__button.md-logo');
    return logo ? new URL(logo.href, document.baseURI) : new URL('./', document.baseURI);
  };

  const ensureLatestObservationStyles = () => {
    if (document.querySelector('link[data-dsg-latest-observation-layout]')) return;
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = new URL('styles/latest-observation-home.css', resolveSiteRoot()).href;
    link.dataset.dsgLatestObservationLayout = 'true';
    document.head.appendChild(link);
  };

  const ensureLatestObservationShowcase = () => {
    const home = document.querySelector('.dsg-enterprise-home');
    if (!home || home.querySelector('.dsg-showcase__media')) return;
    ensureLatestObservationStyles();

    const domainSection = home.querySelector('.dsg-domain-section');
    const section = document.createElement('section');
    section.className = 'dsg-showcase dsg-program-section dsg-latest-observation';
    section.setAttribute('aria-label', 'Ultima osservazione astronomica');
    section.innerHTML = `
      <div class="dsg-latest-observation__header">
        <div>
          <span class="dsg-section-kicker">ULTIMA OSSERVAZIONE</span>
          <h2>Vista astronomica governata</h2>
          <p>La vista è centrata sulle coordinate pubblicate dalla projection governata <code>latest-observation.json</code>.</p>
        </div>
        <a class="md-button dsg-latest-observation__explorer" href="./scientific-session-catalog/">Apri Session Explorer →</a>
      </div>
      <p data-latest-sky-note role="status">Caricamento dell’ultima sessione importata.</p>
      <button type="button" class="md-button" data-latest-sky-refresh>Aggiorna vista astronomica</button>
      <button type="button" class="md-button" data-home-pause hidden>Sospendi aggiornamenti home</button>
      <p data-home-pause-note role="status"></p>
      <div class="dsg-showcase__layout">
        <div class="dsg-showcase__media" role="group" aria-label="Mappa dinamica dell'ultima osservazione astronomica"></div>
        <aside class="dsg-showcase__content" aria-label="Coordinate dell'ultima osservazione">
          <span class="dsg-section-kicker">SCIENTIFIC SNAPSHOT</span>
          <h2>Ultima osservazione</h2>
          <div class="dsg-showcase__sky-panel dsg-showcase__coordinate-panel">
            <div class="dsg-showcase__sky-meta">
              <span>Sessione</span><span data-sky-session>—</span>
              <span>Survey</span><span data-sky-survey>—</span>
              <span>FOV</span><span data-sky-fov>—</span>
              <span>RA (J2000)</span><span data-sky-ra>—</span>
              <span>DEC (J2000)</span><span data-sky-dec>—</span>
              <span>Coordinate source</span><span data-sky-source>—</span>
            </div>
          </div>
        </aside>
      </div>
      <div class="dsg-latest-observation__metrics-wrap">
        <span class="dsg-section-kicker">SCIENTIFIC SNAPSHOT</span>
        <div class="dsg-showcase__metrics">
          <div><span>Integrazione</span><strong>—</strong></div>
          <div><span>Light</span><strong>—</strong></div>
          <div><span>RMS</span><strong>—</strong></div>
        </div>
      </div>`;

    if (domainSection) home.insertBefore(section, domainSection);
    else home.appendChild(section);
  };

  const setText = (root, selector, value) => {
    const node = root.querySelector(selector);
    if (node) node.textContent = value;
  };

  const asNumber = (value) => {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : 0;
  };

  const hasNumber = value => Number.isFinite(value);
  const nonnegative = value => hasNumber(value) && value >= 0;
  const counter = value => Number.isSafeInteger(value) && value >= 0;

  const formatNumber = (value, digits = 0) => asNumber(value).toLocaleString('it-IT', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits
  });

  const formatDate = (value) => {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return '—';
    const parsed = new Date(value);
    return Number.isNaN(parsed.getTime()) || parsed.toISOString().slice(0,10) !== value ? '—' : parsed.toLocaleDateString('it-IT', {timeZone:'UTC'});
  };

  const formatRa = (degrees) => {
    if (!Number.isFinite(Number(degrees))) return '—';
    const totalSeconds = Math.round((((Number(degrees) % 360) + 360) % 360) / 15 * 3600);
    const hours = Math.floor(totalSeconds / 3600) % 24;
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    return `${String(hours).padStart(2, '0')}h ${String(minutes).padStart(2, '0')}m ${String(seconds).padStart(2, '0')}s`;
  };

  const formatDec = (degrees) => {
    if (!Number.isFinite(Number(degrees))) return '—';
    const value = Number(degrees);
    const totalSeconds = Math.round(Math.abs(value) * 3600);
    const units = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    return `${value >= 0 ? '+' : '−'}${String(units).padStart(2, '0')}° ${String(minutes).padStart(2, '0')}′ ${String(seconds).padStart(2, '0')}″`;
  };

  const fetchProjection = async (path, signal) => {
    const response = await fetch(new URL(path, resolveSiteRoot()), { cache: 'no-store', signal });
    if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
    return window.DSG.readProjectionJson(response);
  };

  const renderScience = (board, catalog, latest) => {
    if (!Array.isArray(catalog?.sessions)) {
      throw new Error('Contratto projection incompleto');
    }

    const sessions = catalog.sessions;
    if (latest?.schema_version !== '1.2' || typeof latest.session_id !== 'string') throw new Error('Contratto latest non valido');
    const latestId = latest.session_id;
    const ids = sessions.map(session => session.sessionId);
    if (new Set(ids).size !== ids.length || !ids.every(window.DSG.validSessionId) || !ids.includes(latestId)) throw new Error('Identità catalogo/latest non coerente');
    const latestCatalog = sessions.find((session) => session.sessionId === latestId);
    const target = latest?.target || {};
    const equipment = latest?.equipment || {};
    const metrics = latest?.metrics || {};
    const measurement = value => typeof value === 'string' && value.trim() ? Number(value) : value;
    const integration = measurement(metrics.integration_hours ?? latestCatalog.integrationHours);
    const frames = measurement(metrics.completed_frames ?? latestCatalog.lightCompleted);
    const rmsValue = measurement(metrics.rms_total_arcsec ?? latestCatalog.rmsTotalArcsec);
    const rms = nonnegative(rmsValue) ? `${formatNumber(rmsValue, 3)} arcsec` : '—';
    const severity = String(latestCatalog.severity || 'UNKNOWN').toUpperCase();
    const coordinates = hasNumber(target.ra_deg) && target.ra_deg >= 0 && target.ra_deg < 360
      && hasNumber(target.dec_deg) && target.dec_deg >= -90 && target.dec_deg <= 90 && target.epoch === 'J2000'
      ? `RA ${formatRa(target.ra_deg)} · Dec ${formatDec(target.dec_deg)} · ${target.epoch}`
      : 'Coordinate non disponibili';
    const equipmentLabel = [equipment.telescope, equipment.camera].filter(Boolean).join(' · ') || 'Configurazione non disponibile';

    setText(board, '[data-home-latest-session]', latestId || 'UNKNOWN');
    const integrationLabel = nonnegative(integration) ? `${formatNumber(integration, 2)} h` : 'integrazione —';
    const framesLabel = counter(frames) ? `${formatNumber(frames)} light` : 'light —';
    setText(board, '[data-home-latest-detail]', `${target.name || latestCatalog.target || 'Target non disponibile'} · ${coordinates} · ${equipmentLabel} · ${integrationLabel} · ${framesLabel} · ${severity} · RMS ${rms}`);

    const latestLink = board.querySelector('[data-home-latest-link]');
    if (latestLink) {latestLink.href = new URL(`scientific-session-detail/?sessionId=${encodeURIComponent(latestId)}`, resolveSiteRoot()).href;latestLink.textContent = 'Apri dettaglio sessione';}

    if (sessions.some(session => ['lightStarted','lightCompleted'].some(key => session[key] != null && !counter(session[key])) || (session.integrationHours != null && !nonnegative(session.integrationHours)))) throw new Error('Conteggi catalogo non validi');
    const acquisitions = sessions.filter(session => (counter(session.lightStarted) && session.lightStarted > 0) || (counter(session.lightCompleted) && session.lightCompleted > 0));
    const withoutLight = sessions.filter(session => session.lightStarted === 0 && session.lightCompleted === 0).length;
    const uncertain = sessions.length - acquisitions.length - withoutLight;
    const totalHours = sessions.reduce((sum, session) => sum + (nonnegative(session.integrationHours) ? session.integrationHours : 0), 0);
    const totalFrames = sessions.reduce((sum, session) => sum + (counter(session.lightCompleted) ? session.lightCompleted : 0), 0);
    const unknownTargets = new Set(['UNKNOWN','N/A','NA','NOT_AVAILABLE','TARGET NON DISPONIBILE','NON DISPONIBILE','SCONOSCIUTO','—','-']);
    const targets = new Set(sessions.map(session => String(session.target || '').trim().toUpperCase()).filter(value => value && !unknownTargets.has(value)));
    const partial = sessions.some(session => !nonnegative(session.integrationHours) || !counter(session.lightCompleted));
    setText(board, '[data-home-session-count]', acquisitions.length + withoutLight > 0 ? `${acquisitions.length} sessioni con LIGHT` : '—');
    setText(board, '[data-home-session-totals]', `${sessions.some(s => nonnegative(s.integrationHours)) && nonnegative(totalHours) ? formatNumber(totalHours, 2) : '—'} h · ${sessions.some(s => counter(s.lightCompleted)) && counter(totalFrames) ? formatNumber(totalFrames) : '—'} light · ${targets.size} target identificati${partial ? ' · totali parziali' : ''}`);
    setText(board, '[data-home-session-records]', `Catalogo: ${sessions.length} registrazioni · ${withoutLight} senza LIGHT${uncertain ? ` · ${uncertain} con acquisizione non determinabile` : ''}`);
    const night = `${latestId.slice(0,10).split('-').reverse().join('/')}–${latestId.slice(11).split('-').reverse().join('/')}`;
    const generated = typeof latest.generated_at === 'string' ? new Date(latest.generated_at) : new Date(NaN);
    const updated = Number.isFinite(generated.getTime()) ? generated.toLocaleString('it-IT',{dateStyle:'short',timeStyle:'short',timeZone:'Europe/Rome'}) : 'non disponibile';
    setText(board, '[data-home-latest-freshness]', `Acquisizione: ${night} · Aggiornamento dati: ${updated}`);
  };

  const hydrateHomeSnapshot = async (board, initial = false) => {
    if (!board?.isConnected || board.dataset.homeSnapshotLoading === 'true') return;
    board.dataset.homeSnapshotLoading = 'true';
    const button = board.querySelector('[data-home-refresh]');
    if (button) button.disabled = true;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);

    try {
      const requiresReload = ['readProjectionJson', 'validSessionId', 'currentRoadmapItem', 'readPackage']
        .some(name => typeof window.DSG?.[name] !== 'function');
      const read = () => fetchProjection('data/roadmap.json', controller.signal);
      const shared = initial && window.DSG?.initialRoadmap;
      // The science pair must agree. The roadmap has its own validation contract.
      const loadPlan = async () => {
        try {
          if (requiresReload) throw new Error('Modulo principale non disponibile');
          const roadmap = await (shared ? shared(new URL('data/roadmap.json', resolveSiteRoot()), 'page', read)
            : window.DSG.readPackage(document.querySelector('[data-dsg-current-package]'), read));
          if (!board.isConnected) return;
          const current = window.DSG.currentRoadmapItem(roadmap);
          setText(board, '[data-home-current-package]', roadmap.currentPackage || 'UNKNOWN');
          setText(board, '[data-home-current-detail]', `${current?.title || 'Package corrente'} · avanzamento programma ${asNumber(roadmap.summary.percentCompleted)}%`);
          setText(board, '[data-home-freshness]', `Roadmap aggiornata: ${formatDate(roadmap.updatedAt)}`);
        } catch (error) {
          if (!board.isConnected) return;
          setText(board, '[data-home-current-package]', 'UNKNOWN');
          setText(board, '[data-home-current-detail]', 'Roadmap non disponibile');
          setText(board, '[data-home-freshness]', 'Dati non disponibili');
          console.warn('Digital StarGate homepage roadmap:', error);
          return 'roadmap';
        }
      };
      const loadScience = async () => {
        try {
          if (requiresReload) throw new Error('Modulo principale non disponibile');
          const observations = await Promise.all([
            fetchProjection('data/home-session-summary.json', controller.signal),
            fetchProjection('data/realtime/latest-observation.json', controller.signal)
          ]);
          if (!board.isConnected) return;
          renderScience(board, ...observations);
        } catch (error) {
          if (!board.isConnected) return;
          setText(board, '[data-home-latest-session]', 'UNKNOWN');
          setText(board, '[data-home-latest-detail]', 'Dati scientifici non disponibili');
          setText(board, '[data-home-session-count]', '—');
          setText(board, '[data-home-session-totals]', 'Conteggi non disponibili');
          setText(board, '[data-home-latest-freshness]', 'Date non disponibili');
          setText(board, '[data-home-session-records]', 'Registrazioni non disponibili');
          const link = board.querySelector('[data-home-latest-link]');
          if (link) {link.href = new URL('scientific-session-catalog/',resolveSiteRoot()).href;link.textContent = 'Apri catalogo';}
          console.warn('Digital StarGate homepage science:', error);
          return 'dati scientifici';
        }
      };
      // Render independently, but end the refresh only after both sections settle.
      const failures = (await Promise.all([loadPlan(), loadScience()])).filter(Boolean);
      if (!board.isConnected) return;
      board.dataset.homeSnapshotState = failures.length ? 'unavailable' : 'ready';
      if (button) {
        button.textContent = requiresReload ? 'Ricarica pagina' : 'Aggiorna riepilogo';
        button.dataset.homeReload = String(requiresReload);
      }
      setText(board, '[data-home-refresh-status]', requiresReload
        ? 'Modulo del riepilogo non disponibile. Usa Ricarica pagina per riprovare.'
        : failures.length
        ? `Aggiornamento non riuscito per ${failures.join(' e ')}. Riprova con Aggiorna riepilogo.`
        : 'Riepilogo aggiornato.');
    } finally {
      clearTimeout(timeout);
      controller.abort();
      if (button) button.disabled = false;
      board.dataset.homeSnapshotLoading = 'false';
    }
  };

  const initializeHome = () => {
    ensureLatestObservationShowcase();
    const board = document.querySelector('[data-dsg-home-snapshot]');
    if (!board || board.dataset.homeSnapshotRefreshReady === 'true') return;
    board.dataset.homeSnapshotRefreshReady = 'true';
    const refresh = () => hydrateHomeSnapshot(board);
    const home = board.closest('.dsg-enterprise-home') || board;
    const controls = home.querySelectorAll('[data-home-pause]');
    const visible = () => {if (!document.hidden && home.dataset.homePaused !== 'true') refresh();};
    const setPaused = paused => {
      home.dataset.homePaused = String(paused);
      for (const control of controls) {
        control.hidden = false;
        control.textContent = paused ? 'Riprendi aggiornamenti home' : 'Sospendi aggiornamenti home';
      }
      for (const note of home.querySelectorAll('[data-home-pause-note]')) {
        note.textContent = paused
          ? 'Riepilogo e vista astronomica in pausa. Le richieste già avviate possono concludersi. I dati possono diventare obsoleti. Puoi aggiornare ogni sezione manualmente.'
          : 'Riepilogo e vista astronomica si aggiornano ogni minuto a pagina visibile e al ritorno sulla pagina.';
      }
    };
    setPaused(false);
    for (const control of controls) control.addEventListener('click', () => {
      const paused = home.dataset.homePaused !== 'true';
      setPaused(paused);
      if (!paused) {
        visible();
        home.dispatchEvent(new Event('dsg-home-resume'));
      }
    });
    board.querySelector('[data-home-refresh]')?.addEventListener('click', event => {
      if (event.currentTarget.dataset.homeReload === 'true') window.location.reload();
      else refresh();
    });
    document.addEventListener('visibilitychange',visible);
    const timer = setInterval(() => {
      if (!board.isConnected) {clearInterval(timer);document.removeEventListener('visibilitychange',visible);return;}
      visible();
    },60000);
    hydrateHomeSnapshot(board, true);
  };

  initializeHome();

  document.addEventListener('DOMContentLoaded', () => {
    initializeHome();
    const counters = document.querySelectorAll('.dsg-counter');
    if (!counters.length || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      counters.forEach((counter) => {
        const value = Number(counter.dataset.value || 0), decimals = Number(counter.dataset.decimals || 0), suffix = counter.dataset.suffix || '';
        counter.textContent = value.toLocaleString('it-IT', { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + suffix;
      });
      return;
    }
    const animate = (counter) => {
      const target = Number(counter.dataset.value || 0), decimals = Number(counter.dataset.decimals || 0), suffix = counter.dataset.suffix || '', duration = 900, start = performance.now();
      const frame = (now) => {
        const progress = Math.min((now - start) / duration, 1), current = target * (1 - Math.pow(1 - progress, 3));
        counter.textContent = current.toLocaleString('it-IT', { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + suffix;
        if (progress < 1) requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);
    };
    const observer = new IntersectionObserver((entries, obs) => entries.forEach((entry) => { if (entry.isIntersecting) { animate(entry.target); obs.unobserve(entry.target); } }), { threshold: 0.35 });
    counters.forEach((counter) => observer.observe(counter));
  });

  if (window.document$?.subscribe) window.document$.subscribe(initializeHome);
})();
