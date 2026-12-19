/* Public image preview only: no credentials, commands or telemetry bindings. */
(() => {
  'use strict';
  const imageURL = 'https://digitalstargate.freeddns.it:23232/current/image.jpg';
  const key = 'dsg-immersive-essential';
  let currentStage, dispose = () => {};
  function initialize() {
    const stage = document.querySelector('[data-dsg-allsky-live]');
    if (stage === currentStage) return;
    dispose(); currentStage = stage;
    if (!stage) return;
    const controller = new AbortController(), { signal } = controller;
    let image = stage.querySelector('[data-dsg-allsky-image]');
    const liveDescription = image.alt;
    const mode = stage.querySelector('[data-dsg-scene-mode], [data-dsg-allsky-mode]');
    const status = stage.querySelector('.dsg-scene__status');
    let essential = false, timer, pending = null, lastReceived = '';
    try { essential = localStorage.getItem(key) === 'true'; } catch { /* Private mode. */ }
    const clear = () => {
      clearTimeout(timer);
      if (pending) {
        pending.onload = pending.onerror = null;
        pending.removeAttribute('src');
        pending = null;
      }
    };
    const schedule = () => { clearTimeout(timer); if (!essential && !document.hidden && !signal.aborted) timer = setTimeout(refresh, 30000); };
    function refresh() {
      if (essential || document.hidden || pending || signal.aborted) return;
      // Decode off-screen so an in-flight response cannot replace a paused frame.
      const candidate = new Image();
      for (const { name, value } of image.attributes) {
        if (name !== 'src') candidate.setAttribute(name, value);
      }
      pending = candidate;
      const active = () => pending === candidate && !essential && !signal.aborted && !document.hidden;
      const unavailable = message => {
        if (!active()) return;
        clear();
        stage.dataset.dsgSceneState = 'unavailable';
        image.hidden = true;
        stage.classList.remove('is-ready');
        status.textContent = message;
        schedule();
      };
      candidate.onload = () => {
        if (!active()) return;
        clearTimeout(timer);
        pending = null;
        candidate.onload = candidate.onerror = null;
        candidate.alt = liveDescription;
        candidate.hidden = false;
        image.replaceWith(candidate);
        image = candidate;
        stage.classList.add('is-ready');
        lastReceived = new Date().toLocaleTimeString('it-IT');
        stage.dataset.dsgSceneState = 'ready';
        status.textContent = `Ultima ricezione ${lastReceived} · aggiornamento ogni 30 s`;
        schedule();
      };
      candidate.onerror = () => unavailable('Ripresa non disponibile · apri Allsky o attendi il nuovo tentativo');
      timer = setTimeout(() => unavailable('Aggiornamento non disponibile · riprovo automaticamente'), 15000);
      candidate.src = `${imageURL}?preview=${Date.now()}`;
    }
    function updateMode() {
      clear(); mode.hidden = false;
      mode.textContent = essential ? 'Attiva il live' : 'Vista essenziale';
      mode.setAttribute('aria-pressed', String(essential));
      stage.querySelector('.dsg-scene__views').hidden = false;
      if (essential) {
        stage.dataset.dsgSceneState = 'essential';
        if (!image.hidden && lastReceived) {
          image.alt = `Fotogramma Allsky in pausa, ricevuto alle ${lastReceived}`;
        }
        status.textContent = 'Vista essenziale · aggiornamento sospeso';
      } else {
        stage.dataset.dsgSceneState = image.hidden ? 'pending' : 'ready';
        if (!image.hidden) image.alt = liveDescription;
        status.textContent = !image.hidden && lastReceived ? `Ultima ricezione ${lastReceived} · aggiornamento ogni 30 s` : 'Collegamento alla ripresa Allsky…';
        refresh();
      }
    }
    mode.addEventListener('click', () => {
      essential = !essential;
      try { localStorage.setItem(key, String(essential)); } catch { /* Private mode. */ }
      updateMode();
      window.dispatchEvent(new CustomEvent('dsg:visual-mode-change', { detail: { essential } }));
    }, { signal });
    window.addEventListener('dsg:visual-mode-change', event => {
      if (typeof event.detail?.essential === 'boolean' && event.detail.essential !== essential) {
        essential = event.detail.essential; updateMode();
      }
    }, { signal });
    document.addEventListener('visibilitychange', () => { clear(); if (!document.hidden) refresh(); }, { signal });
    updateMode();
    dispose = () => { clear(); controller.abort(); image.removeAttribute('src'); };
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialize, { once: true });
  else initialize();
  if (typeof document$ !== 'undefined') document$.subscribe(initialize);
  window.addEventListener('pagehide', event => { if (!event.persisted) dispose(); });
})();
