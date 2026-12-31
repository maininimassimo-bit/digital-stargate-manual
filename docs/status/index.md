---
search:
  boost: 2
tags: [Stato osservatorio, Observatory Status]
description: "Stato osservato dell’osservatorio Digital StarGate: telemetria, meteo, cupola, montatura, AllSky ed EAGLE Health con qualità e aggiornamento dei dati."
---

# Observatory Status

> Per fermare l’anteprima Allsky, scegli **Vista essenziale**. Rimane visibile solo l’ultimo fotogramma già ricevuto. Se la prima immagine è ancora in arrivo, l’anteprima resta vuota. Con **Attiva il live** richiedi una nuova immagine.

> Nei test locali il relay scarta i campioni arretrati di Observatory Status ed EAGLE Health. Se due invii allo stesso istante contengono dati diversi, conserva il primo accettato. La verifica sul servizio operativo resta aperta.

> **Modalità read-only.** Questa pagina visualizza osservazioni operative e non costituisce Safety Authority né un canale di comando. Dati assenti o scaduti sono mostrati come `UNKNOWN`; l'ultimo valore noto non viene interpretato come stato corrente.

> Se la qualità complessiva della telemetria manca o è sconosciuta, gli stati osservati restano `UNKNOWN` anche prima della scadenza. Se manca la qualità della proiezione EAGLE, il punteggio risulta `UNAVAILABLE`.

> La scadenza richiede una data valida con ora e fuso esplicito. Per ciascun canale, una risposta tardiva non sostituisce un risultato già pubblicato da una richiesta successiva.

> Per ogni canale, la pagina confronta l’orario di osservazione complessivo con l’ultimo accettato e con l’orologio del dispositivo. Un orario assente, non valido, precedente o futuro rende indisponibili gli stati del canale. Il confronto riparte alla ricarica. Se l’orologio del dispositivo è indietro, anche un dato recente può risultare indisponibile.

> La pagina controlla anche l’orario di ciascun segnale corrente. Se un segnale ha un orario assente, non valido, futuro o precedente al suo ultimo campione accettato, la pagina oscura quel valore e i relativi dettagli. Gli altri segnali validi restano visibili. Se il segnale è necessario al punteggio EAGLE, il punteggio diventa `UNAVAILABLE`.

> Nelle tabelle, `—` indica un valore mancante o non interpretabile. Uno zero numerico indica una misura o un conteggio pari a zero.

> **Come leggere le fonti.** Il portale cerca le rilevazioni sul servizio remoto (CLOUD RUN). Se la richiesta fallisce o la risposta non supera i controlli di formato, il browser prova la copia statica del portale (FALLBACK). Un errore 404 con codice `snapshot_unavailable` indica che il servizio non ha potuto fornire una rilevazione valida. La copia di riserva può essere precedente. Lo stato UNKNOWN indica che il dato non è confermato.

<p role="status" aria-atomic="true">Osservatorio <span data-observatory-status="reading">In attesa della verifica.</span></p>
<p role="status" aria-atomic="true">EAGLE <span data-eagle-health="reading">In attesa della verifica.</span></p>

<button class="md-button" type="button" data-status-pause hidden>Sospendi aggiornamenti</button>
<p role="status" data-status-pause-note>Il portale controlla telemetria ed EAGLE ogni 15 secondi. L'orario della rilevazione indica quando sono stati raccolti i dati.</p>

<div class="dsg-status-overview">
<div class="dsg-status-visuals">
<!-- DSG:IMMERSIVE-SCENE -->
<!-- DSG:ALLSKY-PREVIEW -->
</div>

<div class="dsg-kpi-grid dsg-status-kpi-grid">
<div class="dsg-kpi"><span class="dsg-kpi__label">Qualità telemetria</span><span class="dsg-kpi__value" data-observatory-status="quality">🟡 UNKNOWN</span><span class="dsg-kpi__detail">Rilevazione: <span data-observatory-status="observed-at">—</span> · sorgente: <span data-observatory-status="source">—</span> · trasporto: <span data-observatory-status="transport">—</span></span></div>
<div class="dsg-kpi"><span class="dsg-kpi__label">Safety osservata</span><span class="dsg-kpi__value" data-observatory-status="safety-state">🟡 UNKNOWN</span><span class="dsg-kpi__detail" data-observatory-status="safety-detail">Telemetria N.I.N.A., non autorità safety</span></div>
<div class="dsg-kpi"><span class="dsg-kpi__label">Meteo disponibile</span><span class="dsg-kpi__value" data-observatory-status="weather-state">🟡 UNKNOWN</span><span class="dsg-kpi__detail">Disponibilità della telemetria meteo N.I.N.A.</span></div>
<div class="dsg-kpi"><span class="dsg-kpi__label">Cupola osservata</span><span class="dsg-kpi__value" data-observatory-status="dome-state">🟡 UNKNOWN</span><span class="dsg-kpi__detail" data-observatory-status="dome-detail">Shutter: —</span></div>
<div class="dsg-kpi"><span class="dsg-kpi__label">Montatura osservata</span><span class="dsg-kpi__value" data-observatory-status="mount-state">🟡 UNKNOWN</span><span class="dsg-kpi__detail" data-observatory-status="mount-detail">parked: — · tracking: —</span></div>
<div class="dsg-kpi"><span class="dsg-kpi__label">Camera osservata</span><span class="dsg-kpi__value" data-observatory-status="camera-state">🟡 UNKNOWN</span><span class="dsg-kpi__detail" data-observatory-status="camera-detail">cooler: — · temperatura: —</span></div>
<div class="dsg-kpi"><span class="dsg-kpi__label">Power</span><span class="dsg-kpi__value" data-observatory-status="power-state">🟡 UNKNOWN</span><span class="dsg-kpi__detail" data-observatory-status="power-detail">Rete 12 V J6: — · fault: —</span></div>
<div class="dsg-kpi"><span class="dsg-kpi__label">Rete osservata</span><span class="dsg-kpi__value" data-observatory-status="network-state">🟡 UNKNOWN</span><span class="dsg-kpi__detail" data-observatory-status="network-detail">Telemetria Network N.I.N.A. non ancora disponibile</span></div>
</div>

</div>

## Observatory Health Score

> **Proiezione pubblica read-only.** Il consumer tenta prima la projection live EAGLE Health del relay AP-008; usa la projection archiviata solo come fallback. La pausa interrompe le nuove letture periodiche della telemetria e di EAGLE nel browser. La scadenza dei dati resta attiva. Il punteggio live richiede cinque segnali correnti e un valore coerente con lo stato pubblicato. Il valore è descrittivo, non sostituisce BKL-032 e non costituisce Safety Authority o autorizzazione a comandare apparati.

| Campo | Valore |
|---|---|
| Score | <span data-bkl036-score="status">🟡 UNAVAILABLE</span> |
| Segnali correnti o domini di archivio | <span data-bkl036-score="domains">—</span> |
| Valutazione | <span data-bkl036-score="timestamp">—</span> |
| Fonte | <span data-bkl036-score="source">repository evidence / non-live / non-real-time</span> |
| Motivo | <span data-bkl036-score="reason">—</span> |

Per la projection live EAGLE Health, lo score è `100` quando i cinque segnali obbligatori risultano correnti e sani, `50` quando la policy rileva una degradazione e `UNAVAILABLE` quando un segnale obbligatorio non è computabile o fresco. Non viene pubblicato alcun punteggio parziale.

Se la fonte corrente manca, il punteggio di archivio indica la comparabilità dei dati alla data di valutazione. Vale `100` solo se tutti e sette i domini erano presenti, comparabili e aggiornati. In caso contrario compare `UNAVAILABLE`. Un punteggio storico di `100` non garantisce che gli apparati siano sani oggi.

La pagina verifica carico CPU, quota di memoria disponibile, spazio libero su C e D, tempo di attività e ultima sincronizzazione riuscita. Un volume obbligatorio assente o duplicato rende il punteggio indisponibile. Se un volume ha meno del 20% libero, un punteggio ricevuto di `100` risulta incoerente e viene escluso. Le finestre temporali di CPU e memoria sono valutate alla fonte. L’esportatore del repository esclude dal punteggio le finestre con percentuali fuori dall’intervallo 0–100 e i volumi obbligatori duplicati. La proiezione pubblica conserva gli orari UTC e non espone le serie private.

La versione del raccoglitore nel repository richiede cinque coppie CPU e memoria negli ultimi 300 secondi, distanziate di almeno 60 secondi. Una lettura incompleta azzera la finestra. Dopo il passaggio da una finestra senza orari individuali il punteggio resta indisponibile fino alla raccolta di cinque nuove coppie. Se una sonda obbligatoria fallisce, l’esportatore del repository genera una nuova proiezione con punteggio indisponibile e conserva le altre misure valide. I dettagli diagnostici del guasto restano locali. Prima dell’invio, lo script del repository controlla gli orari con fuso esplicito e rifiuta osservazioni future, scadenze superate o precedenti all’osservazione. Uno stato `UNAVAILABLE` con orari validi può superare la validazione. La distribuzione sul dispositivo resta da verificare.

Gli script di pubblicazione EAGLE e Observatory Status del repository ricontrollano la scadenza prima di ogni nuovo tentativo. `MaxRetries` indica le ripetizioni oltre al primo invio. Con il valore predefinito 2 sono possibili al massimo tre tentativi, con lo stesso contenuto e identificativo.

Per confermare l’invio, gli script richiedono una risposta HTTP 202 con esito `accepted`, identificativo corrispondente e canale corretto. Solo il relay locale di Observatory Status può omettere il canale. Una ricevuta incoerente lascia l’invio senza conferma e non provoca una ripetizione automatica. L’accettazione del relay non dimostra che un browser abbia già aggiornato la pagina. Gli script del repository trasmettono il JSON in UTF-8 senza indicatore iniziale BOM, conservando accenti e simboli delle unità di misura.

## EAGLE Health e telemetria del computer { #eagle-health }

> **Evidence host read-only.** Questa sezione mostra evidence del computer `EAGLE30154`; applica esclusivamente la policy descrittiva BKL-036-F5 e non esegue remediation. In assenza di una projection corrente, lo stato resta `UNAVAILABLE`.

| Evidenza | Valore |
|---|---|
| Qualità | <span data-eagle-health="quality">🟡 UNKNOWN</span> |
| Policy complessiva | <span data-eagle-health="summary">UNAVAILABLE / NO_CURRENT_SNAPSHOT</span> |
| Rilevazione | <span data-eagle-health="observed-at">—</span> |
| Provenienza | <span data-eagle-health="source">—</span> |
| CPU | <span data-eagle-health="cpu">—</span> |
| Memoria | <span data-eagle-health="memory">—</span> |
| Capacità storage | <span data-eagle-health="storage-capacity">—</span> |
| Salute fisica storage | <span data-eagle-health="storage-health">—</span> |
| Uptime | <span data-eagle-health="uptime">—</span> |
| Windows Time | <span data-eagle-health="time-sync">—</span> |

Capacità logica e salute fisica dei dischi sono evidence indipendenti: il portale non deriva uno stato fisico dalla percentuale di spazio libero e non applica soglie numeriche non governate.

## Strumenti digitali read-only { #barre-di-dominio-read-only }

<div class="dsg-instrument-controls"><button type="button" data-instruments-mode aria-pressed="false" hidden>Vista essenziale</button><small>Quadranti e simboli 3D · sola lettura · tacche ambra: soglie governate</small></div>

<div class="dsg-domain-bars" data-observatory-domains>
<p class="dsg-domain-bars__loading">Caricamento degli strumenti digitali… Valori non disponibili; nessuno stato operativo deducibile.</p>
</div>

La visualizzazione applica esclusivamente le soglie già approvate per BKL-032 e BKL-036-F5. Il rosso indica il superamento della soglia governata; l’ambra indica dato non corrente, non calcolabile o dominio senza soglia numerica. Le scale dei quadranti sono dichiarate e non introducono nuove soglie; i valori fuori scala restano leggibili. I simboli degli apparati sono schematici: lo stato testuale è autorevole, `UNKNOWN` non è una percentuale. Gli strumenti sono descrittivi e non costituiscono readiness, Safety Authority o comando. La vista essenziale mantiene tutti i valori senza WebGL.

## Meteo operativo e telemetria { #meteo-operativo }

| Parametro | Valore |
|---|---|
| Disponibilità | <span data-observatory-status="weather-state">🟡 UNKNOWN</span> |
| Temperatura | <span data-observatory-status="weather-temperature">—</span> |
| Umidità | <span data-observatory-status="weather-humidity">—</span> |
| Dew point | <span data-observatory-status="weather-dew-point">—</span> |
| Vento | <span data-observatory-status="weather-wind">—</span> |
| Raffiche | <span data-observatory-status="weather-gust">—</span> |
| Pioggia | <span data-observatory-status="weather-rain">—</span> |
| Pressione | <span data-observatory-status="weather-pressure">—</span> |
| Nuvolosità | <span data-observatory-status="weather-cloud-cover">—</span> |
| SQM | <span data-observatory-status="weather-sqm">—</span> |
| Temperatura cielo | <span data-observatory-status="weather-sky-temperature">—</span> |

## Telemetria di cupola, montatura e altri sistemi { #stato-sistemi-osservato }

| Sistema | Stato | Dettaglio |
|---|---|---|
| Safety Monitor | <span data-observatory-status="safety-state">🟡 UNKNOWN</span> | <span data-observatory-status="safety-detail">Telemetria N.I.N.A., non autorità safety</span> |
| Cupola | <span data-observatory-status="dome-state">🟡 UNKNOWN</span> | <span data-observatory-status="dome-detail">Shutter: —</span> |
| Montatura | <span data-observatory-status="mount-state">🟡 UNKNOWN</span> | <span data-observatory-status="mount-detail">parked: — · tracking: —</span> |
| Camera | <span data-observatory-status="camera-state">🟡 UNKNOWN</span> | <span data-observatory-status="camera-detail">cooler: — · temperatura: —</span> |
| Alimentazione | <span data-observatory-status="power-state">🟡 UNKNOWN</span> | <span data-observatory-status="power-detail">Sorgente Power verificata non ancora disponibile</span> |
| Rete | <span data-observatory-status="network-state">🟡 UNKNOWN</span> | <span data-observatory-status="network-detail">Telemetria Network N.I.N.A. non ancora disponibile</span><br><span data-observatory-status="network-link-detail">Active link: — · VPN: — · LTE failover: —</span> |

La riga **Rete** usa la telemetria passiva prodotta dal plug-in N.I.N.A. Digital StarGate. Lo stato `ONLINE` richiede evidence di route/gateway, raggiungibilità Internet e DNS; non deriva dalla sola presenza del link. `active_link`, `vpn` e `lte_failover` restano non valorizzati finché non esiste una sorgente management read-only separatamente approvata.

## Contratto e freshness

Il browser aggiorna la projection read-only ogni 15 secondi. Ogni segnale contiene `observed_at_utc`, `fresh_until_utc` e `quality`. Se `fresh_until_utc` è superato, la UI forza lo stato a `UNKNOWN`/`STALE` invece di mostrare l'ultimo valore come corrente.

Anche EAGLE Health applica la stessa regola fail-closed: una projection assente, malformata o scaduta non viene interpretata come stato sano. `UNKNOWN`, `STALE` e `POLICY_NOT_ACTIVATED` restano evidence esplicite.

`weather.state` descrive la disponibilità della telemetria meteo (`AVAILABLE` quando corrente); non deve essere interpretato come verdetto di sicurezza. L'osservazione Safety è esposta separatamente tramite `safety.observed_state` e `safety.authority`. Anche tale osservazione resta informativa: gli interlock fisici locali mantengono l'autorità.

Il relay hosted espone soltanto lettura pubblica della projection e ingest autenticato separato. Il token di ingest resta fuori dal browser. Il filesystem locale del container Cloud Run è considerato storage transitorio per il pilot: la persistenza durevole e il comportamento di recovery dopo sostituzione istanza devono essere chiusi prima del cutover production-grade.

La projection pubblicata non è una fonte primaria: il producer runtime è un adapter governato e deve preservare l'autorità degli interlock locali; il portale non eleva mai la telemetria a Safety Authority.

## Ultima sessione scientifica

La telemetria realtime è deliberatamente separata dalla storia scientifica. La scheda seguente legge esclusivamente la projection storica versionata `latest-observation.json`: **non** descrive lo stato corrente dell'osservatorio e non partecipa alla safety.

| Campo | Ultima osservazione versionata |
|---|---|
| Sessione | <span data-latest-scientific="session-id">—</span> |
| Target | <span data-latest-scientific="target">—</span> |
| Metadata | <span data-latest-scientific="metadata-state">—</span> |
| Integrazione | <span data-latest-scientific="integration">—</span> |
| Light completati | <span data-latest-scientific="frames">—</span> |
| RMS totale | <span data-latest-scientific="rms">—</span> |

Per la cronologia completa usare [Session Reports](../session-reports/) e [Scientific Platform](../scientific-platform/). Questi dati sono proiezioni storiche versionate e restano semanticamente separati dalla telemetria realtime mostrata sopra.
## Ripresa TVCC interna

Nella vista della cupola, **Interno** mostra la ripresa pubblica senza audio.
**Segui badge** la seleziona automaticamente quando il badge indica OPEN.
La ripresa è distinta dalla telemetria e non determina lo stato della cupola
o la Safety. Se il collegamento manca o scade, il video viene rimosso e il
portale segnala l'indisponibilità. [Riferimento tecnico](../developer/dome-camera-public-relay.md).

## Ambiente interno della cupola

Il riquadro cupola include **temperatura ambiente e umidità Pegasus**, etichettate **Interno cupola**. Sono misure interne, distinte dal meteo CloudWatcher. L’ora della misura è espressa in ora italiana; i valori non disponibili o più vecchi di 180 secondi sono rimossi. Si tratta di sola consultazione, senza comandi agli apparati. Vedi la [procedura tecnica Pegasus](../operations/allsky-pegasus-powerbox.md#dati-ambientali-interni-nel-portale-7-dicembre-2026).

## Anteprima AllSky e telemetria { #anteprima-allsky }

Un fotogramma recente mostra il cielo al momento dello scatto. Per sapere
se i dati sono aggiornati, controlla l'ora di rilevazione e la qualità
del segnale in [Meteo operativo](#meteo-operativo). Se compare `UNKNOWN`,
non usare l'immagine per dedurre lo stato della [cupola](#stato-sistemi-osservato).
