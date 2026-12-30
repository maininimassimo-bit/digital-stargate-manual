(() => {
  'use strict';

  const ALADIN_SRC = "https://aladin.cds.unistra.fr/AladinLite/api/v3/latest/aladin.js";
  const DATA_PATH = "data/realtime/latest-observation.json";

  const formatNumber = (value, decimals = 0) => {
    const number = typeof value === "number" ? value : NaN;
    if (!Number.isFinite(number)) return "—";
    return number.toLocaleString("it-IT", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  };

  const formatCoordinate = (value) => {
    const number = typeof value === "number" ? value : NaN;
    return Number.isFinite(number) ? `${formatNumber(number, 4)}°` : "Non disponibile";
  };

  const injectStyles = () => {
    if (document.getElementById("dsg-latest-observation-styles")) return;
    const style = document.createElement("style");
    style.id = "dsg-latest-observation-styles";
    style.textContent = `
      .dsg-showcase__media{position:relative;overflow:hidden;background:#07162d}
      .dsg-showcase__sky,.dsg-showcase__sky-canvas{position:absolute;inset:0;width:100%;height:100%;min-height:22rem}
      .dsg-showcase__sky-canvas{z-index:1}.dsg-showcase__sky-shade{position:absolute;inset:0;z-index:2;pointer-events:none;background:linear-gradient(90deg,rgba(5,18,42,.04),rgba(5,18,42,.25)),linear-gradient(180deg,rgba(5,18,42,.14),transparent 38%,rgba(5,18,42,.28))}
      .dsg-showcase__sky-status{position:absolute;z-index:4;top:1rem;left:1rem;display:inline-flex;align-items:center;gap:.45rem;padding:.48rem .7rem;border:1px solid rgba(125,190,255,.28);border-radius:999px;background:rgba(5,18,42,.78);color:#b9e8ff;font-size:.62rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;backdrop-filter:blur(8px)}
      .dsg-showcase__sky-status::before{content:"";width:.45rem;height:.45rem;border-radius:50%;background:#67d6ff;box-shadow:0 0 .75rem rgba(103,214,255,.85)}
      .dsg-showcase__sky.is-loading::before{content:"";position:absolute;z-index:3;top:50%;left:50%;width:2.4rem;height:2.4rem;margin:-1.2rem 0 0 -1.2rem;border:2px solid rgba(130,190,255,.22);border-top-color:#75d5ff;border-radius:50%;animation:dsg-sky-spin .9s linear infinite}
      .dsg-showcase__sky.is-fallback .dsg-showcase__sky-status::before{background:#ffbd59;box-shadow:0 0 .75rem rgba(255,189,89,.72)}
      .dsg-showcase__sky .aladin-location,.dsg-showcase__sky .aladin-fov,.dsg-showcase__sky .aladin-zoomControl,.dsg-showcase__sky .aladin-fullScreenControl,.dsg-showcase__sky .aladin-layersControl-container,.dsg-showcase__sky .aladin-gotoControl-container,.dsg-showcase__sky .aladin-shareControl-container{display:none!important}
      #dsg-latest-sky-canvas [role=menuitem]:focus-visible{outline:2px solid currentColor;outline-offset:-3px}
      @keyframes dsg-sky-spin{to{transform:rotate(360deg)}}
      @media(max-width:760px){.dsg-showcase__sky,.dsg-showcase__sky-canvas,.dsg-showcase__media{min-height:18rem}}
    `;
    document.head.appendChild(style);
  };

  const loadAladin = () => {
    if (window.A?.aladin && window.A?.init) return Promise.resolve();
    const existing = document.querySelector(`script[src="${ALADIN_SRC}"]`);
    if (existing) {
      if (existing.dataset.loaded === "true") return Promise.resolve();
      return new Promise((resolve, reject) => {
        existing.addEventListener("load", resolve, { once: true });
        existing.addEventListener("error", reject, { once: true });
      });
    }
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = ALADIN_SRC; script.charset = "utf-8"; script.async = true;
      script.addEventListener("load", () => { script.dataset.loaded = "true"; resolve(); }, { once: true });
      script.addEventListener("error", () => { script.remove(); reject(new Error("Aladin script unavailable")); }, { once: true });
      document.head.appendChild(script);
    });
  };

  const setText = (selector, value) => {
    const element = document.querySelector(selector);
    if (element && value !== undefined && value !== null) element.textContent = value;
  };

  const applyData = (data) => {
    const metrics = {...data.metrics};
    for (const key of ['integration_hours','completed_frames','rms_total_arcsec']) {
      const value=metrics[key];
      if(typeof value==='string' && value.trim())metrics[key]=Number(value);
    }
    setText(".dsg-showcase__content h2", data.target?.name || "Ultima osservazione");
    const metricValues = document.querySelectorAll(".dsg-showcase__metrics strong");
    const metric = (value,digits,unit) => Number.isFinite(value) && value>=0 ? formatNumber(value,digits)+unit : '—';
    if (metricValues[0]) metricValues[0].textContent = metric(metrics.integration_hours,2,' h');
    if (metricValues[1]) metricValues[1].textContent = Number.isSafeInteger(metrics.completed_frames) ? metric(metrics.completed_frames,0,'') : '—';
    if (metricValues[2]) metricValues[2].textContent = metric(metrics.rms_total_arcsec,3,'″');
  };

  const coordinates = data => {
    const ra = data.target?.ra_deg, dec = data.target?.dec_deg;
    return typeof ra === 'number' && Number.isFinite(ra) && ra >= 0 && ra < 360
      && typeof dec === 'number' && Number.isFinite(dec) && dec >= -90 && dec <= 90
      && data.target?.epoch === 'J2000' ? [ra, dec] : null;
  };

  const fieldOfView = data => {
    const value = data.sky_view?.field_of_view_deg;
    return Number.isFinite(value) && value > 0 && value <= 180 ? value : 1.5;
  };

  const updatePanel = (data) => {
    setText("[data-sky-survey]", data.session_id ? data.sky_view?.survey || "P/DSS2/color" : "Non disponibile");
    setText("[data-sky-fov]", data.session_id ? `${formatNumber(fieldOfView(data), 1)}°` : "Non disponibile");
    const pair = coordinates(data);
    setText("[data-sky-ra]", pair ? formatCoordinate(pair[0]) : "Non disponibile");
    setText("[data-sky-dec]", pair ? formatCoordinate(pair[1]) : "Non disponibile");
    setText("[data-sky-session]", data.session_id || "Non disponibile");
    setText("[data-sky-source]", data.target?.coordinate_source || data.coordinate_source || "unavailable");
  };

  const enableFallback = (sky, canvas, status, fallbackUrl) => {
    sky.classList.remove("is-loading"); sky.classList.add("is-fallback"); status.textContent = "Immagine di fallback"; canvas.style.display = "none";
    if (fallbackUrl) { sky.style.backgroundImage = `linear-gradient(90deg,rgba(5,18,42,.10),rgba(5,18,42,.42)),url("${fallbackUrl}")`; sky.style.backgroundSize = "cover"; sky.style.backgroundPosition = "center"; }
  };

  // Enhance only the projection menu opened by this viewer, never other context menus.
  const labelSkyControls = canvas => {
    const trigger = '.aladin-projection-control button';
    let menu = null;
    const sync = () => {
      const frame = canvas.querySelector('select[name="cooFrame"]');
      if (frame && !frame.matches('[aria-label],[aria-labelledby]')) {
        frame.setAttribute('aria-label', 'Sistema di coordinate');
      }
      const button = canvas.querySelector(trigger);
      if (!button) return;
      button.querySelectorAll('img:not([alt])').forEach(image => { image.alt = ''; });
      button.setAttribute('aria-label', 'Proiezione ' + button.textContent.trim());
      button.setAttribute('aria-haspopup', 'menu');
      if (menu && (!menu.isConnected || !button.classList.contains('toggled') || !menu.getClientRects().length)) {
        visibility.disconnect();
        menu = null;
      }
      button.setAttribute('aria-expanded', String(Boolean(menu)));
    };
    const visibility = new MutationObserver(sync);
    sync();
    const observer = new MutationObserver(sync);
    observer.observe(canvas, {childList:true, subtree:true, characterData:true});
    canvas.addEventListener('click', event => {
      const button = event.target.closest(trigger);
      if (button) {
        const keyboard = event.detail === 0;
        requestAnimationFrame(() => {
          if (!button.classList.contains('toggled')) return sync();
          const visible = [...canvas.querySelectorAll('ul.aladin-context-menu')].filter(el => el.getClientRects().length);
          if (visible.length !== 1) return;
          const items = visible[0].querySelectorAll(':scope > li.aladin-context-menu-item');
          if (!items.length) return;
          menu = visible[0];
          visibility.observe(menu, {attributes:true, attributeFilter:['style','class','hidden']});
          visibility.observe(button, {attributes:true, attributeFilter:['class']});
          menu.setAttribute('role', 'menu');
          menu.setAttribute('aria-label', 'Proiezione astronomica');
          items.forEach(item => {
            item.setAttribute('role', 'menuitem');
            item.tabIndex = -1;
          });
          sync();
          if (keyboard && menu) items[0].focus();
        });
      } else if (menu) requestAnimationFrame(sync);
    }, true);
    canvas.addEventListener('keydown', event => {
      const button = canvas.querySelector(trigger);
      if (!button || event.altKey || event.ctrlKey || event.metaKey) return;
      const key = event.key;
      if (event.target === button && key === 'ArrowDown' && !menu) {
        event.preventDefault();
        button.click();
        return;
      }
      if (!menu || !(event.target === button || menu.contains(event.target))) return;
      const items = [...menu.querySelectorAll(':scope > [role="menuitem"]')];
      const index = items.indexOf(event.target);
      if (key === 'Escape' || key === 'Tab') {
        if (key === 'Escape') event.preventDefault();
        button.focus();
        button.click();
      } else if (index >= 0 && (key === 'Enter' || key === ' ')) {
        event.preventDefault();
        items[index].click();
        button.focus();
      } else if (['ArrowDown','ArrowUp','Home','End'].includes(key) && items.length) {
        event.preventDefault();
        const next = key === 'Home' ? 0 : key === 'End' ? items.length - 1
          : ((index < 0 && key === 'ArrowUp' ? 0 : index) + (key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
        items[next].focus();
      } else return;
      event.stopPropagation();
    }, true);
    const dismiss = event => {
      if (!menu || menu.contains(event.target) || canvas.querySelector(trigger)?.contains(event.target)) return;
      sync();
      if (menu) canvas.querySelector(trigger)?.click();
    };
    document.addEventListener('pointerdown', dismiss, true);
    return () => {
      document.removeEventListener('pointerdown', dismiss, true);
      observer.disconnect();
      visibility.disconnect();
    };
  };
  const initialize = async ({ events } = {}) => {
    const media = document.querySelector(".dsg-showcase__media");
    if (!media || media.dataset.dynamicSkyReady === "true") return;
    media.dataset.dynamicSkyReady = "true"; injectStyles(); media.classList.add("is-loading");
    media.innerHTML = `<div id="dsg-latest-sky" class="dsg-showcase__sky is-loading"><div id="dsg-latest-sky-canvas" class="dsg-showcase__sky-canvas" role="group" aria-label="Vista astronomica interattiva"></div><div class="dsg-showcase__sky-shade" aria-hidden="true"></div><span class="dsg-showcase__sky-status">Caricamento survey</span></div>`;
    const sky = media.querySelector("#dsg-latest-sky"), canvas = media.querySelector("#dsg-latest-sky-canvas"), status = media.querySelector(".dsg-showcase__sky-status");
    const disposeControls = labelSkyControls(canvas);
    let imageKey = null, imageGeneration = 0;
    let viewer = null, renderedKey = null, loading = false, stopped = false;
    const section = media.closest('.dsg-latest-observation');
    const button = section?.querySelector('[data-latest-sky-refresh]');
    const note = section?.querySelector('[data-latest-sky-note]');
    const bounded = (promise, milliseconds) => {
      let timer;
      return Promise.race([promise, new Promise((_,reject) => {timer=setTimeout(()=>reject(new Error('Timeout')),milliseconds);})]).finally(()=>clearTimeout(timer));
    };
    const discardField = () => {
      const image=sky.querySelector('.dsg-sky-cutout');
      if (!image) return;
      // Detaching alone can leave a large archive transfer delaying window.load.
      image.onload=image.onerror=null;
      image.removeAttribute('src');
      image.remove();
    };
    const clearField = () => {
      imageGeneration++; imageKey=null; discardField();
      sky.style.backgroundImage='none';
    };
    const unavailable = (message, data = {}) => {
      renderedKey = null;
      clearField();
      enableFallback(sky, canvas, status, new URL('assets/images/osservatorio-hero.jpg',document.baseURI).href);
      status.textContent = message;
      if (note) note.textContent = data.session_id
        ? `Sessione ${data.session_id}: coordinate J2000 non disponibili nei dati importati. Nessun centro astronomico dedotto.`
        : 'Dati dell’ultima sessione non disponibili. Riprova con Aggiorna.';
      media.classList.remove('is-loading','is-ready'); media.classList.add('is-degraded');
    };
    // Static cutouts do not depend on Aladin JS, WebAssembly or WebGL.
    const staticField = (data, pair, fov) => {
      const key=JSON.stringify([data.session_id,...pair,fov]);
      if(imageKey===key && sky.querySelector('.dsg-sky-cutout')) return;
      imageKey=key; const generation=++imageGeneration;
      discardField();
      sky.style.backgroundImage='none';
      const image=new Image(); image.className='dsg-sky-cutout';
      image.alt=`Campo astronomico di ${data.target?.name || data.session_id} — DSS2, immagine di archivio`;
      image.style.cssText='position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:0;background:#07162d';
      image.referrerPolicy='no-referrer';
      const params=new URLSearchParams({hips:'CDS/P/DSS2/color',width:'800',height:'800',projection:'SIN',coordsys:'icrs',ra:String(pair[0]),dec:String(pair[1]),fov:String(fov),format:'jpg'});
      const sexagesimal=(value)=>{const hours=Math.floor(value),minutes=Math.floor((value-hours)*60);return `${hours} ${minutes} ${((value-hours-minutes/60)*3600).toFixed(7)}`;};
      const mastFov=Math.min(fov,1);
      const mastParams=new URLSearchParams({v:'poss2ukstu_red',r:sexagesimal(pair[0]/15),d:`${pair[1]<0?'-':'+'}${sexagesimal(Math.abs(pair[1]))}`,e:'J2000',h:String(mastFov*60),w:String(mastFov*60),f:'gif',c:'none'});
      const endpoints=[
        {url:`https://archive.stsci.edu/cgi-bin/dss_search?${mastParams}`,label:'DSS2 rosso · STScI',fov:mastFov},
        {url:`https://alasky.cds.unistra.fr/hips-image-services/hips2fits?${params}`,label:'DSS2 colore · CDS',fov},
        {url:`https://alaskybis.cds.unistra.fr/hips-image-services/hips2fits?${params}`,label:'DSS2 colore · CDS',fov}
      ];
      let attempt=0,timer,request=0;
      const current=()=>generation===imageGeneration && media.isConnected;
      const failed=()=>{
        clearTimeout(timer);
        if(!current())return;
        if(attempt<endpoints.length){start();return;}
        request++; discardField(); imageKey=null;
        if(!media.classList.contains('is-ready')){
          status.textContent='Campo astronomico non disponibile';
          if(note)note.textContent=`Sessione ${data.session_id}: coordinate disponibili; servizi astronomici non raggiungibili. Riprova con Aggiorna.`;
        }
      };
      const start=()=>{
        const active=++request,endpoint=endpoints[attempt++];
        image.alt=`Campo astronomico di ${data.target?.name || data.session_id} — ${endpoint.label}, archivio, FOV ${formatNumber(endpoint.fov,1)}°`;
        image.dataset.fieldLabel=endpoint.label;image.dataset.fieldFov=String(endpoint.fov);
        image.onload=()=>{
          if(active!==request)return;clearTimeout(timer);if(!current())return;
          if(!media.classList.contains('is-ready')){
            status.textContent=`Campo ${endpoint.label} · archivio`;
            if(note)note.textContent=`Sessione ${data.session_id}: campo ${endpoint.label} centrato sulle coordinate J2000 importate · FOV ripiego ${formatNumber(endpoint.fov,1)}°. Immagine di archivio, non ripresa della sessione.`;
          }
        };
        image.onerror=()=>{if(active===request)failed();};
        image.src=endpoint.url;
        timer=setTimeout(()=>{if(active===request)failed();},12000);
      };
      sky.prepend(image);start();
    };
    const refresh = async () => {
      if (loading || stopped || !media.isConnected) return;
      loading=true;
      if (button) button.disabled=true;
      const controller=new AbortController();
      const timeout=setTimeout(()=>controller.abort(),12000);
      let data, previewTimer, previewStarted=false;
      try {
        const response=await fetch(new URL(DATA_PATH,document.baseURI),{cache:'no-store',signal:controller.signal});
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const payload=await window.DSG.readScienceJson(response);
        if (payload?.schema_version !== '1.2' || typeof payload.session_id !== 'string' || !window.DSG.validSessionId(payload.session_id)) throw new Error('Invalid latest observation');
        data=payload;
        if (stopped || !media.isConnected) return;
        applyData(data); updatePanel(data);
        events?.emit('latest-observation-data-ready',{target:data.target?.name || null,source:DATA_PATH});
        const pair=coordinates(data);
        if (!pair) {unavailable('Coordinate non disponibili',data);return;}
        const fov=fieldOfView(data);
        const survey=data.sky_view?.survey || 'P/DSS2/color';
        const key=JSON.stringify([data.session_id,...pair,survey,fov]);
        if (key===renderedKey) return;
        // A failed layer change can leave the viewer hidden or partly moved.
        renderedKey=null;
        media.classList.remove('is-ready'); canvas.style.display='none';
        // Give the interactive viewer a head start before requesting a large archive image.
        if (imageKey!==JSON.stringify([data.session_id,...pair,fov])) clearField();
        previewTimer=setTimeout(()=>{
          if (stopped || !media.isConnected) return;
          previewStarted=true;
          staticField(data,pair,fov);
        },4000);
        await bounded(loadAladin().then(()=>window.A.init),15000);
        if (stopped || !media.isConnected) return;
        canvas.style.display='';
        if (!viewer) viewer=window.A.aladin('#dsg-latest-sky-canvas',{survey,target:`${pair[0]} ${pair[1]}`,fov,log:false,projection:'SIN',cooFrame:'equatorial',showReticle:true,showZoomControl:false,showFullscreenControl:false,showLayersControl:false,showGotoControl:false,showShareControl:false,showSimbadPointerControl:false});
        else {viewer.gotoRaDec(...pair);viewer.setFoV(fov);viewer.setBaseImageLayer(survey);}
        renderedKey=key;
        clearField();
        sky.classList.remove('is-loading','is-fallback'); media.classList.remove('is-loading','is-degraded');media.classList.add('is-ready');
        status.textContent=`Survey attiva · FOV ${formatNumber(fov,1)}°`;
        if (note) note.textContent=`Sessione ${data.session_id} · coordinate J2000 dai dati importati.`;
      } catch (error) {
        console.warn('Digital StarGate: latest observation unavailable',error);
        if (stopped || !media.isConnected) return;
        if (!data) {applyData({});updatePanel({});}
        if(data && coordinates(data)) {
          if (!previewStarted) staticField(data,coordinates(data),fieldOfView(data));
          canvas.style.display='none';sky.classList.remove('is-loading');sky.classList.add('is-fallback');
          media.classList.remove('is-loading','is-ready');media.classList.add('is-degraded');
          const image=sky.querySelector('.dsg-sky-cutout');
          status.textContent=image?.complete && image.naturalWidth>0 ? `Campo ${image.dataset.fieldLabel} · archivio` : image ? 'Caricamento campo astronomico' : 'Campo astronomico non disponibile';
          if(note)note.textContent=!image ? `Sessione ${data.session_id}: coordinate disponibili; servizi astronomici non raggiungibili. Riprova con Aggiorna.` : `Sessione ${data.session_id}: vista interattiva non disponibile; campo ${image?.dataset.fieldLabel || 'DSS2'} dalle coordinate J2000 importate · FOV ripiego ${formatNumber(Number(image?.dataset.fieldFov),1)}°. Immagine di archivio, non ripresa della sessione.`;
        } else unavailable('Dati non disponibili');
      } finally {clearTimeout(previewTimer);clearTimeout(timeout);loading=false;if(button)button.disabled=false;}
    };
    const home=media.closest('.dsg-enterprise-home');
    const onVisible=()=>{if (!document.hidden && home?.dataset.homePaused!=='true') refresh();};
    home?.addEventListener('dsg-home-resume',onVisible);
    button?.addEventListener('click',refresh);
    document.addEventListener('visibilitychange',onVisible);
    const timer=setInterval(()=>{
      if (!media.isConnected) {stopped=true;disposeControls();clearInterval(timer);document.removeEventListener('visibilitychange',onVisible);home?.removeEventListener('dsg-home-resume',onVisible);return;}
      onVisible();
    },60000);
    await refresh();
  };

  if (window.DSG?.components) { window.DSG.components.register({ name:"latest-observation", order:68, initialize }); return; }
  const fallback = () => initialize();
  if (window.document$?.subscribe) window.document$.subscribe(fallback); else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fallback, { once:true }); else fallback();
})();
