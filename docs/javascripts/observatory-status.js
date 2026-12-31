(() => {
  'use strict';

  const RELAY_BASE = 'https://dsg-observatory-status-relay-cfjug35c6q-ew.a.run.app';
  const RUNTIME_ENDPOINT = `${RELAY_BASE}/v1/observatory-status`;
  const EAGLE_HEALTH_ENDPOINT = `${RELAY_BASE}/v1/eagle-health`;
  const FALLBACK_DATA_PATH = '../data/realtime/observatory-status.json';
  const EAGLE_HEALTH_PATH = '../data/realtime/eagle-health.json';
  const LATEST_SCIENTIFIC_PATH = '../data/realtime/latest-observation.json';
  const REFRESH_MS = 15000;

  const parseTime = value => { const date = value ? new Date(value) : null; return date && !Number.isNaN(date.getTime()) ? date : null; };
  // Date alone accepts local times, numbers and normalized calendar overflows.
  const parseDeadline = value => {
    if (typeof value !== 'string') return null;
    const parts = /^(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$/i.exec(value);
    if (!parts) return null;
    const last = new Date(0);
    last.setUTCFullYear(Number(parts[1]), Number(parts[2]), 0);
    return Number(parts[3]) <= last.getUTCDate() ? parseTime(value) : null;
  };
  const effectiveQuality = signal => {
    const quality = signal?.quality;
    if (quality === 'STALE') return 'STALE';
    if (quality !== 'CURRENT' && quality !== 'DEGRADED') return 'UNKNOWN';
    const until = parseDeadline(signal.fresh_until_utc);
    return until && until.getTime() >= Date.now() ? quality : 'STALE';
  };
  const isFresh = signal => ['CURRENT', 'DEGRADED'].includes(effectiveQuality(signal));
  const describeReading = (channel, transport, payload) => {
    const source = transport === 'FALLBACK' ? 'Copia di riserva' : 'Servizio remoto';
    const quality = effectiveQuality(payload);
    const label = {CURRENT:'rilevazione corrente', DEGRADED:'qualità ridotta',
      STALE:'rilevazione scaduta', UNKNOWN:'validità non confermata'};
    const message = transport === 'UNAVAILABLE' ? 'Nessuna fonte disponibile.' : `${source}, ${label[quality]}.`;
    // Avoid announcing the same state on every poll.
    document.querySelectorAll(`[data-${channel}="reading"]`).forEach(node => {
      if (node.textContent !== message) node.textContent = message;
    });
  };
  const normalize = signal => !signal || !isFresh(signal)
    ? {state:'UNKNOWN',quality:signal?'STALE':'UNKNOWN'}
    : signal.quality==='CURRENT' ? signal : {state:'UNKNOWN',quality:signal.quality||'UNKNOWN',reason:signal.reason};
  // Recheck the parent and its signals locally, even when polling is paused or stalled.
  const deadlines = new Map();
  const armExpiry = (channel,payload,children,repaint) => {
    const prior=deadlines.get(channel);
    if(prior)window.clearTimeout(prior.timer);
    deadlines.delete(channel);
    const now=Date.now();
    const end=parseDeadline(payload?.fresh_until_utc)?.getTime();
    if(!(end>=now))return;
    let due=end;
    for(const child of Object.values(children||{})){
      const until=parseDeadline(child?.fresh_until_utc)?.getTime();
      if(until>=now && until<due)due=until;
    }
    const timer=window.setTimeout(()=>repaint(),Math.min(2147483647,due-now+1));
    deadlines.set(channel,{timer,due,repaint});
  };
  document.addEventListener('visibilitychange',()=>{
    if(!document.hidden)for(const entry of [...deadlines.values()]){
      if(Date.now()>entry.due)entry.repaint();
    }
  });
  const text = value => value === undefined || value === null || value === '' ? '—' : String(value);
  const bool = value => value === true ? 'Sì' : value === false ? 'No' : '—';
  // Guard values before arithmetic: Number(null), Number(false) and Number('') are zero.
  const finiteValue = value => (typeof value === 'number' || typeof value === 'string' && value.trim() !== '') && Number.isFinite(Number(value));
  const number = (value, digits, suffix) => finiteValue(value) ? `${Number(value).toLocaleString('it-IT', { minimumFractionDigits: digits, maximumFractionDigits: digits })}${suffix}` : '—';
  const bytes = value => { if(!finiteValue(value)) return '—'; const n=Number(value); if(n>=1024**3)return `${(n/(1024**3)).toLocaleString('it-IT',{maximumFractionDigits:1})} GiB`; if(n>=1024**2)return `${(n/(1024**2)).toLocaleString('it-IT',{maximumFractionDigits:1})} MiB`; return `${n.toLocaleString('it-IT')} B`; };
  const badge = state => { const value=String(state||'UNKNOWN').toUpperCase(); if(['SAFE','OPEN','CLOSED','PARKED','TRACKING','ONLINE','IDLE','READY','CURRENT','AVAILABLE','MAINS_PRESENT','HEALTHY'].includes(value))return `🟢 ${value}`; if(['UNSAFE','FAULT','OFFLINE','ALARM','MAINS_LOST'].includes(value))return `🔴 ${value}`; return `🟡 ${value}`; };
  const set = (key,value) => document.querySelectorAll(`[data-observatory-status="${key}"]`).forEach(element=>{element.textContent=value;});
  const setEagle = (key,value) => document.querySelectorAll(`[data-eagle-health="${key}"]`).forEach(element=>{element.textContent=value;});
  const setLatestScientific = (key,value) => document.querySelectorAll(`[data-latest-scientific="${key}"]`).forEach(element=>{element.textContent=value;});
  let latestObservatoryPayload = null;
  let latestEaglePayload = null;
  const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, character => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));
  // Presentation scales are separate from governed evaluation thresholds.
  const domainBar = (label, value, threshold, unit, state, note) => {
    const hasValue = state !== 'unavailable' && finiteValue(value);
    const numeric = hasValue ? Number(value) : null;
    const minimum = threshold?.minExclusive ?? threshold?.min;
    const maximum = unit.includes('%') ? 100 : threshold?.max === 0 ? 1 : threshold?.max !== undefined ? threshold.max * 2 : 20;
    const limit = threshold?.max ?? minimum;
    const ratio = hasValue ? Math.max(0, Math.min(1, numeric / maximum)) : 0;
    const isBad = hasValue && ((threshold?.max !== undefined && numeric > threshold.max) || (threshold?.minExclusive !== undefined && numeric <= threshold.minExclusive) || (threshold?.min !== undefined && numeric < threshold.min));
    const tone = !hasValue ? 'unknown' : isBad || state === 'bad' ? 'bad' : 'good';
    const display = hasValue ? `${numeric.toLocaleString('it-IT', { maximumFractionDigits: 1 })}${unit}` : 'UNKNOWN';
    const status = !hasValue ? 'Non corrente / non disponibile' : isBad ? 'Soglia superata' : 'Entro soglia';
    return `<article class="dsg-instrument is-${tone}" data-instrument-type="dial" data-instrument-value="${hasValue ? numeric : ''}" data-instrument-ratio="${ratio}" data-instrument-limit="${limit / maximum}" data-instrument-tone="${tone}"><h4>${escapeHtml(label)}</h4><div class="dsg-instrument__port" aria-hidden="true"><span class="dsg-instrument__poster" style="--instrument-fill:${ratio * 360}deg"></span></div><strong class="dsg-instrument__value">${escapeHtml(display)}</strong><span class="dsg-instrument__status">${status}</span><small>${escapeHtml(note)}</small><small>Scala 0–${maximum}${escapeHtml(unit)}${hasValue && (numeric < 0 || numeric > maximum) ? ' · fuori scala' : ''}</small></article>`;
  };
  const stateBar = (label, state, detail) => {
    const value = String(state || 'UNKNOWN').toUpperCase();
    const good = ['SAFE','OPEN','CLOSED','PARKED','TRACKING','ONLINE','IDLE','READY','MAINS_PRESENT','AVAILABLE','CURRENT','HEALTHY'].includes(value);
    const bad = ['UNSAFE','FAULT','OFFLINE','ALARM','MAINS_LOST','DEGRADED'].includes(value);
    const tone = good ? 'good' : bad ? 'bad' : 'unknown';
    const type = ({ Cupola:'dome', Montatura:'mount', Camera:'camera', Alimentazione:'power', Rete:'network', Uptime:'clock', 'Windows Time':'clock' })[label] || 'state';
    return `<article class="dsg-instrument is-${tone}" data-instrument-type="${type}" data-instrument-state="${escapeHtml(value)}" data-instrument-tone="${tone}"><h4>${escapeHtml(label)}</h4><div class="dsg-instrument__port" aria-hidden="true"><span class="dsg-instrument__symbol">${tone === 'unknown' ? '?' : bad ? '!' : '●'}</span></div><strong class="dsg-instrument__value">${escapeHtml(value)}</strong><small>${escapeHtml(detail || 'Stato descrittivo read-only')}</small></article>`;
  };
  // Validate the public measurements. The private CPU and memory sample
  // windows remain the responsibility of Invoke-EagleHealthPolicy.
  const inRange = (value, max) => finiteValue(value) &&
    (typeof value === 'number' || /^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(value.trim())) &&
    Number(value) >= 0 && Number(value) <= max;
  const volumeFree = (storage, id) => {
    const disks = Array.isArray(storage?.logical_disks) ? storage.logical_disks : [];
    const matches = disks.filter(d => d?.device_id === id);
    return matches.length === 1 && inRange(matches[0].free_pct, 100) ? Number(matches[0].free_pct) : null;
  };
  const measureValid = {
    cpu: data => inRange(data?.load_pct, 100),
    memory: data => inRange(data?.available_ratio, 1),
    storage: data => ['C:', 'D:'].every(id => volumeFree(data, id) !== null),
    uptime: data => inRange(data?.uptime_seconds, Number.MAX_SAFE_INTEGER),
    time_sync: data => parseDeadline(data?.last_successful_sync_utc)?.getTime() <= Date.now()
  };
  const eagleSummary = payload => {
    const required=['cpu','memory','storage','uptime','time_sync'];
    const current=required.filter(key=>{
      const signal=payload?.signals?.[key];
      return isFresh(payload) && isFresh(signal) && signal.quality==='CURRENT' && measureValid[key](signal.data);
    }).length;
    const unavailable=reason=>({state:'UNAVAILABLE',score:null,reason,current});
    if(!isFresh(payload))return unavailable(effectiveQuality(payload)==='UNKNOWN'?'UNKNOWN_QUALITY':'STALE_PROJECTION');
    const summary=payload.summary;
    if(!['HEALTHY','DEGRADED'].includes(summary.state))return {...summary,score:null,current};
    if(current!==required.length)return unavailable('REQUIRED_SIGNAL_NOT_CURRENT');
    if(summary.state==='HEALTHY' && ['C:', 'D:'].some(id=>volumeFree(payload.signals.storage.data,id)<20)){
      return unavailable('INCONSISTENT_STORAGE_SCORE');
    }
    if(summary.score!==(summary.state==='HEALTHY'?100:50))return unavailable('INCONSISTENT_SCORE');
    return {...summary,current};
  };
  const publishScore = (summary,transport,observed) => {
    const node=document.querySelector('[data-bkl036-score="status"]');
    if(!node?.dispatchEvent)return;
    node.eagleSnapshot={summary,transport,observed};
    node.dispatchEvent(new Event('dsg-eagle-score'));
  };
  const domainMarkup = new WeakMap();
  const renderDomainBars = () => {
    const root = document.querySelector('[data-observatory-domains]');
    if (!root) return;
    const weather = latestObservatoryPayload?.systems?.weather;
    const observatoryFresh = isFresh(latestObservatoryPayload);
    const systems = Object.fromEntries(Object.entries(latestObservatoryPayload?.systems || {}).map(([key, value]) => {
      const normalized = normalize(value);
      return [key, observatoryFresh && normalized.quality === 'CURRENT' ? normalized : { ...normalized, state: 'UNKNOWN', quality: observatoryFresh ? normalized.quality : 'STALE' }];
    }));
    const eagle = latestEaglePayload;
    const signals = eagle?.signals || {};
    const current = signal => isFresh(eagle) && signal && isFresh(signal) && signal.quality === 'CURRENT' ? signal.data || {} : null;
    const cpu = current(signals.cpu), memory = current(signals.memory), storage = current(signals.storage), timeSync = current(signals.time_sync);
    const eagleState = eagleSummary(eagle).state;
    const weatherCurrent = observatoryFresh && weather && isFresh(weather) && weather.quality === 'CURRENT' ? weather : null;
    const weatherTemp = Number(weatherCurrent?.temperature_c), weatherDew = Number(weatherCurrent?.dew_point_c);
    const dewMargin = finiteValue(weatherCurrent?.temperature_c) && finiteValue(weatherCurrent?.dew_point_c) ? weatherTemp - weatherDew : null;
    const sections = [];
    sections.push(`<section class="dsg-domain-group dsg-instrument-panel"><h3>EAGLE Health</h3><p>Policy BKL-036-F5 · aggregate: ${escapeHtml(eagleState || 'UNAVAILABLE')}</p><div class="dsg-instrument-grid">${domainBar('CPU load', measureValid.cpu(cpu) ? cpu.load_pct : null, {max:90}, ' %', cpu ? 'good' : 'unavailable', cpu ? 'verde ≤ 90%; rosso > 90%' : 'UNAVAILABLE / non corrente')}${domainBar('Memoria disponibile', measureValid.memory(memory) ? Number(memory.available_ratio) * 100 : null, {min:20}, ' %', memory ? 'good' : 'unavailable', memory ? 'verde ≥ 20%; rosso < 20%' : 'UNAVAILABLE / non corrente')}${['C:', 'D:'].map(id => { const free = volumeFree(storage, id); return domainBar(`Storage ${id}`, free, {min:20}, ' % libero', free !== null ? 'good' : 'unavailable', 'verde ≥ 20%; rosso < 20%'); }).join('')}${stateBar('Uptime', measureValid.uptime(current(signals.uptime)) ? 'CURRENT' : 'UNKNOWN', 'Nessuna soglia di degrado; freshness obbligatoria')}${stateBar('Windows Time', measureValid.time_sync(timeSync) ? 'CURRENT' : 'UNKNOWN', measureValid.time_sync(timeSync) ? 'Sync corrente verificata' : 'Sync corrente non computabile')}</div></section>`);
    sections.push(`<section class="dsg-domain-group dsg-instrument-panel"><h3>Meteo operativo</h3><p>Policy BKL-032 · decision-support read-only</p><div class="dsg-instrument-grid">${domainBar('Vento medio', weatherCurrent?.wind_speed_kmh, {max:15}, ' km/h', weatherCurrent ? 'good' : 'unavailable', 'verde ≤ 15; rosso > 15')}${domainBar('Raffiche', weatherCurrent?.wind_gust_kmh, {max:20}, ' km/h', weatherCurrent ? 'good' : 'unavailable', 'verde ≤ 20; rosso > 20')}${domainBar('Nuvolosità', weatherCurrent?.cloud_cover_pct, {max:50}, ' %', weatherCurrent ? 'good' : 'unavailable', 'verde ≤ 50%; rosso > 50%')}${domainBar('Umidità relativa', weatherCurrent?.humidity_pct, {max:90}, ' %', weatherCurrent ? 'good' : 'unavailable', 'verde ≤ 90%; rosso > 90%')}${domainBar('Margine dew point', dewMargin, {minExclusive:3}, ' °C', weatherCurrent ? 'good' : 'unavailable', 'temperatura ambiente − dewpoint; verde > 3 °C; rosso ≤ 3 °C')}${domainBar('Pioggia', weatherCurrent?.rain_rate_mm_h, {max:0}, ' mm/h', weatherCurrent ? 'good' : 'unavailable', 'verde = 0; rosso > 0')}</div></section>`);
    sections.push(`<section class="dsg-domain-group dsg-instrument-panel"><h3>Sistemi osservati</h3><p>Stato descrittivo della telemetria N.I.N.A.; nessuna soglia numerica aggiunta</p><div class="dsg-instrument-grid">${stateBar('Cupola', systems.dome?.state, systems.dome?.quality || 'UNKNOWN')}${stateBar('Montatura', systems.mount?.state, systems.mount?.quality || 'UNKNOWN')}${stateBar('Camera', systems.camera?.state, systems.camera?.quality || 'UNKNOWN')}${stateBar('Alimentazione', systems.power?.state, systems.power?.quality || 'UNKNOWN')}${stateBar('Rete', systems.network?.state, systems.network?.quality || 'UNKNOWN')}</div></section>`);
    const markup = `<div class="dsg-domain-bars__legend"><span class="is-good">Verde · entro soglia / stato positivo</span><span class="is-bad">Rosso · soglia superata / stato degradato</span><span class="is-unknown">Ambra · non corrente o non disponibile</span></div>${sections.join('')}`;
    if (domainMarkup.get(root) !== markup) { domainMarkup.set(root, markup); root.innerHTML = markup; }
  };

  const render = (payload,transport='HOSTED') => {
    latestObservatoryPayload = payload;
    armExpiry('observatory',payload,payload?.systems,()=>render(payload,transport));
    const valid=isFresh(payload);
    const systems=valid?payload?.systems||{}:{}, safety=payload?.safety||{};
    const diagnostics=Object.fromEntries(Object.entries(payload?.diagnostics||{}).filter(([key])=>
      normalize(systems[key.split('_')[0]]).quality==='CURRENT'));
    const dome=normalize(systems.dome), mount=normalize(systems.mount), camera=normalize(systems.camera), power=normalize(systems.power), network=normalize(systems.network), weather=normalize(systems.weather);
    const payloadFresh=valid; const overallQuality=effectiveQuality(payload); const safetyState=payloadFresh?text(safety.observed_state||'UNKNOWN'):'UNKNOWN';
    describeReading('observatory-status',transport,payload);
    set('transport',transport); set('quality',badge(overallQuality)); set('observed-at',parseTime(payload?.observed_at_utc)?.toLocaleString('it-IT')||'—'); set('source',text(payload?.source_component));
    set('safety-state',badge(safetyState)); set('safety-detail',`Fonte: ${text(safety.authority)} · telemetria, non autorità di comando`);
    set('dome-state',badge(dome.state)); set('dome-detail',`Shutter: ${text(diagnostics.dome_raw_shutter_status)} · qualità: ${text(dome.quality)}`);
    set('mount-state',badge(mount.state)); set('mount-detail',`parked: ${bool(diagnostics.mount_at_park)} · home: ${bool(diagnostics.mount_at_home)} · tracking: ${bool(diagnostics.mount_tracking)} · pier: ${text(diagnostics.mount_side_of_pier)}`);
    set('camera-state',badge(camera.state)); set('camera-detail',`cooler: ${bool(diagnostics.camera_cooler_on)} · power: ${number(diagnostics.camera_cooler_power_pct,0,' %')} · temperatura: ${number(diagnostics.camera_temperature_c,1,' °C')} · exposing: ${bool(diagnostics.camera_exposing)}`);
    set('power-state',badge(power.state)); set('power-detail',`Rete 12 V J6: ${bool(power.mains_present)} · fault: ${bool(power.power_fault)} · safeties: ${text(power.safeties_raw)} · mask: ${text(power.power_fault_mask)} · TS Shelter safe: ${bool(power.safety_is_safe??diagnostics.power_safety_is_safe)} · qualità: ${text(power.quality)}`);
    set('network-state',badge(network.state)); set('network-detail',`Interfaccia: ${text(diagnostics.network_interface)} · gateway: ${text(diagnostics.network_gateway)} (${bool(diagnostics.network_gateway_reachable)}, ${number(diagnostics.network_gateway_latency_ms,0,' ms')}) · Internet: ${bool(diagnostics.network_internet_reachable)} (${number(diagnostics.network_internet_latency_ms,0,' ms')}) · DNS: ${bool(diagnostics.network_dns_resolved)} (${number(diagnostics.network_dns_latency_ms,0,' ms')}) · qualità: ${text(network.quality)}`);
    set('network-link-detail',`Active link: ${text(network.active_link)} · VPN: ${bool(network.vpn)} · LTE failover: ${bool(network.lte_failover)}`);
    set('weather-state',badge(weather.state)); set('weather-temperature',number(weather.temperature_c,1,' °C')); set('weather-humidity',number(weather.humidity_pct,1,' %')); set('weather-dew-point',number(weather.dew_point_c,1,' °C')); set('weather-wind',number(weather.wind_speed_kmh,1,' km/h')); set('weather-gust',number(weather.wind_gust_kmh,1,' km/h')); set('weather-rain',number(weather.rain_rate_mm_h,2,' mm/h')); set('weather-pressure',number(weather.pressure_hpa,1,' hPa')); set('weather-cloud-cover',number(weather.cloud_cover_pct,0,' %')); set('weather-sqm',number(weather.sqm_mag_arcsec2,2,' mag/arcsec²')); set('weather-sky-temperature',number(weather.sky_temperature_c,1,' °C'));
    renderDomainBars();
  };

  const renderEagleUnavailable = quality => { describeReading('eagle-health','UNAVAILABLE',{}); armExpiry('eagle',null); publishScore(null,'UNAVAILABLE'); latestEaglePayload = null; renderDomainBars(); setEagle('quality',badge(quality||'UNKNOWN')); setEagle('summary','UNAVAILABLE / NO_CURRENT_SNAPSHOT'); setEagle('observed-at','—'); setEagle('source','—'); ['cpu','memory','storage-capacity','storage-health','uptime','time-sync'].forEach(key=>setEagle(key,'—')); };
  const validEagleSummary = summary => {
    if(typeof summary?.reason!=='string'||!summary.reason.trim())return false;
    switch(summary.state){
      case 'HEALTHY': return summary.reason==='ALL_REQUIRED_SIGNALS_HEALTHY';
      case 'DEGRADED': return summary.reason==='THRESHOLD_EXCEEDED';
      case 'UNKNOWN': return summary.reason==='POLICY_NOT_ACTIVATED';
      case 'UNAVAILABLE': return true;
      default: return false;
    }
  };
  const renderEagle = (payload,transport='HOSTED') => {
    if(payload?.component!=='DSG.EagleHealthPortalProjection'||!validEagleSummary(payload.summary))throw new Error('Invalid EAGLE health portal projection contract');
    armExpiry('eagle',payload,payload.signals,()=>renderEagle(payload,transport));
    latestEaglePayload = payload;
    const summary=eagleSummary(payload);
    describeReading('eagle-health',transport,payload);
    publishScore(summary,transport,payload.observed_at_utc);
    const payloadFresh=isFresh(payload), signals=payloadFresh?payload.signals||{}:{}; setEagle('quality',badge(effectiveQuality(payload))); setEagle('summary',`${text(summary.state)} / ${text(summary.reason)}`); setEagle('observed-at',parseTime(payload?.observed_at_utc)?.toLocaleString('it-IT')||'—'); setEagle('source',`${text(payload?.source_component)} · ${text(payload?.host)} · ${transport}`);
    const cpu=normalize(signals.cpu), memory=normalize(signals.memory), storage=normalize(signals.storage), uptime=normalize(signals.uptime), timeSync=normalize(signals.time_sync);
    const cpuData=cpu.quality==='CURRENT'?cpu.data||{}:{}, memoryData=memory.quality==='CURRENT'?memory.data||{}:{}, storageData=storage.quality==='CURRENT'?storage.data||{}:{}, uptimeData=uptime.quality==='CURRENT'?uptime.data||{}:{}, timeData=timeSync.quality==='CURRENT'?timeSync.data||{}:{};
    setEagle('cpu',cpu.quality==='CURRENT'?`${text(cpuData.model)} · load ${number(measureValid.cpu(cpuData)?cpuData.load_pct:null,0,' %')} · ${text(cpuData.physical_cores)} core / ${text(cpuData.logical_processors)} logical`:`${text(cpu.quality)} · ${text(cpu.reason)}`);
    setEagle('memory',memory.quality==='CURRENT'?`${bytes(memoryData.available_physical_bytes)} disponibili / ${bytes(memoryData.total_physical_bytes)} · ratio ${number(measureValid.memory(memoryData)?Number(memoryData.available_ratio)*100:null,1,' %')}`:`${text(memory.quality)} · ${text(memory.reason)}`);
    const logical=Array.isArray(storageData.logical_disks)?storageData.logical_disks.filter(Boolean):[]; setEagle('storage-capacity',storage.quality==='CURRENT'&&logical.length?logical.map(d=>`${text(d.device_id)} ${bytes(d.free_bytes)} liberi / ${bytes(d.size_bytes)} (${number(volumeFree(storageData,d.device_id),1,' %')})`).join(' · '):`${text(storage.quality)} · ${text(storage.reason)}`);
    const physical=Array.isArray(storageData.physical_disks)?storageData.physical_disks.filter(Boolean):[]; setEagle('storage-health',storage.quality==='CURRENT'&&physical.length?physical.map(d=>`${text(d.friendly_name)}: ${text(d.health_status)} / ${Array.isArray(d.operational_status)?d.operational_status.join(', '):text(d.operational_status)}`).join(' · '):`${text(storage.quality)} · ${text(storage.reason)}`);
    setEagle('uptime',uptime.quality==='CURRENT'?`${number(measureValid.uptime(uptimeData)?Number(uptimeData.uptime_seconds)/86400:null,2,' giorni')} · boot ${parseTime(uptimeData.last_boot_at_utc)?.toLocaleString('it-IT')||'—'}`:`${text(uptime.quality)} · ${text(uptime.reason)}`);
    setEagle('time-sync',timeSync.quality==='CURRENT'?`servizio ${text(timeData.service_state)} · sorgente ${text(timeData.time_source)} · offset ${number(timeData.offset_ms,1,' ms')}`:`${text(timeSync.quality)} · ${text(timeSync.reason)}`);
    renderDomainBars();
  };

  const renderLatestScientific = payload => { const metrics=payload?.metrics||{}; setLatestScientific('session-id',text(payload?.session_id)); setLatestScientific('target',text(payload?.target?.name)); setLatestScientific('metadata-state',text(payload?.metadata_state)); setLatestScientific('integration',metrics.integration_hours>=0?number(metrics.integration_hours,2,' h'):'—'); setLatestScientific('frames',finiteValue(metrics.completed_frames) && Number.isSafeInteger(Number(metrics.completed_frames)) && Number(metrics.completed_frames)>=0?Number(metrics.completed_frames).toLocaleString('it-IT'):'—'); setLatestScientific('rms',metrics.rms_total_arcsec>=0?number(metrics.rms_total_arcsec,3,'″'):'—'); };
  const renderUnavailable = () => render({quality:'UNKNOWN',systems:{},safety:{}},'UNAVAILABLE');
  // Two sequential attempts fit inside the 15 s polling interval.
  const READ_TIMEOUT_MS = 6000;
  const fetchJson = async url => {
    const controller = new AbortController();
    const deadline = window.setTimeout(() => controller.abort(), READ_TIMEOUT_MS);
    try {
      const response = await fetch(url, {cache:'no-store', signal:controller.signal});
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      // Keep cancellation active until the response body has been consumed.
      return await window.DSG.readProjectionJson(response);
    } finally {
      window.clearTimeout(deadline);
    }
  };
  const refreshLatestScientific = async () => {
    try {
      const payload = await fetchJson(new URL(LATEST_SCIENTIFIC_PATH,document.baseURI));
      if (payload?.schema_version !== '1.2' || typeof payload.session_id !== 'string' ||
          !window.DSG.validSessionId(payload.session_id)) {
        throw new Error('Invalid latest observation');
      }
      renderLatestScientific(payload);
    } catch (error) {
      console.warn('Digital StarGate: latest scientific observation unavailable',error);
      renderLatestScientific({});
    }
  };
  // Stage per-signal times until the channel renderer accepts the projection.
  const checkSignalTimes = (payload, field, previous) => {
    const next = new Map(previous);
    const children = Object.entries(payload[field] || {}).map(([key, signal]) => {
      if (signal?.quality !== 'CURRENT' || !isFresh(signal)) return [key, signal];
      const time = parseDeadline(signal.observed_at_utc)?.getTime();
      if (!(time >= (previous.get(key) ?? -Infinity) && time <= Date.now())) {
        return [key, {state: 'UNKNOWN', quality: 'UNKNOWN'}];
      }
      next.set(key, time);
      return [key, signal];
    });
    return {snapshot: {...payload, [field]: Object.fromEntries(children)}, next};
  };
  // Check both transports before accepting observations or advancing their timestamps.
  const knownReadings = {
    systems: ['dome', 'mount', 'camera', 'power', 'network', 'weather'],
    signals: ['cpu', 'memory', 'storage', 'uptime', 'time_sync']
  };
  const isRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const expectedSource = (payload, field, transport) => {
    const readings = payload?.[field];
    if (!isRecord(readings)) return false;
    const present = knownReadings[field].filter(key => Object.hasOwn(readings, key));
    // The static UNKNOWN EAGLE placeholder legitimately has an empty map.
    // Never label a live projection current solely on its envelope.
    if (isFresh(payload) && !present.length) return false;
    if (present.some(key => !isRecord(readings[key]) ||
        typeof readings[key].quality !== 'string' || !readings[key].quality.trim())) return false;
    if (field === 'signals') {
      return payload?.schema_version === '1.0' && payload.host === 'EAGLE30154' &&
        payload.source_component === 'DSG.EagleHostHealthCollector';
    }
    // The static unavailable placeholder has no station and cannot supply readings.
    return payload?.schema_version === '1.1' && (payload.source_instance === 'EAGLE30154' ||
      (transport === 'FALLBACK' && payload.source_instance === null && payload.quality === 'UNKNOWN'));
  };
  // A slow request may still be useful until a later poll commits a result.
  // Keep the two channels independent, including their fallback paths.
  const orderedRefresh = (endpoint, fallback, field, display, unavailable) => {
    let signalTimes = new Map();
    let issued = 0, committed = 0, latestObservation = -Infinity;
    return async () => {
      const sequence = ++issued;
      for (const [url, transport] of [[endpoint, 'CLOUD RUN'], [fallback, 'FALLBACK']]) {
        try {
          const payload = await fetchJson(new URL(url, document.baseURI).href);
          if (sequence < committed) return;
          if (!expectedSource(payload, field, transport)) throw new Error('Unexpected telemetry source or schema');
          // Request order is independent of sample order. A bad clock must
          // never advance the watermark or keep an earlier positive state.
          const observed = parseDeadline(payload?.observed_at_utc)?.getTime();
          const usable = isFresh(payload);
          if (usable && !(observed >= latestObservation && observed <= Date.now())) {
            display({...payload, quality: 'UNKNOWN', observed_at_utc: null}, transport);
          } else if (usable) {
            const {snapshot, next} = checkSignalTimes(payload, field, signalTimes);
            display(snapshot, transport);
            signalTimes = next;
            latestObservation = observed;
          } else {
            display(payload, transport);
          }
          committed = sequence;
          return;
        } catch (error) {
          if (sequence < committed) return;
          console.warn('Digital StarGate: telemetry unavailable', transport, error);
        }
      }
      committed = sequence;
      unavailable();
    };
  };
  const refreshEagleHealth = orderedRefresh(EAGLE_HEALTH_ENDPOINT, EAGLE_HEALTH_PATH, 'signals',
    renderEagle, () => renderEagleUnavailable('UNKNOWN'));
  const refresh = orderedRefresh(RUNTIME_ENDPOINT, FALLBACK_DATA_PATH, 'systems', render, renderUnavailable);
  let timer;
  const initialize = () => {
    const pause=document.querySelector('[data-status-pause]');
    if(pause?.dataset?.bound)return;
    clearInterval(timer);
    if(!document.querySelector('[data-observatory-status], [data-eagle-health]'))return;
    refreshLatestScientific();
    refreshEagleHealth();
    refresh();
    const note=document.querySelector('[data-status-pause-note]');
    const poll=()=>{if(pause?.dataset?.paused!=='true'){refresh();refreshEagleHealth();}};
    if(pause?.dataset && note && !pause.dataset.bound){
      pause.dataset.bound='true';
      pause.hidden=false;
      pause.addEventListener('click',()=>{
        const paused=pause.dataset.paused!=='true';
        pause.dataset.paused=String(paused);
        pause.textContent=paused?'Riprendi aggiornamenti':'Sospendi aggiornamenti';
        note.textContent=paused
          ? 'Aggiornamenti della telemetria e di EAGLE sospesi in questa pagina. Le richieste avviate possono concludersi. I dati scaduti vengono rimossi.'
          : "Il portale controlla telemetria ed EAGLE ogni 15 secondi. L'orario della rilevazione indica quando sono stati raccolti i dati.";
        if(!paused)poll();
      });
    }
    timer=window.setInterval(()=>{renderDomainBars();poll();},REFRESH_MS); };
  if(window.DSG?.components)window.DSG.components.register({name:'observatory-status',order:66,initialize}); else if(window.document$?.subscribe)window.document$.subscribe(initialize); else if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',initialize,{once:true}); else initialize();
})();
