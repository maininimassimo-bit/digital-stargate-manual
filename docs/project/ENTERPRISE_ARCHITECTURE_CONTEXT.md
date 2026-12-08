# Digital StarGate Enterprise Architecture Context

## N.I.N.A. — autofocus e ASTAP/D80, 8 dicembre 2026

Analisi storica di 163 report e configurazione salvata nei profili C8 e Skywatcher Copy: modelli iperbolici pesati distinti, tempi AF per filtro e gain/offset espliciti ai valori camera esistenti. Lo storico Quattro è del TEST, non del Copy; collaudo autofocus sul cielo non eseguito. ASTAP 2026.11.29/D80 già collegato a C8/Copy/TEST, prove standalone su copie riuscite. Nessun azionamento o modifica alle sequenze; elaborazioni sospese e H/K esclusi. [Dossier, metodo, parametri e rollback](../operations/nina-autofocus-platesolver-2026-12-08.md). Rilascio documentale e gate attestati nella PR applicabile.


## Campo ultima osservazione senza Aladin — 30 ottobre2026

Ritaglio DSS2 da coordinate J2000 della projection,con endpointsecondario,boundedtimeout e statoesplicito. Immaginearchivio distinta da ripresadellasessione;missingcoordinates/failure non inventano centro. Dataset e no-opimmutati. [Contratto,limiti,test e rollback](HANDOVER_2026-10-30-LATEST-SKY-FALLBACK.md). RilascioattestatonellaPR.

## BKL-042 — correzione fonte oltre limite, 22 ottobre 2026

503 riprodotto: catalogo 1.035.349 byte oltre limite1MB. Fonte compatta automatica con stessi campi ammessi, budget verificato, retrieval v4 e diagnostica pubblica sanitizzata. Quota, modelli, identity e authority conservati; copertura RTU non attestata. [Diagnosi, contratto, test e rollback](HANDOVER_2026-10-22-BKL042-SOURCE-SIZE.md). Rilascio e revisioni runtime da attestare nella PR applicabile.

## Catalogo scientifico: pacchetti tecnici opzionali — 18 ottobre 2026

Owner approva vista iniziale con sole LIGHT avviate o completate, comprese acquisizioni fallite. Il filtro «Mostra pacchetti tecnici» aggiunge i record senza acquisizioni; KPI sulle sole sessioni con LIGHT, reset e refresh coerenti. Dataset, manifest, RAW e ricevute conservati; guard no-op invariato. [Contratto, verifica e rollback](HANDOVER_2026-10-18-CATALOG-SCIENTIFIC-VIEW.md). Gate e rilascio attestati nella PR applicabile.

## Catalogo e finestre scientifiche — rettifica 18 ottobre 2026

Log cumulativi attribuiti alla finestra del manifest, riconciliazione di27 registrazioni con RAW preservati, ultima acquisizione16–17 ottobre e consumer catalogo coerente con missingness e ricevute. [Metodo, limiti di finestra, ledger before/after e rollback](HANDOVER_2026-10-18-CATALOG-NIGHT-RECONCILIATION.md). Le cifre di precedenti handover sono storiche e sono sostituite dalla riconciliazione; roadmap e authority restano invariate. Esiti di review, CI e pubblicazione attestati nella PR.

## Riepilogo homepage — coerenza 16 ottobre 2026

Date roadmap, notte di acquisizione e aggiornamento projection distinte; conteggi separati di acquisizioni LIGHT e registrazioni, esclusione target segnaposto, refresh automatico ogni 60s e manuale. Nessuna riscrittura di sorgenti scientifiche o baseline roadmap. [Contratto, audit e verifiche](HANDOVER_2026-10-16-HOME-SNAPSHOT-CONSISTENCY.md); gate exact-head e pubblicazione attestati nella PR.

## Ultima osservazione scientifica — correzione 16 ottobre 2026

Pacchetti senza LIGHT: no-op sulla pubblicazione scientifica e latest observation preservata. Coordinate mancanti non diventano0°,0°; refresh visibile ogni60s e manuale. [Diagnosi, contratto, test e rollback](HANDOVER_2026-10-16-LATEST-SCIENTIFIC-COORDINATES.md). Nessuna modifica ai RAW, Safety o authority.

## Copertura temporale di guida — integrazione candidata 15 ottobre 2026

Metodo versionato da intervalli LIGHT N.I.N.A. e campioni PHD2 sul clock locale condiviso, con provenienza SHA-256 e missingness esplicita. Catalogo 1.5 con campo additivo e aggiornamento automatico dopo importazione; F4/F5 sperimentali, nessuna nuova authority. [Metodo, audit, limiti e rollback](HANDOVER_2026-10-15-GUIDING-TEMPORAL-INTEGRATION.md). Il risultato preliminare sulla presenza degli orari non è una misura pubblicabile senza i controlli di coerenza.

## BKL-051 — scadenza preventiva, 15 ottobre 2026

Candidato frontend controlla la sola scadenza dichiarata prima di HTTP e nuovo intento. Firma, identità e authority restano sul servizio; nessun token persistito, rinnovo automatico o reinvio di richieste incerte. Prova precedente interrotta dopo un completamento diagnostico e ripristinata integralmente; nessuna nuova attivazione. [Stato e limiti](BKL-051-OWNER-SESSION-EXPIRY-2026-10-15.md).



## Copertura temporale della guida — 15 ottobre 2026

Audit delle 24 sessioni:21 con evidence di guida e sentinel prudenziale zero,
3 senza evidence eleggibile. Corretto il consumer: il denominatore assente è
mostrato come copertura temporale non disponibile, conservando RMS e spiegazione.
Modello, score/confidence/coverage aggregata, digest e readiness invariati;
nessuna percentuale inventata dai campioni. [Audit, semantica e rollback](HANDOVER_2026-10-15-GUIDING-COVERAGE-PRESENTATION.md).


## Audit LIGHT e calibrazioni — 15 ottobre 2026

Su richiesta Owner, audit del catalogo completo (24 sessioni) per il falso
positivo TakeExposure/BIAS: una sola sessione interessata, 14–15 ottobre.
Parser corretto senza cambiare soglie; 58/58 LIGHT, zero non abbinati; stati
derivati VALIDATED_ANALYTICS. Altre 23 severity conservate; due sessioni senza
istruzioni tipizzate non sono dichiarate validate dall'audit. RAW e manifest
invariati. [Metodo, evidenza riproducibile, gate e rollback](HANDOVER_2026-10-15-LIGHT-CALIBRATION-AUDIT.md).


## BKL-051 — isolamento della persistenza di controllo, 15 ottobre 2026

Candidato compatibile: riferimento attendibile opzionale per il solo registro dei transitori, con guardie worker/root, CAS e backup invariati. Nessuna scelta dal portale, migrazione o nuovo endpoint. Permesso limitato all’oggetto esatto solo dopo consenso operativo; nessuna authority scientifica derivata. [Contratto e rollback](BKL-051-CONTROL-STATE-ISOLATION-2026-10-15.md).

## Importazione sessioni — recupero del 15 ottobre 2026

Correzione richiesta Owner: separazione calibrazione/LIGHT nell'analizzatore e
promozione del pacchetto su main corrente con merge limitato, SHA-256, retry
concorrenza e nessun force push. Analisi solo dopo promozione su main. Sessione
14–15 ottobre da recuperare dal ramo upload conservato; zero errori nella
riproduzione corretta, gate di rilascio e riscontro pubblico da attestare nella PR.
[Diagnosi, contratto, prove e rollback](HANDOVER_2026-10-15-SESSION-IMPORT-RECOVERY.md).


## BKL-051 — piano e scheda del caso, 15 ottobre 2026

Candidato locale entro i confini del piano scientifico: versioni ed eventi, dispatch esplicito senza replay, provenienza, contesti parziali, dossier e workspace passivo. Integrità tecnica e dichiarazioni locali restano distinte da autenticazione, validazione scientifica e authority di invio. Nessuna nuova infrastruttura o dipendenza strutturale. [Componenti, prove, gate residui e rollback](BKL-051-PLAN-CASE-WORKSPACE-2026-10-15.md).


## Planner: correzione delle tracce numeriche — 14 ottobre 2026

Su richiesta Owner, la policy advisory F9 1.3 distingue i residui fino a 1e-12 mm dalla pioggia positiva superiore a tale tolleranza. Il valore originale resta nella projection; cielo, tabella, semafori, fattori meteo e finestre usano la medesima normalizzazione. La ri-derivazione non rinnova gli orologi del forecast. Ore indeterminate, pioggia debole e altri vincoli restano bloccanti; nessuna modifica della Safety o di BKL-032. [Handover, evidenze e rollback](HANDOVER_2026-10-14-PLANNER-NUMERICAL-PRECIPITATION.md).

## Integrazione TVCC interna pubblica — 14 ottobre 2026

Richiesta Owner: ripresa interna pubblica, senza audio, tramite ponte privato RTSP e proiezione JPEG/MJPEG HTTPS. Vista Interno manuale o automatica con badge OPEN; freshness e rimozione del video indipendenti dalla telemetria. Nessun comando o Safety Authority. Configurazione autenticata esclusa dal repository. [Contratto e rollback](../developer/dome-camera-public-relay.md), [handover e limiti della verifica](HANDOVER_2026-10-14-PUBLIC-DOME-CAMERA.md). La ricevuta della PR deve attestare separatamente installazione e collaudo reale; nessun package scientifico viene promosso da questa integrazione.

## Aggiornamento del portale — 14 ottobre 2026

PR587, PR588 e PR589 integrate e verificate fino a Pages; ultimo merge `9ea5f2ca377eca2e48af1c081fc64c4e7bb5b582`. Catena sessione e Mission Control rileggono fonti correnti ogni minuto visibile e manualmente; asset/versioni sono associati con ID esatto, Transfer verifica il pacchetto documentale EAGLE, logo/header/favicon usano il PNG Owner comune. AP-013 espone il limite documentato 30 file/run e discovery/scheduler storici, senza attestazioni sui dispositivi attuali. Consultare [riferimento tecnico](../developer/session-lineage-and-mission-control.md) e [ricevute di rilascio](../releases/2026-10-14-session-lineage-and-brand.md).

Questo aggiornamento è limitato al portale; non sostituisce gli snapshot e le authority dei package scientifici sotto riportati e non chiude BKL-050 o i residui RAW/provenance/runtime.

## PixInsight — integrazione statistica candidata

Incremento autorizzato del ciclo adattivo: consenso separato per statistiche dei pixel, analisi locale dei master selezionati, evidence validata/binding immutabile e payload OpenAI senza hash o percorsi. PR #560 integrata, 14 workflow post-merge PASS, backend/worker aggiornati e flag abilitato; quota0 e gpt-6-luna conservati. Accesso browser non completato: nuova opzione autenticata e richiesta statistica reale non collaudate; nessuna chiamata API aggiuntiva o avvio nativo nel rilascio. Il planner conserva la ricetta V1: catalogo, analisi PSF/background, segmentazione e decisioni checkpoint multiple restano aperti. Quota0 attiva e P6/BKL-051 invariati. [Contratto e rollback](PIAI-ADAPTIVE-WORKFLOW-2026-10-11.md#collegamento-delle-misure-al-pianificatore).


## PixInsight — analisi adattiva in sviluppo, quota giornaliera rimossa

Owner approva l’11 ottobre analisi immagini/checkpoint e scelta workflow IA dal tipo LRGB/SHO/HOO/OSC indicato nel portale. PR558 rilasciata; quota0 attiva, revisione `dsg-pixinsight-pilot-quota0-20261011` al 100%, nessuna quota giornaliera. Il piano V1 conserva singolo invio/capacità16. Primo modulo diagnostico locale candidato: nove test e tre checkpoint M27 privati verificati read-only; non ancora collegato a planner/portale/esecutore. Catalogo, analisi scientifica/native export, segmentazione, decisioni multiple, accounting/recovery e OAT restano requisiti aperti. [Direzione, stato e acceptance](PIAI-ADAPTIVE-WORKFLOW-2026-10-11.md). Non promuove acceptance P6/BKL-051 o pubblicazione immagini.


## Estensione PixInsight autorizzata — 11 ottobre 2026

Owner autorizza analisi dei master, verifica dei checkpoint e scelta del workflow IA compatibile con il tipo LRGB/SHO/HOO/OSC selezionato nel portale. Sviluppo adattivo aperto, non attivato né validato scientificamente. Richiesta successiva: rimuovere la quota di una chiamata API al giorno. Candidato compatibile con `DSG_PIAI_OPENAI_DAILY_LIMIT=0`: nessuna quota giornaliera, idempotenza e capacità tecnica V1 conservate; default 1 per installazioni non aggiornate. Attivazione del nuovo valore subordinata al deploy del codice compatibile e verifica della revisione effettiva. [Contratto e limiti](PIAI-OPENAI-PLANNING-2026-10-10.md). P6, BKL-051 e pubblicazione scientifica invariati.


## Incremento autorizzato — pianificazione OpenAI, 10 ottobre 2026

Integrazione OpenAI autorizzata e rilasciata (PR #553/#555/#556). Collaudo reale M27 completato fino alla consegna privata: piano gpt-6-luna, conferma Owner esplicita, copie verificate, una esecuzione supervisionata PixInsight 1.9.5 build 1706, 29 operazioni e 15 checkpoint, originali invariati e pixel finiti/normalizzati. Una chiamata API (455 input / 769 output); nessuna chiamata aggiuntiva dal nativo. Presenza di clipping misurata privatamente, History a monte NOT_ESTABLISHED e modello ML caricato non attestato indipendentemente. Risultato privato visualizzato; nessuna accettazione scientifica o pubblicazione. Costo monetario non verificato; P6 Accepted e BKL-051 invariati. [Contratto, esito e runbook](PIAI-OPENAI-PLANNING-2026-10-10.md).

## Aggiornamento corrente — leggibilità dossier preliminare

Dossier preliminare privato con note e percorsi lunghi a capo, viewport e struttura main; due regressioni permanenti. Candidato byte-identico verificato manualmente su schermate Owner, con viewport/zoom non attestati e senza audit completo di accessibilità. Gate del rilascio esatto nella PR e ricevute. BKL-051 OPEN / NOT_VALIDATED, residui S1–S5 interi; nessun nuovo nativo/cloud/invio/spesa. Rapporti storici immutabili; P6/F4/F5/BKL-050/Safety/C→F invariati. [Dossier](BKL-051-S4-DRAFT-READABILITY-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-DRAFT-READABILITY.md).

## Snapshot precedente — prima della leggibilità del dossier

## Aggiornamento corrente — accessibilità rapporto locale

Correzione candidata del renderer del rapporto locale: regioni scorrevoli nominate e raggiungibili da tastiera, caption/focus e identificativi lunghi a capo. Quattro test aggiuntivi; gate exact-head, ARB poi RQ e post-merge nelle ricevute del presente incremento. Il candidato privato precedente aveva 12 test PASS e verifica browser circoscritta, non acceptance S5. JSON, sigillo, unità, coda e authority invariati; rapporti storici conservati. BKL-051 OPEN / NOT_VALIDATED, tutti i residui S1–S5 e reporting interi; cloud isolato concluso/spento, nessun nuovo nativo/cloud/invio/fotografia. P6/F4/F5/BKL-050/Safety/C→F invariati. [Dossier](BKL-051-S4-LOCAL-REPORT-ACCESSIBILITY-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-LOCAL-REPORT-ACCESSIBILITY.md).

## Snapshot precedente — prima della correzione del rapporto

## Aggiornamento corrente — preparazione concorrenza isolata

Owner approva la preparazione dell’ambiente isolato a due esecutori, distinta da una nuova attivazione cloud. Controller offline con due HTTPServer indipendenti, handler/coda di produzione invariati e storage MemoryStore sintetico comune; rendezvous dopo lettura della stessa generazione, due conflitti CAS sintetici, quattro commit e sei copie di backup verificate. Sei test dedicati PASS; credenziali e Google Owner sintetici, nessun HTTP412 provider attestato. L’immagine/gateway cloud, autenticazione Google, trasporto GCS e controller live restano da implementare e revisionare prima di chiedere attivazione. PR542 correttiva completata sul merge 765dee4e8e3f73e0817f0853ca260ba34ac84a35, 15 workflow post-merge e sette risorse verificate; PR540 resta storicamente non conforme, nessuna sanatoria. BKL-051 OPEN / NOT_VALIDATED: S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata; IRSA21929/21930 risposte tecniche non attestate nell’ultima verifica conservata. Restano calibrazione/rumore/covarianze, astrometria/timing, pipeline/rapporto completi, recuperi ciechi/falsi positivi, moving objects/tracklet, integrazione autenticata di revisioni/formati provider/trasporto/esiti e policy quantitativa Owner. P6 Accepted nei limiti; F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva. Nessuna nuova sessione cloud, credenziale, fotografia, soglia scientifica, invio astronomico o prova nativa; Safety e collegamento C→F invariati. [Handover corrente](HANDOVER_2026-10-09-BKL051-ISOLATED-CONCURRENCY.md).

## Snapshot precedente — prima della preparazione isolata

## Aggiornamento corrente — riconciliazione gate registro

PR540 è MERGED sul commit `93be5531da5243c79c3f3f03f9762095700a6f45`, ma il gate pre-merge behind-main è fallito dopo avanzamento PR541 e il comando di merge è stato eseguito erroneamente. Questa non conformità storica non è sanata retroattivamente. Il rilascio del registro resta INCOMPLETE in attesa del presente incremento correttivo, CI esatta, nuove ARB poi RQ sull’albero corrente e gate pre/post-merge validi. Il delta concorrente di sei file Allsky/SEO/nav/template è stato letto integralmente: nessuna sovrapposizione con i sorgenti del registro, preservati senza modifica. BKL-051 OPEN / NOT_VALIDATED; nessuna accettazione scientifica o authority. Tutti i residui scientifici, servizio/Owner/reporting/S4/S5 e i limiti precedenti restano interi; nessuna nuova sessione cloud, credenziale, soglia, fotografia o prova nativa. P6 Accepted nei limiti, F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; Safety e C→F invariati. [Dossier corrente](BKL-051-S1-LEDGER-RELEASE-RECONCILIATION-2026-10-09.md).

## Snapshot precedente — prima della riconciliazione

## Aggiornamento corrente — cronologia delle revisioni, 9 ottobre 2026

BKL-051 OPEN / NOT_VALIDATED; P6 Accepted nei limiti. PR539 TNS/VSX rilasciata sul merge `3c4ab0a0aee8cc86f41c6223261fff040719a522`, ARB poi RQ sul commit esatto, 15 workflow post-merge e sette risorse pubblicate verificati. Nuovo registro locale delle revisioni private CBAT/MPC/TNS/VSX: snapshot verificata, digest indipendenti di ancora/testa, eventi create-only e revoca conservativa. Venti test sintetici del prototipo PASS; gate del nuovo incremento pending. Identità e UTC degli attori soltanto dichiarati; nessuna autenticazione Owner, accettazione scientifica, authority o invio. Tutta la pipeline scientifica/rapporto/servizio, rumore/calibrazione e covarianze, astrometria/timing, recuperi ciechi/falsi positivi, moving objects/tracklet, integrazione autenticata/policy/formati provider/trasporto/esiti/accessibilità/S5 restano aperti. S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata. IRSA21929/21930 sole prese in carico nell’ultima ricerca conservata, nessuna risposta tecnica o reinvio. Refunc ZTF diagnostico; prove native concluse non ripetute, evento noto non cieco, Gaia TOP100 incompleto e tempi condizionali. Nessuna nuova sessione cloud, credenziale, soglia o fotografia. F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; Safety e C→F invariati. [Dossier](BKL-051-S1-PREVIEW-REVIEW-LEDGER-2026-10-09.md). [Handover corrente](HANDOVER_2026-10-09-BKL051-PREVIEW-REVIEW-LEDGER.md).

## Snapshot precedente — prima del registro delle revisioni

## Aggiornamento corrente — schede TNS/VSX, 9 ottobre 2026

BKL-051 OPEN / NOT_VALIDATED; P6 Accepted nei limiti. PR #536 conclusa sul merge `3f9c93d5e142a0f01c5676a7477dc7ad46519712`, ARB poi RQ AI-assistite, 15 workflow post-merge e sette risorse pubblicate verificati. Nuove schede private TNS/VSX API/CLI, 19 test sintetici iniziali PASS, precisione/unknown e provenienza conservate, nessun payload provider/invio/authority. TNS aperture dirette HTTP403 e soli estratti ufficiali indicizzati: schema/identificatori correnti non attestati; VSX guida consultata, nessun modulo automatizzato. Gate nuovo package pending. Refunc ZTF diagnostico, input storico/rumore interno/covarianze e calibrazione completa non attestati; IRSASD-21929/21930 sole prese in carico nell’ultima ricerca conservata, nessuna risposta tecnica o reinvio. Prove native concluse non ripetute, evento noto non cieco, Gaia TOP100 incompleto e tempi condizionali. S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata; tutti i requisiti di pipeline/rapporto/servizio, validazione cieca, calibrazione/astrometria/timing/covarianze, moving objects/tracklet, reporting/ledger/revoca/esiti, policy Owner/accessibilità/S5 restano aperti. Cloud/build/OAT/probe precedenti conclusi; nessuna nuova sessione/credenziale/soglia/fotografia. F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; Safety e C→F invariati. [Dossier](BKL-051-S1-TNS-VSX-REVIEW-2026-10-09.md). [Handover corrente](HANDOVER_2026-10-09-BKL051-TNS-VSX-REVIEW.md).

## Snapshot precedente — prima delle schede TNS/VSX

## Aggiornamento corrente — anteprima CBAT e refunc ZTF, 9 ottobre 2026

BKL-051 OPEN / NOT_VALIDATED; P6 Accepted nei limiti. PR #534 conclusa sul merge `719b455b9bb2b45d55ed7998c127a55b3bba951a`, ARB poi RQ AI-assistite e 15 workflow post-merge/sette risorse Pages verificati. Nuova anteprima CBAT locale ASCII per possibile nova galattica dichiarata: 15 test sintetici, precisione/unknown e byte-boundary conservati, controlli di catalogo non attestati; nessun invio o provider acceptance. Nuovo refunc ZTF completo acquisito e griglia confrontata con il riferimento pubblico, copertura locale diagnosticamente finita; input esatto, rumore interno/covarianze e calibrazione completa non attestati. IRSASD-21929 e IRSASD-21930 sole prese in carico, nessuna risposta tecnica attestata o reinvio. Prove native concluse non ripetute, evento noto non cieco, Gaia TOP100 incompleto e timing condizionale. Gate del nuovo package pendenti. S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata; restano pipeline/rapporto scientifico/servizio completi, PSF con errore verificato, calibrazione/astrometria/tempi/covarianze, recuperi/falsi positivi ciechi, moving objects/tracklet, reporting/authority/receipts, policy Owner/accessibilità/S5. Cloud/build/OAT precedenti conclusi; nessuna nuova sessione, credenziale, soglia o fotografia. F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; Safety e C→F invariati. [Dossier](BKL-051-S1-CBAT-NOVA-PREVIEW-2026-10-09.md). [Handover corrente](HANDOVER_2026-10-09-BKL051-CBAT-NOVA.md).

## Snapshot precedente — prima dell’anteprima CBAT

## Aggiornamento corrente — anteprima ADES e rumore ZTF, 9 ottobre 2026

BKL-051 OPEN / NOT_VALIDATED; P6 Accepted nei limiti. PR #530 conclusa e verificata sul merge `39d6e39977caaae2a68b56f493ec172417e6da4b`. Nuova anteprima ADES locale per oggetti numerati CCD/CMO/Gaia3: 13 test sintetici e XSD ufficiale fissato, due positivi/tre negativi; dichiarazioni non attestate, unknown preservati, nessun invio astronomico o attivazione. Riferimento ZTF completo verificato e checksum storico coincidente; input effettivo della sottrazione e budget completo del rumore ancora non attestati. Una nuova comunicazione IRSA rumore/provenienza autorizzata e inviata, distinta da IRSASD-21929; risposta tecnica non attestata. Gaia TOP100 incompleto e tempi ancora condizionali. Gate di consegna nuovo package pendenti. S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata. Restano pipeline/misure native, calibrazione/astrometria/covarianze/tempi, recuperi/falsi positivi ciechi, moving objects/tracklet, reporting completo, servizio, policy Owner/accessibilità/S5. Build/OAT/probe cloud precedenti conclusi; nessuna nuova credenziale, soglia, fotografia o sessione. F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; Safety e C→F invariati. [Dossier](BKL-051-S1-MPC-ADES-PREVIEW-2026-10-09.md). [Handover corrente](HANDOVER_2026-10-09-BKL051-MPC-ADES.md).

## Snapshot precedente — prima dell’anteprima ADES

## Stato corrente — 9 ottobre 2026

P6 resta Accepted nei limiti del dossier. BKL-051 resta aperta. PR #521 riconcilia build e preparazione OAT sul merge `94f0b7aeb034499208d640de4c0e63f2a3a51ae8`: ARB poi RQ APPROVED zero finding, 16 check exact-head SUCCESS; post-merge e Pages attestati nella ricevuta privata di rilascio. Build autorizzata R2 SUCCESS con 155/155 prove offline e digest verificato; runtime P6 invariato, attivazione/OAT specifica ancora da autorizzare. Dossier locale #520 solo DRAFT, caller #519 e recovery #518 rilasciati. Dataset pubblico Atami: diagnostica nativa V3 completata ma INVALIDA per offset della maschera FITS; confronto di tutti i pixel prova +32768. Segnale importato invariato, nessuna misura o scoperta accettata. V4 ha un errore di destinazione conservato e nessuna esecuzione/fermata attestata entro il limite; genitore salvato e verificato su 49 file. Nessun nuovo lancio prima della verifica reale di processo/provenienza; V5 soltanto preparato, non autorizzato al lancio. Originali, History, checkpoint e tentativi conservati. Restano OAT PC/cloud, workflow scientifico, covarianze, calibrazione, blind validation, policy, moving objects e adattatori produttivi. S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata. Nessun invio o pubblicazione fotografie; nessuna nuova elaborazione P6. F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; S10/Safety e C→F junction invariati. [Handover corrente](HANDOVER_2026-10-09-BKL051-NATIVE-DIAGNOSTICS.md).

## Aggiornamento corrente — 7 ottobre 2026

P6 accettata operativamente dall’Owner il 7 ottobre 2026 con tutti i limiti del dossier, dopo collaudi reali e HOO completato. [Chiusura](BKL-049-EXT-PIAI-P6-CLOSURE-2026-10-07.md); [handover corrente](HANDOVER_2026-10-07-P6-CLOSURE.md). BKL-051 è il prossimo package approvato, preparazione S1; sviluppo subordinato alla consegna P6 verificata nella PR #499. Nessun modulo implementato o runtime attivato. F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; S10 e Safety invariati. Le sezioni precedenti sono snapshot storici, superati soltanto nei perimetri della chiusura accettata.


> Stato corrente al 7 ottobre 2026: [handover P6/BKL-051](HANDOVER_2026-10-07-P6-CLOSURE.md) e [baseline](CURRENT_TECHNICAL_BASELINE_2026-10-07.md). Le sezioni precedenti conservano gli snapshot e i limiti delle prove; le note di candidato o consegna pendente sono superate soltanto nei perimetri del riepilogo corrente.

| Campo | Valore |
|---|---|
| Identificativo | DSG-CTX-001 |
| Versione | 4.15 |
| Stato | Active context baseline |
| Data baseline | 07/10/2026 |
| Repository | `maininimassimo-bit/digital-stargate-manual` |
| Branch autorevole | `main` |
| Root bootstrap | `AI_BOOTSTRAP.md` |
| Continuity handover | `docs/project/HANDOVER_2026-10-07-P6-CLOSURE.md` |
| Technical baseline | `docs/project/CURRENT_TECHNICAL_BASELINE_2026-10-07.md` |
| Current governed package | P6 Accepted con limiti; BKL-051 S1 preparation after verified P6 delivery; BKL-043 F4 lifecycle pending; S10 UNAVAILABLE |
| Owner | Massimo Mainini |

## 1. Scopo e gerarchia

Questo documento fornisce il contesto enterprise corrente. Il repository GitHub è source of truth; bootstrap, current handover, current baseline, Knowledge Map, backlog e canonical roadmap prevalgono sugli snapshot storici.

## 2. Authority e projection

- `BACKLOG.md`: stato, priorità e dipendenze;
- `.github/roadmap/roadmap-source.json`: roadmap funzionale canonica;
- `docs/data/roadmap.json`: projection generata;
- Architecture Package/ADR: decisioni e boundary;
- closure/review/workflow/evidence: supporto delle acceptance claim;
- portal dataset/read model: projection ricostruibili.

Nessuna projection può promuoversi a authority.

## 3. Boundary enterprise

Presentation, Application, Domain, Infrastructure, Persistence, Messaging ed External Systems restano distinti. Domain non dipende da framework, persistence o infrastructure. Citation, Provenance, source authority, semantic type, lifecycle e confidence devono attraversare i consumer governati.

## 4. Safety Authority

La Safety Authority fisica/locale e gli interlock restano indipendenti. Portale, telemetry, replay, analytics, comparison, quality score e AI non possono comandare apparati, autorizzare remediation o inferire uno stato Safety corrente da evidence storica.

## 5. Accepted intelligence and scientific foundation

Sono accettati, fra gli altri:

- BKL-015 — Knowledge Graph machine-readable foundation;
- BKL-044 — Knowledge Graph / AI Evidence Contract;
- BKL-035 — Target Knowledge Base;
- BKL-040 — Night Timeline / Observatory Replay;
- BKL-038 — Anomaly & Trend Center;
- BKL-039 — Equipment Performance Registry;
- BKL-045 — PixInsight Workflow Provenance Plugin;
- BKL-037 — Session Comparison & Benchmarking;
- BKL-041 — Scientific Data Quality Score;
- BKL-046 — AI Post-Processing Assistant, deterministic read-only closure.

BKL-037 rimane read-only/descriptive-only; unità non dimostrate, missing evidence e processing history PixInsight incompleta restano fail-closed.

## 6. Current package — BKL-043 pre-pilot governance

BKL-031 è **CLOSED / ACCEPTED / POST-MERGE VERIFIED** tramite PR #301 e merge `4a509d574a004fe7fb72bc6c678c9e7f71fe821f`. F3–F9 hanno chiuso il planner repeatable read-only: MeteoHub governato, astronomia della notte, suitability esplicita setup-target, ranking esplicabile e verifica della pagina pubblica di Manciano.

AP-008 è chiuso per l'integrazione bounded read-only: il portale consuma Observatory Status ed EAGLE Health live e il command path resta assente. La closure non trasferisce authority e non abilita broker, remediation o device command. BKL-032 resta responsabile di Session Readiness / Go-No-Go; gli interlock fisici locali restano Safety Authority.

BKL-036-F1/F2/F3/F4 e BKL-036-F5 restano chiusi nei rispettivi perimetri accettati. BKL-042 è CLOSED / ACCEPTED per retrieval advisory bounded read-only con limiti OAT espliciti.

BKL-043 è il package corrente. F1 source/population discovery e F2 two-plane logical architecture sono completati; F3 è repository-only con test offline riusciti. F4 è una decision draft: scope a due piani e target `EAGLE30154` sono selezionati, GitHub è un witness-provider candidate e Leonardo Di Egidio è nominato reviewer indipendente. Tutti gli altri campi runtime e le review restano obbligatori; nessun collector, live source, startup, polling, persistence, transport, deployment o authority change è autorizzato.

## 7. Roadmap

`... -> BKL-037 CLOSED -> BKL-041 CLOSED -> BKL-046 CLOSED -> BKL-031 CLOSED / ACCEPTED -> BKL-032 CLOSED / ACCEPTED -> AP-008 bounded read-only CLOSED -> BKL-036 CLOSED -> BKL-033 CLOSED -> BKL-034 CLOSED -> BKL-042 CLOSED / ACCEPTED -> BKL-043 CURRENT -> BKL-049 PLANNED -> BKL-050 PLANNED`.

AMP-002 resta planning authority per AP-007–AP-015, non live status register.

## 8. Technical debt and decisions

TD-012 resta Accepted e non viene retrofittato. Le deroghe una tantum storiche restano consumate/scadute; `W-DSG-AEM-RULESET-001` governa i merge sostitutivi correnti. ADR-009 è Accepted. Nessun runtime provider o adapter è accettato; `ARB-204-MI02` resta un gate obbligatorio.

## 9. Delivery

Ogni incremento richiede exact-head CI, review applicabili, merge protetto e post-merge verification. Nessuna acceptance deriva dalla sola presenza di documentazione.

## 10. Runtime impact

La repository authority F3-A2-D5 è APPROVED/AVAILABLE per caller autorizzati, ma il runtime S09 resta `UNAVAILABLE_CURRENT`. Nessuna azione PC/EAGLE è richiesta e nessun command, readiness/go-no-go o Safety Authority è introdotto.

## 11. Registro revisioni

| Versione | Data | Descrizione |
|---|---|---|
| 1.0 | 04/08/2026 | Prima baseline enterprise |
| 2.0 | 08/09/2026 | Foundation BKL-040 e BKL-038 current |
| 2.1 | 10/09/2026 | Riallineamento a BKL-037 CLOSED/ACCEPTED e BKL-041 current |
| 2.2 | 11/09/2026 | Riallineamento a BKL-041 CLOSED/ACCEPTED e BKL-046 current |
| 2.3 | 11/09/2026 | BKL-046 F1 accepted e F2 current |
| 2.4 | 11/09/2026 | BKL-046 F2 accepted e F3 current |
| 2.5 | 11/09/2026 | BKL-046 F3 accepted e F4 current |
| 2.6 | 12/09/2026 | BKL-046 F4 accepted/post-merge verified e F5 design current |
| 2.7 | 13/09/2026 | BKL-046 closed/accepted/post-merge verified e BKL-031 F1 current |
| 2.8 | 14/09/2026 | BKL-031 F1 accepted/post-merge verified; F2 current handoff only |

| 2.9 | 14/09/2026 | BKL-031 F2 accepted/post-merge verified; successor decision pending |

| 3.0 | 14/09/2026 | BKL-031 F3 promoted as current handoff only |

| 3.1 | 14/09/2026 | BKL-031 F3 Solution Architecture review candidate |


| 3.2 | 14/09/2026 | BKL-031 F3 Solution Architecture AI-assisted ARB/RQ complete; merge decision pending |


| 3.3 | 14/09/2026 | BKL-031 F3 Solution Architecture accepted with conditions; implementation decision pending |
| 3.4 | 15/09/2026 | PR #192 closure integrated; F3-A1 Site Authority Contract review candidate current |
| 3.5 | 15/09/2026 | PR #193 F3-A1 merged/post-merge verified; Acceptance Reconciliation current |
| 3.6 | 15/09/2026 | PR #194 F3-A1 reconciliation merged/post-merge verified; F3-A2 handoff current |

| 3.7 | 15/09/2026 | PR #209 D5 accepted/post-merge verified; repository authority AVAILABLE, runtime S09 unavailable; successor selection current |

| 3.8 | 15/09/2026 | PR #210 D5 reconciliation accepted; F3-A3 Method ADR and validation-spike handoff current; no provider/runtime selection |
| 3.9 | 15/09/2026 | PR #211 handoff integrated; F3-A3 Solution Architecture, proposed ADR-010 and validation-spike plan review candidate |

## 12. F3-A3 enterprise boundary

F3-A3 remains a governed validation package. Owner decisions F3-OD04–F3-OD10 and ARB-213-MI01 repository evidence are complete. The bootstrap is applied, its state is remote and ARB-213-MI02 is satisfied by permanent-backend and post-promotion evidence. Exact dependency/IERS artifacts were acquired ephemerally with hash verification; two isolated no-cache builds produced the same unpublished linux/amd64 image config ID, and network-disabled preflight passed. Image push, artifact upload and platform plan/apply remain absent. ADR-010 remains Proposed, the scientific campaign is not executed and S10 remains `UNAVAILABLE`; Safety Authority and EAGLE operations are unchanged.


## 13. F3-A3 decision-preparation boundary

The approved F3-A3 decisions fix the candidate roles, exact local SPK identity, scientific thresholds, privacy boundary, host profile and bounded request values without changing enterprise intent. Implementation and acceptance remain gated by the immutable method profile and authorized scientific evidence. Domain remains provider-neutral; S10 remains `UNAVAILABLE`; Safety Authority and observatory operations are unchanged.


## 14. F3-A3 immutable method-profile boundary

`BKL-031-F3-A3-METHOD-PROFILE-001` is repository evidence for the approved method profile at SHA-256 `e69f60e5ed7f71cd982437f6ca3556b732d6ae9a46718995134aa64a7b7f67ca`. `BKL-031-F3-A3-CONTAINER-MANIFEST-001` fixes the future base, dependencies and IERS identity at static-source level. They are verified fail-closed before future calculation. They do not provide acquired artifacts, a built image, platform plan/apply, scientific evidence, runtime S10 or Safety Authority.

## 15. F3-A3 bootstrap-state boundary

The authorized bootstrap established only the isolated F3-A3 service identities, main-ref WIF trust and protected state/data/evidence buckets. Bootstrap state is remote and versioned. PR #219 promoted the permanent backend and corrected the migration serial acceptance rule after fail-closed incident `ARB-213-MI02-I01`; post-promotion lineage/content, recovery candidate, locking and zero drift were verified. No platform resource, scientific artifact, protected site datum, runtime S10 or Safety Authority is introduced.


## 30/09/2026 — BKL-049 F0 in parallelo

BKL-043 resta corrente e aperta. L’Owner autorizza BKL-049 F0 limitatamente a ricerca SDK/licenze e fattibilità non invasiva, su branch dedicato. [Dossier e gate aperti](../architecture/assessments/BKL-049-F0-SDK-Licensing-Feasibility-Dossier.md). Nessuna closure F0, promozione F1 o estensione di autorità runtime.


## 30/09/2026 — BKL-049 scope aggiornato: archivio parziale e gallery

La successiva decisione esplicita dell’Owner sostituisce il requisito di cattura automatica integrale: archiviare le history disponibili, accettando lacune visibili, **con collegamento obbligatorio alla corretta immagine/versione nella gallery**. Nessuna associazione per supposizione. Il [piano aggiornato](../architecture/assessments/BKL-049-PixInsight-Native-Workflow-Capture-Module-Plan.md) prevale sulle descrizioni native precedenti. Baseline attuale dichiarata: PixInsight 1.9.5 build 1706; SYN-01/SYN-02 autorizzati separatamente hanno fornito evidenze circoscritte. F0 resta aperta per review del nuovo scope; F1 non promossa, BKL-043 corrente e autorità scientifiche invariate.


## 2026-09-30 — BKL-049 F0 accepted after review and delivery

La [riconciliazione F0](BKL-049-F0-ACCEPTANCE-2026-09-30.md) registra PR #445, merge `fc281eb80342c746303c58c2d2a8f61d134a5f5b`, review ARB/RQ e 17/17 workflow post-merge SUCCESS con Pages verificato. F0 è accettata nel perimetro archivio parziale con collegamento obbligatorio immagine/versione–workflow. Questa decisione successiva supera gli stati F0 OPEN precedenti; F1 è pronta per progettazione dettagliata, non ancora accettata. BKL-049 resta aperta e BKL-043 corrente. Nessuna funzionalità gallery reale, codice di produzione o autorità runtime viene dichiarata completata.

## Riconciliazione corrente — 2026-10-05

Le sezioni datate precedenti conservano l’evidenza storica. Il [nuovo handover](HANDOVER_2026-10-06-BKL049-M31.md) e la [baseline corrente](CURRENT_TECHNICAL_BASELINE_2026-10-06.md) prevalgono per lo stato: BKL-043 F4 lifecycle pendente; BKL-049 archivio chiuso, procedura foto/workflow e importer 1.2 consegnati; ultima M27 pubblicata con 80 processi e 16 associazioni dichiarate. Il [pilota locale BKL-049-EXT-PIAI](../architecture/assessments/BKL-049-EXT-PIAI-Local-Pilot.md) aggiunge elaborazione file su copie del PC Owner. Worker remoto, modello API e pubblicazione automatica non sono implementati. Safety Authority e dispositivi restano invariati.

Versione 4.4 — 05/10/2026: riconciliazione BKL-049/M27 e nuova estensione locale.

Aggiornamento P2 al 5 ottobre: coordinatore/esecutore locale su copie, ricetta lineare fissa, prenotazione per root e handle esclusivo Windows verificato; cinque processi/checkpoint nativi, originali invariati, pre-cancel e replay rifiutato. P3 non lineare e connessione remota restano successivi. [Evidenza](evidence/BKL-049-PIAI-P2-2026-10-05.json).

### 2026-10-05 — P3 local nonlinear boundary

P2 delivered via PR #480 with exact-head CI, separated sequential reviews and post-merge verification. P3 adds a fixed M27 nonlinear recipe, native processing on locked copies, runtime mask/stars relations and streaming final pixel checks. Technical/visual evidence and delivery remain to be reconciled before release. The preset is not a universal or photometric recipe; production provider, remote transport, portal and scientific acceptance remain separate.

P3 native technical/visual trial completed; [minimized evidence](evidence/BKL-049-PIAI-P3-2026-10-05.json): 29 actions, 15 checkpoints, finite normalized final pixels, unchanged originals, native cancel/selection/replay rejection and full-field/100% comparison. Prior published M27 retains stronger internal contrast; Owner acceptance remains required. Available History: 13 views, 47 steps, 82 instances, imported as data without promoting completeness/execution classifications. Exact-head CI/review and post-merge delivery are tracked on the PR; no remote/provider/portal activation.

Consegna P3 completata: PR #481, head `ce819ea192a30522f2c168631a0c1b05f77adfd9`, merge `342a169dbc87433da971f1660a239e6dc5a6b343`; 17 controlli exact-head e 16 workflow post-merge SUCCESS, ARB/RQ AI-assistite separate e sequenziali senza finding finali, Pages effettive verificate. Supera le indicazioni storiche di consegna P3 ancora pendente; acceptance scientifica Owner aperta.

## Snapshot precedente — P4 candidato prima dell’approvazione

L’Owner sceglie `SESSION_ASSISTED`: assistente di questa sessione, zero nuove chiamate API IA a pagamento. Implementati coda privata con CAS/backup, identità persistente senza scadenza o riassegnazione offline, autenticazione distinta Google Owner/credenziale worker e adapter PC HTTPS in uscita con allowlist locale. Preparazione una sola volta, retry di messaggi identici, cancellazione P2, raccolta solo dopo conferma di arresto nativo, recupero conservativo. Nessun avvio automatico PixInsight o modello cloud autonomo.

[Pacchetto operativo e proposta concreta](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/main/infrastructure/pixinsight-pilot): servizio Cloud Run separato, identità/registry e due bucket privati per soli stati, min=0/max=1, 1 CPU/512 MiB. Nuova infrastruttura potenzialmente a pagamento e credenziale dedicata richiedono approvazione prima di creazione/attivazione. Nessuna risorsa o credenziale creata, nessun OAT cloud/Google/TLS nativo dichiarato. Test persistenti sintetici e HTTP loopback reali restano distinti da runtime operativo. P4 resta aperta per attivazione; P5/P6 e acceptance Owner restano successivi. Archivio/M27 pubblicata e autorità dispositivi/Safety invariati.

## Aggiornamento corrente — P4 cloud autorizzato e attivato

L’Owner ha approvato le risorse e la credenziale dedicate il 5 ottobre. PR #482 consegnata: head `875cc375a130268b4be98b28ad11a7c8c11e4552`, merge `e000a3b96c980c22d47967e26fb5e79633c3d249`; 16 CI exact-head e 16 workflow post-merge SUCCESS, ARB/RQ AI-assistite separate e sequenziali senza finding finali, Pages effettive verificate.

Il nuovo servizio Cloud Run è attivo su immagine verificata per digest, con identità/registry e due bucket privati versionati separati. Credenziale PC generata e protetta con Windows User DPAPI, solo digest al server. Collegamento PC HTTPS reale e dieci controlli HTTP PASS; nessuna nuova API IA, porta PC in ingresso, esecuzione nativa automatica o pubblicazione. La [ricevuta di attivazione](evidence/BKL-049-PIAI-P4-ACTIVATION-2026-10-05.json) e il [runbook](PIAI-P4-CLOUD-ACTIVATION-2026-10-05.md) distinguono prove reali e gate ancora aperti.

Autenticazione Google Owner reale PASS sulla pagina diagnostica: creazione sintetica, ripetizione idempotente, annullamento e lettura CANCELLED/NONE. Google valido non-Owner negato e stale-create CAS reale negato senza mutazione. Riavvio del servizio sullo stesso digest e perdita deliberata dell’ack PREPARING dopo commit remoto: stessa richiesta recuperata, una preparazione; ciclo ripetuto con otto file identici.

Trasporto nativo sul PC verificato con due fixture amministrative isolate: pre-cancel con zero processi/output; M27 non lineare COMPLETED con 29 azioni, 15 checkpoint e 29 istanze workflow, originali invariati, finale Float32 RGB 4634×2808 e tutti i pixel finiti in [0,1]. Clipping misurato, non certificato assente. Raccolta dopo arresto PixInsight, prenotazioni chiuse e report remoto verificato. Questa prova usa Broker/BackedUpStore tramite CLI Owner amministrativa: non attesta ancora la creazione di un job scientifico dal comando HTTP/UI Owner. La prova HTTP Owner separata è sintetica; executionEvidence resta WORKER_REPORTED_NOT_ATTESTED, publication=NONE.

P4 ha ora una prova tecnica nativa circoscritta; CAS GCS concorrente reale PASS tramite CLI Owner amministrativa: due scritture degli stessi bytes di coda terminale, una accettata e una rifiutata per generazione obsoleta, backup verificato e stato logico invariato. Concorrenza sulle route Owner HTTP soltanto sintetica; acceptance operativa più ampia resta aperta. P5 comando scientifico/sessioni/preview/provenance, P6 e acceptance scientifica Owner sono successivi. SESSION_ASSISTED, zero nuove chiamate API IA; M27 pubblicata e autorità dispositivi/Safety invariate. Evidenza privata conservata; ricevuta pubblica minimizzata e runbook collegati sopra. CI/review/merge e Pages di questa riconciliazione sono da verificare sulla PR di consegna.

Osservazione reale dopo oltre 120 secondi senza contatto: OFFLINE diagnostico, stesso job/root ancora RUNNING, nessuna scadenza o riassegnazione osservata. Non è una prova di crash recovery del desktop.

Derivati locali TIFF RGB16/JPEG sRGB verificati; soluzione astrometrica conservata e checkpoint invariato dopo export. History disponibile: 13 viste, 47 passi, 82 istanze, 429679 byte; importer 1.2 PARSED_SUBSET. La History conservata non prova completezza a monte: executionEvidence=NOT_ESTABLISHED e workflowCompleteness=UNAVAILABLE del file importato restano invariati. Journal e correlazioni runtime delle 29 azioni conservati separatamente. Campo intero/dettaglio coerenti con la ricetta P3; nessuna superiorità scientifica o sostituzione pubblica dichiarata.


## Aggiornamento P5 — portale scientifico privato (2026-10-05)

Implementato il candidato P5: pagina Owner, selezione di master M27 registrati, sessioni/catalogo e versione di riferimento esatti; job con contesto immutabile e verifica sul PC prima delle copie; stato/cancel espliciti, preview privata, workflow delle 29 azioni, correlazioni runtime e revisione Owner vincolata alla ricevuta. Originale e journal completo restano sul PC. Le identità IMG/VER/WF del pilota sono private e distinte dall’archivio di pubblicazione; nessun caricamento o pubblicazione automatica. SESSION_ASSISTED senza nuove API IA; classificazioni WORKER_REPORTED_NOT_ATTESTED, OWNER_DECLARED e History a monte NOT_ESTABLISHED preservate. Release/deployment consegnati tramite #485; la prova scientifica reale HTTP/UI → PixInsight → consegna/revisione resta un gate P5 aperto, non sostituito dai test. P6 e acceptance scientifica Owner restano successivi. [Procedura P5](PIAI-P5-PORTAL-2026-10-05.md).

## Rilascio P5 del 5 ottobre — prova scientifica Owner ancora aperta

PR #485 integrata nel commit `f1a4650dfb8da54c498b763752fd4d5d2b8877ad`: 20/20 check sullo head revisionato, ARB e RQ AI-assistite sequenziali PASS con zero finding residui; 22/22 check post-merge e deployment Pages effettivo SUCCESS. Cloud Build del codice revisionato PASS con 77 test; digest `sha256:b6d14fa1934076f16f0c44721fdc2852dd5e49f68bd21bf3cae0cf54b38e1ee0`, revisione `dsg-pixinsight-pilot-p5-science-01`, traffico 100%. Nessuna nuova risorsa, credenziale o estensione IAM. Registrazione reale di un gruppo M27 dopo verifica dei quattro master e ripetizione idempotente PASS.

La pagina scientifica è pubblicata e aperta; il completamento tecnico P5 richiede ancora accesso Owner sulla nuova pagina, creazione scientifica HTTP/UI, nuova esecuzione nativa e consegna/revisione privata con sessioni esatte. Non sostituire questa prova con fixture amministrative, prove P4 o accettazione scientifica simulata. Le dipendenze dei master nelle correlazioni cloud usano i ruoli, mentre il grafo originale e gli hash individuali restano sul PC. P6 e accettazione scientifica Owner rimangono aperti. La M27 pubblicata non è stata modificata. Questa riconciliazione documentale richiede i propri gate di consegna.


## P5 — prova tecnica completa del 5 ottobre 2026

P5 è tecnicamente completata nel perimetro M27 del pilota: richiesta reale dalla pagina autenticata Owner, un gruppo di master registrato, tutte le 16 sessioni M27 e l'esatta versione pubblicata di riferimento; preparazione con verifica del contesto prima delle copie, nuova esecuzione supervisionata in PixInsight sul PC Owner, raccolta verificata e consegna privata. Sono state eseguite 29 operazioni, prodotti 15 checkpoint e verificati tutti i pixel finali del risultato RGB Float32 non lineare 4634×2808. I quattro master sono rimasti invariati. Anteprima privata e 29 passi del workflow sono stati consultati nell'interfaccia Owner. Workflow, correlazioni e ricevuta conservati dal servizio sono stati letti con la CLI amministrativa già autorizzata e confrontati con le impronte e i derivati locali: PASS. Questa lettura è distinta dal salvataggio sul PC tramite i pulsanti del browser. La M27 pubblicata conserva la stessa versione e lo stesso workflow.

La correzione dei soli alias `M27` e `M 27` è consegnata con PR #487: head revisionato `912d433345db0dc053f9e70466c1f2a340b23032`, 9/9 check exact-head, ARB e RQ AI-assistite separate e sequenziali senza finding; merge `85fea6c2955471427a50d93adf01aef2b4808350`, 10/10 check post-merge inclusa Pages effettiva SUCCESS. Cloud Build `60d5ab2b-a855-4da0-ac29-bb2e73d00835` SUCCESS con 80 test; revisione `dsg-pixinsight-pilot-p5-target-01`, digest `sha256:c6a4c7ead3035d896afda66b3f3580473418cb19f9ec92478f7cfb2ecbe9f993`, traffico 100%. Fonte e identità scientifiche originali conservate; nessuna nuova risorsa, credenziale o estensione IAM.

L'Owner ha accettato il risultato privato: `ACCEPT_PRIVATE` osservato nella pagina autenticata dopo la conferma umana del 5 ottobre. Nessun pulsante di accettazione/rifiuto è stato premuto dall'assistente e nessuna pubblicazione è avvenuta. Le sessioni restano `OWNER_DECLARED`, l'evidenza di esecuzione `WORKER_REPORTED_NOT_ATTESTED`, il workflow `RUNTIME_RECIPE_ONLY` e la History a monte `NOT_ESTABLISHED`. L'Owner conferma che entrambi i pulsanti workflow e collegamenti/ricevuta funzionano e salvano i file nella cartella Download (`PASS_OWNER_REPORTED_DOWNLOADS_FOLDER`). È una conferma umana del trasferimento browser → file locale, distinta dalla precedente verifica amministrativa degli asset e senza confronto indipendente degli hash dei file scaricati. La catena tecnica P5 richiesta → nativo → consegna privata → anteprima/workflow è provata. Dopo il ricaricamento della pagina, riaprire «Apri anteprima e workflow» nella sezione Stato delle elaborazioni per riabilitare i download. P6 deve completare acceptance operativa, casi errore/annullamento/offline/crash recovery e rollback secondo il piano, senza confondere i test sintetici con prove reali. SESSION_ASSISTED, zero nuove chiamate API IA; originali e journal completo sul PC. Le precedenti sezioni P5 pending sono snapshot storici superati da questo aggiornamento. La presente riconciliazione documentale conserva i propri gate CI → ARB → RQ → merge → Pages, registrati nella PR di consegna. [Procedura P5](PIAI-P5-PORTAL-2026-10-05.md), [evidenza minimizzata](evidence/BKL-049-PIAI-P5-2026-10-05.json).


## P5b — cartella dei master e prompt (candidato del 5 ottobre 2026)

Incremento autorizzato dall’Owner dopo l’accettazione privata P5 e la conferma dei download. Il modulo aggiunge cartella locale assoluta e prompt, richiesta privata di pianificazione, verifica esplicita sul PC, proposta immutabile e conferma Owner dell’esatto piano prima della coda PixInsight. Nessun job alla sola ricezione del prompt; nessuna lettura automatica del disco o esecuzione di testo/script dal browser. SESSION_ASSISTED: questa sessione interpreta il prompt e propone ricetta, parametri ammessi di fondo, dettaglio, rumore, contrasto e stretch, motivazione e limiti; nessuna nuova API IA, risorsa, credenziale o espansione IAM. Il perimetro richiesto include altri oggetti importati, LRGB, OSC, SHO/HOO e mosaici da pannelli. Il candidato comprende inventario e selezione esplicita; le nuove ricette per campo singolo richiedono parametri di campo verificati. OSC CFA e assemblaggio mosaici restano bloccati fino a implementazione e collaudo nativo. [Stato e procedura](PIAI-P5B-SOURCE-PROFILES-2026-10-05.md). Nessuna estensione è ancora pubblicata o dichiarata accettata.

Il piano conserva ruoli R/G/B/L, dimensioni, selezione esplicita dell’immagine nei contenitori, impronta del manifest e sequenza dei 29 processi. Cartella, prompt e piano sono dati privati Owner; master/hash individuali e diagnostica locale restano sul PC. Il worker confronta cartella, piano e manifest prima delle copie. Aggiornamenti di catalogo o riferimenti conflittuali fermano l’approvazione; retry identici non duplicano richieste/job. I vecchi risultati P5 rimangono accessibili e invariati. Il candidato richiede CI sull’head esatto, ARB/RQ sequenziali, merge, deployment API/Pages e prova Owner della nuova procedura; non è ancora dichiarato disponibile nel portale pubblico. P6 e acceptance operativa restano aperti.


## P6 — autorizzazione circoscritta del collaudo isolato

Owner approva servizio, due bucket privati, identità e credenziale di prova dedicate. Ambiente cloud isolato attivo sul digest già rilasciato; concorrenza Owner e recupero nativo cloud reali ancora da eseguire. CFA/SHO reali e download CFA riconciliati con limiti espliciti. P6 resta aperta; accettazione operativa finale pendente. Nessuna mutazione del pilota operativo, gallery, dispositivi o Safety. BKL-051 Planned dopo chiusura P6. Piano corrente: [PIAI-P6-ISOLATED-OAT-2026-10-07.md](PIAI-P6-ISOLATED-OAT-2026-10-07.md)

## P6 — collaudo completo, accettazione operativa pendente

Concorrenza Owner HTTPS reale, interruzione nativa isolata e nuovo worker, offline oltre 120 s, restart/rollback/forward del servizio di prova: PASS nei limiti documentati. Ambiente sospeso, archivi e prenotazioni conservati; stato della coda operativa byte-identico al baseline. HOO nativo sui master reali Drizzle2 ora PASS tecnico: 26 processi, 14 checkpoint, 26 coppie History, originali invariati; non accettazione estetica. P6 resta aperta per accettazione operativa; CFA è fixture tecnica da singola esposizione con decisione scientifica pendente. BKL-051 Planned dopo chiusura P6; F4/F5 e BKL-050 invariati. [Dossier finale e limiti](PIAI-P6-OPERATIONAL-ACCEPTANCE-2026-10-07.md). Questa nota supera soltanto i residui tecnici provati, conserva snapshot e gate di consegna.

## P6 — accettazione operativa Owner

L’Owner conferma «Accetto operativamente P6 con i limiti del dossier». Nessuna esclusione HOO: collaudo nativo completato. Accettazione distinta da valutazione estetica e pubblicazione; CFA resta prova tecnica su singola esposizione, History a monte non attestata e recupero soltanto conservativo. [Chiusura](BKL-049-EXT-PIAI-P6-CLOSURE-2026-10-07.md), [handover](HANDOVER_2026-10-07-P6-CLOSURE.md). Gate di consegna exact-head e post-merge nella PR #499; nessun PASS anticipato.


## BKL-051 S1 — preparazione autonoma del 7 ottobre

P6 delivery verificata sulla PR #499 e sul merge `0bd6e20df0b449cd163543ed30bd69d9264862b0`: 16/16 workflow post-merge SUCCESS incluse Pages e proiezioni pubbliche conformi. [Handover corrente](HANDOVER_2026-10-07-BKL051-S1.md), [fattibilità e contratto proposto](BKL-051-S1-FEASIBILITY-AND-CONTRACT-2026-10-07.md). Accessi pubblici limitati verificati, tentativi negativi conservati, nove test di intake offline. S1 non accettata: decisioni su architettura/trasporto, query minime su campi Owner e dataset pilota ancora pendenti. Nessuna soglia, analisi Owner, runtime o foto pubblicata. Le sezioni precedenti restano snapshot storici.


### BKL-051 — capacità candidata offline (2026-10-15)

[Profilo esplicito del registro](BKL-051-S1-CAMPAIGN-CAPACITY-2026-10-15.md): backend storico 32 binding/job, 1 MiB; profilo trusted CANDIDATE_59X3_V1 su registro isolato 512/8 MiB. Browser sola lettura 512/8 MiB. Nessuna adozione, migrazione, attivazione o replay impliciti. Milestone OPEN / NOT_VALIDATED, 37% indicativo, zero controlli qualificati. Rilascio subordinato a review indipendenti e gate sul commit esatto; cloud richiede nuovo perimetro approvato con conservazione di backup e versioni.


### BKL-051 — preparazione locale dei derivati, 2026-10-15

[Contratto e vista candidati](BKL-051-S1-DERIVED-PREPARATION-VIEW-2026-10-15.md): ricevuta passiva per tre operatori senza job selezionati, con piano/provenienza/head corrispondenti, otto associazioni e quattro blocchi conservati. Produttore locale e lettore in memoria; nessun avvio o nuova autorità. Preparazioni e tentativi restano distinti. R01/R02/R09/R10/R14 parziali; milestone OPEN / NOT_VALIDATED, 37% indicativo, zero controlli qualificati. Nessuna nuova attivazione cloud o spesa; rilascio subordinato ai gate esatti e a verifiche postmerge.
