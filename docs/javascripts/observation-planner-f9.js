import {createWeatherSky,formatPrecipitation} from './planner-weather-sky.mjs?v=20261006-trace';
const root=document.querySelector('[data-observation-planner-f9]');
if(root){
 const sky=createWeatherSky(document.querySelector('[data-weather-sky]'));
 let inFlight=false, expiryTimer=0, expiresAt=0, lastProjection='';
 const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const fmt=(s,tz='Europe/Rome')=>new Date(s).toLocaleString('it-IT',{timeZone:tz,day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
 const pause=document.querySelector('[data-f9-pause]');
 const notice=document.querySelector('[data-f9-refresh-state]');
 let paused=false, resumePending=false;
 const canCommit=()=>!paused && !resumePending && root.isConnected;
 let availability='';
 const announce=()=>{
   if(!notice)return;
   const cadence=paused
     ? 'Aggiornamenti sospesi. Potrebbero esserci previsioni più recenti. I dati scaduti vengono rimossi.'
     : 'Verifica ogni 5 minuti a pagina visibile.';
   const message=availability ? availability+' '+cadence : cadence;
   // Repeated polls must not trigger identical live announcements.
   if(notice.textContent!==message)notice.textContent=message;
 };
 const focusHeading=()=>{
   const heading=root.querySelector('h2');
   heading.tabIndex=-1;
   heading.focus({preventScroll:true});
   heading.scrollIntoView({block:'center',behavior:'instant'});
 };
 const fail=m=>{
   const focused=root.contains?.(document.activeElement);
   sky.clear();root.innerHTML=`<section class="dsg-op-panel"><h2>Planner corrente non disponibile</h2><p>${esc(m)}</p><p>Fail-closed: nessun dato storico viene presentato come corrente.</p></section>`;
   availability='Previsione non disponibile.';
   announce();
   if(focused)focusHeading();
 };
 const aggregateSuitability=(components,weights)=>{let numerator=0;for(const key of ['framing','filterSignal','imageScaleObjectClass'])numerator+=Math.round(weights[key]*100)*Math.round(Number(components[key])*10);let quotient=Math.floor(numerator/100),remainder=numerator%100;if(remainder>50||(remainder===50&&quotient%2===1))quotient++;return quotient/10;};
 async function refresh(){
 if(!root.isConnected)return;
 if(expiresAt && Date.now()>expiresAt && root.querySelector('#dsg-f9-results')){
   fail('Previsione scaduta: attesa di un nuovo run verificato.');
 }
 if(paused || inFlight)return;
 inFlight=true;
 const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),15000);
 try{
  const response=await fetch('../data/observation-planner-f9-current-night.json',{cache:'no-store',signal:controller.signal});
  if(!response.ok)throw new Error(`projection F9 assente (HTTP ${response.status})`);
  if(!root.isConnected)return;
  const d=await window.DSG.readProjectionJson(response).catch(()=>{throw new Error('proiezione JSON o codifica UTF-8 non valida');});
  const b=d.boundaries||{}, f=d.forecast||{};
  if(d.projectionType!=='BKL031_F9_REPEATABLE_CURRENT_NIGHT'||d.authority!=='NONE'||d.consumerMode!=='READ_ONLY')throw new Error('identity/authority boundary non valida');
  if(f.providerId!=='METEOHUB'||f.upstreamAuthorityId!=='ITALIAMETEO_ARPAE'||f.modelId!=='ICON_2I'||f.freshnessState!=='FRESH')throw new Error('lineage forecast non valida');
  const runMs=Date.parse(f.runInitialisationUtc),retrievedMs=Date.parse(f.retrievedAtUtc),generatedMs=Date.parse(d.generatedAtUtc),runAge=(Date.now()-runMs)/3600000;
  if(!Number.isFinite(runMs)||!Number.isFinite(retrievedMs)||!Number.isFinite(generatedMs)||runAge<0||runAge>18||retrievedMs<runMs||retrievedMs-runMs>18*3600000||generatedMs!==retrievedMs)throw new Error('forecast non corrente o timestamp non valido');
  const nightEndMs=Date.parse(d.nightWindow?.toUtcExclusive);
  if(!Number.isFinite(nightEndMs)||nightEndMs<=Date.now())throw new Error('finestra notturna terminata o non valida');
  if(b.recurringTraffic!==true||b.monetaryBudgetEur!==0||b.rawGribRetention!=='NONE_EPHEMERAL_ONLY'||b.readinessAuthority!==false||b.automaticTargetSelection!==false||b.schedulingAuthority!==false||b.actionAuthority!=='NONE'||b.commandAuthority!=='NONE'||b.safetyAuthority!=='LOCAL_PHYSICAL_INTERLOCKS'||b.protectedCoordinatesPublished!==false)throw new Error('boundary F9 non valida');
  if(d.method?.id!=='BKL031-F9-SWISSEPH-MOSHIER-SIDEREAL@1.2'||d.method?.minimumTargetAltitudeDeg!==20||d.method?.ephemerisMode!=='EXPLICIT_MOSEPH_NO_FALLBACK'||d.attribution?.license!=='CC BY 4.0'||d.site?.coordinateDisclosure!=='PROHIBITED')throw new Error('metodo, quota minima, attribuzione o pubblicazione sito non validi');
  const weatherPolicy=d.weatherPolicy,limits=weatherPolicy?.limits;
  const weatherPolicyValid=weatherPolicy?.id==='DSG-F9-PLANNER-WEATHER-GATE@1.3'&&weatherPolicy?.precipitationNumericalZeroMm===1e-12&&weatherPolicy?.authority==='ADVISORY_PLANNING_ONLY'&&weatherPolicy?.cloudLimitRationale==='OWNER_PLANNING_CONSTRAINT_STRICTER_THAN_BKL032_50_PERCENT'&&limits?.cloudCoverPct===20&&limits?.relativeHumidityPct===90&&limits?.precipitationMm===0&&limits?.windSpeedKmh===15&&limits?.windGustKmh===20&&limits?.dewPointMarginC===3;
  if(weatherPolicyValid&&d.hourly.some(row=>{const x=row.weather||{},p=x.precipitationMm,t=x.precipitationNumericalTraceMm;return !Number.isFinite(p)||p<0||(p>0&&p<=1e-12)||(t!==undefined&&(!Number.isFinite(t)||t<=0||t>1e-12||p!==0));}))throw new Error('Normalizzazione precipitazione non valida.');
  const payload=JSON.stringify(d),raw=payload.toLowerCase();for(const key of ['latitudedeg','longitudedeg','elevationm','gridlatitude','gridlongitude'])if(raw.includes(key))throw new Error('projection contiene coordinate protette');
  const options=d.setupProfiles.map(s=>`<option value="${esc(s.setupId)}">${esc(s.setupName)}</option>`).join('');
  const first=d.hourly[0], solar=d.hourly.map(x=>x.solarAltitudeDeg), moon=d.hourly.map(x=>x.moonAltitudeDeg), siteTz=d.site?.timezoneIana||'Europe/Rome';
  const sampleTime=Date.now();
  const nearest=d.hourly.reduce((best,row)=>Math.abs(Date.parse(row.validAtUtc)-sampleTime)<Math.abs(Date.parse(best.validAtUtc)-sampleTime)?row:best,d.hourly[0]);
  const weather=nearest.weather||{};
  const sampleContent=()=>`<div class="dsg-op-panel__head"><div><span>REAL FORECAST SAMPLE</span><h2>Meteo più vicino all'ora locale di Manciano</h2></div><small>${fmt(nearest.validAtUtc,siteTz)} · ${esc(siteTz)}</small></div><div class="dsg-op-facts"><article><span>NUVOLOSITÀ</span><strong>${weather.cloudCoverPct.toFixed(1)}%</strong></article><article><span>UMIDITÀ RELATIVA</span><strong>${weather.relativeHumidityPct.toFixed(1)}%</strong></article><article><span>PRECIPITAZIONE</span><strong>${weather.precipitationUncertain===true?'indeterminata':esc(formatPrecipitation(weather.precipitationMm))+' mm'}</strong></article><article><span>VENTO</span><strong>${weather.windSpeedKmh.toFixed(1)} km/h</strong><small>raffiche ${weather.windGustKmh.toFixed(1)} km/h</small></article></div><p><small>Campione orario selezionato per prossimità all'ora corrente del sito; dati read-only, non readiness.</small></p>`;
  // A publication can remain identical across several hourly samples.
  if(payload===lastProjection&&root.querySelector('#dsg-f9-results')){
    if(!canCommit())return;
    const sample=root.querySelector('[data-f9-sample]');
    if(sample){
      if(sample.dataset.f9Sample!==nearest.validAtUtc){
        sample.innerHTML=sampleContent();
        sample.dataset.f9Sample=nearest.validAtUtc;
      }
      return;
    }
  }
  const minMax=(values)=>`${Math.min(...values).toFixed(1)}° / ${Math.max(...values).toFixed(1)}°`;
  const range=(values)=>`${Math.min(...values).toFixed(1)} / ${Math.max(...values).toFixed(1)}`;
  const dewPointMargin=x=>Number((x.temperatureC-x.dewPointC).toFixed(2));
  const weatherGate=x=>{const fields=['temperatureC','dewPointC','cloudCoverPct','relativeHumidityPct','precipitationMm','windSpeedKmh','windGustKmh'];if(!weatherPolicyValid||fields.some(k=>!Number.isFinite(x?.[k])))return {go:false,reasons:[weatherPolicyValid?'meteo incompleto':'policy/campi meteo planner non aggiornati']};const reasons=[];if('precipitationUncertain' in x&&x.precipitationUncertain!==false)reasons.push('precipitazione indeterminata (precisione GRIB)');if(x.cloudCoverPct>limits.cloudCoverPct)reasons.push(`nuvole >${limits.cloudCoverPct}%`);if(x.relativeHumidityPct>limits.relativeHumidityPct)reasons.push(`UR >${limits.relativeHumidityPct}%`);if(x.precipitationMm>limits.precipitationMm)reasons.push('pioggia');if(x.windSpeedKmh>limits.windSpeedKmh)reasons.push(`vento >${limits.windSpeedKmh} km/h`);if(x.windGustKmh>limits.windGustKmh)reasons.push(`raffiche >${limits.windGustKmh} km/h`);if(dewPointMargin(x)<=limits.dewPointMarginC)reasons.push(`margine temperatura − dewpoint ≤${limits.dewPointMarginC} °C`);return {go:reasons.length===0,reasons};};
  const nightWeather=d.hourly.map(row=>row.weather||{}), average=values=>values.reduce((sum,value)=>sum+value,0)/Math.max(values.length,1);
  if(d.rankings.some(r=>r.targets.some(t=>t.bestWindows.some(w=>d.hourly.some(row=>Date.parse(row.validAtUtc)>=Date.parse(w.fromUtc)&&Date.parse(row.validAtUtc)<Date.parse(w.toUtcExclusive)&&'precipitationUncertain' in row.weather&&row.weather.precipitationUncertain!==false)))))throw new Error('Finestra consigliata incompatibile con precipitazione indeterminata.');
  const cloudValues=nightWeather.map(x=>x.cloudCoverPct), humidityValues=nightWeather.map(x=>x.relativeHumidityPct), precipitationValues=nightWeather.map(x=>x.precipitationMm), windValues=nightWeather.map(x=>x.windSpeedKmh), gustValues=nightWeather.map(x=>x.windGustKmh);
  const display=(value,digits=1,suffix='')=>Number.isFinite(value)?`${value.toFixed(digits)}${suffix}`:'ND';
  const nightRows=d.hourly.map(row=>{const x=row.weather||{},gate=weatherGate(x),badge=gate.go?'GO':'NO-GO',state=gate.go?'go':'no-go';return `<tr><td>${fmt(row.validAtUtc,siteTz)}</td><td><span class="dsg-op-weather-gate dsg-op-weather-gate--${state}" aria-label="Meteo ${badge}">${badge}</span>${gate.reasons.length?`<small class="dsg-op-weather-reasons">${gate.reasons.map(esc).join(' · ')}</small>`:''}</td><td>${display(x.cloudCoverPct,1,'%')}</td><td>${display(x.relativeHumidityPct,1,'%')}</td><td>${x.precipitationUncertain===true?'indeterminata':esc(formatPrecipitation(x.precipitationMm))+' mm'}</td><td>${display(x.windSpeedKmh,1)} / ${display(x.windGustKmh,1)} km/h</td><td>${display(Number.isFinite(x.temperatureC)&&Number.isFinite(x.dewPointC)?dewPointMargin(x):NaN,1,' °C')}</td></tr>`}).join('');
  if(d.suitabilityEvidence?.methodId!=='BKL031-F9-SETUP-SUITABILITY@1.0'||JSON.stringify(d.suitabilityEvidence?.componentWeights)!==JSON.stringify({framing:0.45,filterSignal:0.3,imageScaleObjectClass:0.25}))throw new Error('metodo suitability non aggiornato');
  const cases=new Map((d.suitabilityEvidence?.cases||[]).map(x=>[`${x.setupId}|${x.targetKey}`,x]));
  for(const c of cases.values()){const w=d.suitabilityEvidence.componentWeights,expected=aggregateSuitability(c.components,w);if(Math.abs(expected-c.aggregateScore)>0.051)throw new Error('score suitability incoerente con i componenti');}
  const profiles=new Map((d.targetProfiles||[]).map(x=>[x.targetKey,x]));
  const categoryLabel=value=>({EMISSION_NEBULA:'Nebulosa a emissione',PLANETARY_NEBULA:'Nebulosa planetaria',DARK_NEBULA:'Nebulosa oscura',GALAXY:'Galassia',OPEN_CLUSTER:'Ammasso aperto',GLOBULAR_CLUSTER:'Ammasso globulare'}[value]||value||'Categoria non disponibile');
  const categories=[...new Set((d.targetProfiles||[]).map(x=>x.objectType).filter(Boolean))].sort();
  if(!canCommit())return;
  // Read controls at commit time: the user may have changed them during fetch.
  const selected=[...root.querySelectorAll('select')].map(e=>[e.id,e.value]);
  const active=document.activeElement;
  // The unavailable heading can own focus after expiry or a failed request.
  const headingFocused=active && active===root.querySelector('h2');
  const focused=selected.some(([id])=>id===active?.id) && root.contains(active);
  const oldTop=focused && active.getBoundingClientRect().top;
  root.innerHTML=`<section class="dsg-op-panel"><h2>Planner della notte corrente</h2><p><strong>Fonte:</strong> MeteoHub · ItaliaMeteo/ARPAE ICON-2I ${esc(f.runInitialisationUtc)} · <strong>aggiornato:</strong> ${fmt(d.generatedAtUtc,siteTz)}</p><div class="dsg-op-facts"><article><span>FINESTRA NOTTURNA</span><strong>${fmt(d.nightWindow.fromUtc,siteTz)}–${fmt(d.nightWindow.toUtcExclusive,siteTz)}</strong></article><article><span>ALTITUDINE SOLE</span><strong>${minMax(solar)}</strong></article><article><span>ALTITUDINE LUNA</span><strong>${minMax(moon)}</strong></article><article><span>ILLUMINAZIONE LUNA</span><strong>${(first.moonIlluminatedFraction*100).toFixed(1)}%</strong></article></div><section class="dsg-op-panel" data-f9-sample="${esc(nearest.validAtUtc)}">${sampleContent()}</section><p><strong>Catalogo:</strong> ${esc(d.targetCatalog?.catalogCompleteness||'bounded')} · ${esc(d.targetCatalog?.candidateCount||0)} nuovi candidati oltre allo storico governato.</p><div class="dsg-op-facts"><label><strong>Setup</strong><select id="dsg-f9-setup">${options}</select></label><label><strong>Stato acquisizione</strong><select id="dsg-f9-status"><option value="ALL">Tutti</option><option value="NOT_YET_ACQUIRED">Solo nuovi target</option><option value="ACQUIRED_HISTORY">Solo storico</option></select></label><label><strong>Categoria</strong><select id="dsg-f9-category"><option value="ALL">Tutte</option>${categories.map(x=>`<option value="${esc(x)}">${esc(categoryLabel(x))}</option>`).join('')}</select></label></div><p><small>I nuovi target derivano dal catalogo pubblico governato; la suitability è advisory e non sostituisce una calibrazione ottica.</small></p><div id="dsg-f9-results"></div><p><small>GO/NO-GO meteo indica solo l'idoneità advisory delle singole ore, non è readiness né autorizzazione ad aprire la cupola; interlock locali, readiness BKL-032 e Safety Authority restano distinti.</small></p></section>`;
  const fullNightPanel=`<section class="dsg-op-panel dsg-op-night-forecast"><div class="dsg-op-panel__head"><div><span>FULL NIGHT FORECAST</span><h2>Previsione completa della notte a Manciano</h2></div><small>${d.hourly.length} campioni orari · ${esc(siteTz)}</small></div><div class="dsg-op-facts"><article><span>NUVOLOSITÀ</span><strong>${minMax(cloudValues)}%</strong><small>media ${average(cloudValues).toFixed(1)}%</small></article><article><span>UMIDITÀ RELATIVA</span><strong>${minMax(humidityValues)}%</strong><small>media ${average(humidityValues).toFixed(1)}%</small></article><article><span>PRECIPITAZIONE TOTALE</span><strong>${nightWeather.some(x=>x.precipitationUncertain!==undefined&&x.precipitationUncertain!==false)?'indeterminata':esc(formatPrecipitation(precipitationValues.reduce((sum,value)=>sum+value,0)))+' mm'}</strong><small>picco orario ${nightWeather.some(x=>x.precipitationUncertain!==undefined&&x.precipitationUncertain!==false)?'indeterminato':esc(formatPrecipitation(Math.max(...precipitationValues)))+' mm'}</small></article><article><span>VENTO MASSIMO</span><strong>${Math.max(...windValues).toFixed(1)} km/h</strong><small>raffiche max ${Math.max(...gustValues).toFixed(1)} km/h</small></article></div><div class="dsg-op-night-table"><table><thead><tr><th>Ora locale</th><th>Semaforo meteo</th><th>Nuvole</th><th>UR</th><th>Pioggia</th><th>Vento / raffiche</th><th>Margine temperatura − dewpoint</th></tr></thead><tbody>${nightRows}</tbody></table></div><p><small>${weatherPolicyValid?'Margine = temperatura (°C) − dewpoint (°C). NO-GO se il margine è ≤3 °C; GO rispetto al dewpoint se è >3 °C. Si applica a ogni riga oraria; dati mancanti producono NO-GO. Altri vincoli planner: nuvole ≤20%, pioggia =0, vento ≤15 km/h, raffiche ≤20 km/h e UR ≤90%. La soglia readiness BKL-032 resta distinta.':'Projection precedente alla policy meteo: i semafori sono NO-GO/indeterminati e la graduatoria è sospesa finché non arriva un aggiornamento F9 verificabile.'}</small></p></section>`;
  root.querySelectorAll('.dsg-op-panel')[1]?.insertAdjacentHTML('afterend',fullNightPanel);
  const fullNight=root.querySelector('.dsg-op-night-forecast');
  if(fullNight){const summary=fullNight.querySelectorAll('.dsg-op-facts article strong');if(summary[0])summary[0].textContent=`${range(cloudValues)}%`;if(summary[1])summary[1].textContent=`${range(humidityValues)}%`;}
  const select=root.querySelector('#dsg-f9-setup'),statusSelect=root.querySelector('#dsg-f9-status'),categorySelect=root.querySelector('#dsg-f9-category'),out=root.querySelector('#dsg-f9-results');
  const render=()=>{if(!weatherPolicyValid){out.innerHTML='<p>Graduatoria e finestre sospese: è in attesa della prossima projection F9 con policy meteo e temperatura/dewpoint. Le ore restano NO-GO/indeterminate.</p>';return;}const ranking=d.rankings.find(x=>x.setupId===select.value);if(!ranking)return fail('setup non governato');const filtered=ranking.targets.filter(t=>{const p=profiles.get(t.targetKey)||{};return (statusSelect.value==='ALL'||t.acquisitionState===statusSelect.value)&&(categorySelect.value==='ALL'||p.objectType===categorySelect.value)});out.innerHTML=filtered.length?filtered.map((t,i)=>{const p=profiles.get(t.targetKey)||{},c=cases.get(`${select.value}|${t.targetKey}`),comp=c?Object.entries(c.components).map(([key,value])=>`${esc(key)} ${Number(value).toFixed(1)}/100`).join(' · '):'non disponibile';const reasons=c?.reasonCodes?.map(esc).join(' · ')||'nessuna';const peak=Math.max(...d.hourly.map(x=>x.targets[t.targetKey]?.altitudeDeg??-90));const state=t.acquisitionState==='NOT_YET_ACQUIRED'?'NUOVO TARGET':'GIÀ PRESENTE NELLO STORICO';return `<article class="dsg-op-card"><h3>${i+1}. ${esc(t.targetName)} <span class="dsg-op-card__meta">${state} · ${esc(categoryLabel(p.objectType))}</span></h3><p>Suitability target/setup: <strong>${Number(t.setupSuitabilityScore).toFixed(1)}/100</strong> <span class="dsg-op-card__meta">(framing · filtro/segnale · scala/classe)</span></p><p><strong>Componenti (pesi framing 45%, filtro/segnale 30%, scala/classe 25%):</strong> ${comp}</p><p><strong>Motivazioni:</strong> ${reasons}</p><p><strong>Ranking spiegabile:</strong> 60% astronomia + 30% meteo + 10% suitability · ${Number(t.eligibleTwoHourWindowCount)} intervalli candidati da 2h · quota massima ${peak.toFixed(1)}° · soglia minima finestra 20°</p>${t.bestWindows.length?t.bestWindows.map(w=>`<p>${fmt(w.fromUtc,siteTz)}–${fmt(w.toUtcExclusive,siteTz)} · score advisory ${Number(w.advisoryScore).toFixed(1)} · quota media ${Number(w.meanAltitudeDeg).toFixed(1)}° · nuvolosità media ${Number(w.meanCloudCoverPct).toFixed(1)}% · penalità lunare ${Number(w.lunarPenaltyPct).toFixed(1)}% (Luna media ${Number(w.meanMoonAltitudeDeg).toFixed(1)}°, illuminazione ${(Number(w.meanMoonIlluminatedFraction)*100).toFixed(1)}%, separazione ${Number(w.meanMoonSeparationDeg).toFixed(1)}°)</p>`).join(''):'<p>Nessuna finestra supera i filtri meteo e astronomici nella projection corrente.</p>'}</article>`}).join(''):'<p>Nessun target corrisponde ai filtri selezionati.</p>';};
  for(const [id,value] of selected){const control=root.querySelector(`#${id}`);if(control&&[...control.options].some(o=>o.value===value))control.value=value;}
  // The native select already exposes the selected option to assistive technology.
  for(const control of root.querySelectorAll('#dsg-f9-setup')){
    const caption=document.createElement('small');
    caption.className='dsg-op-selection';
    caption.setAttribute('aria-hidden','true');
    control.after(caption);
    const sync=()=>{caption.textContent=control.selectedOptions[0]?.textContent || '';};
    control.addEventListener('change',sync);
    sync();
  }
  [select,statusSelect,categorySelect].forEach(control=>control.addEventListener('change',render));render();
  if(focused){
    const next=root.querySelector('#'+active.id);
    if(next){
      next.focus({preventScroll:true});
      window.scrollBy({top:next.getBoundingClientRect().top-oldTop,behavior:'instant'});
    }
  }
  sky.show(d);
  clearTimeout(expiryTimer);expiresAt=Math.min(runMs+18*3600000,Date.parse(d.nightWindow.toUtcExclusive));
  expiryTimer=setTimeout(()=>{fail('Previsione scaduta: attesa di un nuovo run verificato.');refresh();},Math.max(1,expiresAt-Date.now()+1));
  const freshness=document.createElement('p');freshness.className='dsg-op-refresh-status';
  freshness.textContent=`Run ${fmt(f.runInitialisationUtc,siteTz)} · valido fino al ${fmt(new Date(expiresAt).toISOString(),siteTz)}.`;
  root.prepend(freshness);lastProjection=payload;
  availability='Previsione disponibile.';
  announce();
  if(headingFocused)focusHeading();
 }catch(error){fail(error.message||'errore sconosciuto')}finally{
   clearTimeout(timeout);
   inFlight=false;
   if(pause)pause.hidden=false;
   if(resumePending){resumePending=false;refresh();}
 }
 }
 pause?.addEventListener?.('click',()=>{
   paused=!paused;
   pause.textContent=paused?'Riprendi aggiornamenti':'Sospendi aggiornamenti';
   announce();
   if(!paused){
     if(inFlight)resumePending=true;
     else refresh();
   }
 });
 announce();
 refresh();
 const interval=setInterval(()=>{if(!document.hidden)refresh();},300000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
 window.addEventListener('pageshow',event=>{if(event.persisted)refresh();});
 window.addEventListener('pagehide',event=>{if(!event.persisted){clearInterval(interval);clearTimeout(expiryTimer);}});
}
