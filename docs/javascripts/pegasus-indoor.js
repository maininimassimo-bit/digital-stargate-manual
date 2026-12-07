/* Public indoor environment only. No Pegasus commands or private service access. */
(() => {
  'use strict';
  const url = 'https://digitalstargate.freeddns.it:23232/allsky/dsg-live-data.json';
  let current, dispose = () => {};
  function initialize() {
    const panel = document.querySelector('[data-dsg-indoor]');
    if (panel === current) return;
    dispose(); current = panel;
    if (!panel) return;
    let timer, deadline, request, disposed = false, epoch = 0;
    const temperature = panel.querySelector('[data-dsg-indoor-temperature]');
    const humidity = panel.querySelector('[data-dsg-indoor-humidity]');
    const note = panel.querySelector('[data-dsg-indoor-note]');
    const unavailable = () => {
      clearTimeout(deadline);
      temperature.textContent = humidity.textContent = '—';
      note.textContent = 'Dati non disponibili o non aggiornati';
      panel.dataset.dsgIndoorState = 'unavailable';
    };
    const stop = () => { epoch++; clearTimeout(timer); request?.abort(); request = null; };
    async function refresh() {
      if (disposed || document.hidden || request) return;
      const ticket = epoch;
      const controller = new AbortController(); request = controller;
      const timeout = setTimeout(() => controller.abort(), 5000);
      let reader;
      try {
        const response = await fetch(url, {signal:controller.signal, cache:'no-store', credentials:'omit', redirect:'error'});
        if (!response.ok || response.url !== url || !response.body) throw Error('unavailable');
        reader = response.body.getReader();
        const decoder = new TextDecoder('utf-8', {fatal:true});
        let raw = '', size = 0;
        while (true) {
          const part = await reader.read();
          if (part.done) break;
          size += part.value.byteLength;
          if (size > 8192) throw Error('oversize');
          raw += decoder.decode(part.value, {stream:true});
        }
        raw += decoder.decode();
        const value = JSON.parse(raw)?.indoor;
        const measured = Date.parse(value?.measured_at), until = value?.fresh_until * 1000, now = Date.now();
        const number = v => typeof v === 'number' && Number.isFinite(v);
        if (value?.source !== 'Pegasus' || value.location !== 'Interno cupola' || value.state !== 'CURRENT'
            || !number(value.temperature_c) || !number(value.humidity_pct)
            || value.temperature_c < -80 || value.temperature_c > 100
            || value.humidity_pct < 0 || value.humidity_pct > 100
            || !number(measured) || !number(until) || measured > now + 5000
            || until <= now || Math.abs(until - measured - 180000) > 1) throw Error('invalid');
        if (ticket !== epoch || disposed) return;
        temperature.textContent = value.temperature_c.toLocaleString('it-IT', {maximumFractionDigits:1}) + ' °C';
        humidity.textContent = value.humidity_pct.toLocaleString('it-IT', {maximumFractionDigits:1}) + ' %';
        note.textContent = 'Misura: ' + new Date(measured).toLocaleString('it-IT', {timeZone:'Europe/Rome'}) + ' · ora italiana';
        panel.dataset.dsgIndoorState = 'current';
        clearTimeout(deadline); deadline = setTimeout(unavailable, until - now);
      } catch {
        if (ticket === epoch && !disposed) unavailable();
      } finally {
        clearTimeout(timeout);
        if (reader) { await reader.cancel().catch(() => {}); reader.releaseLock(); }
        if (ticket === epoch && !disposed) {
          request = null;
          if (!document.hidden) timer = setTimeout(refresh, 30000);
        }
      }
    }
    const visible = () => { stop(); if (!document.hidden) refresh(); };
    document.addEventListener('visibilitychange', visible);
    unavailable(); refresh();
    dispose = () => { disposed = true; stop(); clearTimeout(deadline); document.removeEventListener('visibilitychange', visible); };
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialize, {once:true}); else initialize();
  if (typeof document$ !== 'undefined') document$.subscribe(initialize);
  window.addEventListener('pagehide', event => { if (!event.persisted) dispose(); });
})();
