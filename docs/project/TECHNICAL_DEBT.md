# Technical Debt Register

## BKL-050 — baseline e residui, 17 dicembre 2026

Campione HTTP conferma quattro header mancanti e robots.txt di progetto assente. Verificare mitigazioni compatibili con hosting, scope robots e policy. Audit di produzione, performance, accessibilità manuale e browser restano progressivi. [Registro nel piano operativo](BKL-050-OPERATIVE-PLAN-2026-12-17.md).


Q5-PDF-01 Major: 27 PDF storici senza lingua e struttura; la correzione candidata riguarda il generatore futuro. Struttura, ordine di lettura, alternative HTML e verifiche manuali restano aperti. [Evidenza](BKL-050-PDF-ASSESSMENT-2026-12-17.md).

Q4: LCP e TBT elevati nel campione Lighthouse; indice ricerca e proiezioni dominano i byte. Q5: 36 risultati incomplete su matrice estesa dopo correzione ARIA, da verificare manualmente. Q2: header mancanti e copertura runtime/JS residui. [Performance](BKL-050-PERFORMANCE-ASSESSMENT-2026-12-17.md), [Sicurezza](BKL-050-SECURITY-ASSESSMENT-2026-12-17.md).

Q6-WK-01 Minor: ResizeObserver Material riproducibile in WebKit iPhone emulato, impatto da qualificare; esperimento negativo, configurazione ripristinata. Q5: text spacing corretto nel campione, prove manuali 55 criteri aperte. Q7: metadata e policy canonical/legacy e indicizzazione residui. [Handover](HANDOVER_2026-12-17-BKL050.md).

Q5-PDF-01 rimane parzialmente aperto: equivalenza KPI e note campionate e semantica alternativa HTML verificate; struttura PDF storica, validazione PDF/UA, screen reader e decisione sul generatore produttivo da completare.

Q2: mitigazione CSP meta parziale verificata in build, header HTTP/framing e continuita reale restano aperti; cronologia deploy distinta dai campioni disponibilita. Q5: screening EAA preliminare, qualificazione Owner/legale ancora da completare.

Q5-PDF-01 Major preesistente esteso a 31 file. Richiesti font incorporati, struttura, lingua, metadati, equivalenza e collaudo assistivo prima della chiusura. Verificare anche i quattro PDF LTE.

Q5-PDF-01 resta Major. Verificare con tecnologie assistive i 27 candidati e confrontarli integralmente con i PDF storici. Restano separati i quattro allegati LTE. Nessun identificativo di conformità aggiunto agli originali.

Q3-RAW-01 Major preesistente per il collaudo di integrità. Tre sessioni di luglio hanno sette file ciascuna con byte diversi dai manifest. Ricostruzione CRLF riproducibile, integrità esatta non attestabile. Prima di Q10 occorrono risoluzione governata o eccezione esplicita e ripetizione del controllo. Q5-PDF-01 rimane aperto.

Q5-NAV-01 Major, uscita del focus dal pannello modale e occultamento da intestazione fissa. Correzione e retest automatico locale superato. Confermare in produzione e con lettore di schermo. Q3-RAW-01 resta aperto anche dopo il ricalcolo delle tre sessioni.

Q4, mitigato il costo della ricerca federata ripetuta. Primo download dell’indice Material ancora presente sulle pagine campionate. Monitorare la prima ricerca e ripetere su rete e dispositivi reali. Una cache non disponibile può richiedere un secondo trasferimento integrale.

## N.I.N.A. — assestamento aggiornato, 8 dicembre 2026

C8 2 s e Skywatcher Copy 1 s, dai precedenti 3 s; esposizioni e altre impostazioni invariate. Backup preventivo privato su J: con CRC PASS e readback completo PASS: due profili conformi ai preparati, altri 15 file byte-identici. TEST attivo preservato; nessun caricamento dei profili o azionamento. **Collaudo sul cielo da effettuare**, senza precisione o risparmio temporale misurati. [Stato, backup e rollback della sola riduzione](../operations/nina-autofocus-platesolver-2026-12-08.md#aggiornamento-autorizzato-dellassestamento-8-dicembre-2026).

## N.I.N.A. — residui autofocus, 8 dicembre 2026

Analisi storica e configurazioni salvate non chiudono il collaudo sul cielo: restano ripetibilità del Copy, stelle/saturazione per filtro, Extreme 10 s e C8 narrowband 15 s, backlash/verso C8, offset filtri e recovery delle sequenze. Nessun automatismo termico o Fast Focus attivato. [Dossier e criteri futuri](../operations/nina-autofocus-platesolver-2026-12-08.md#residui-da-verificare-sul-cielo-fuori-da-questo-intervento). ASTAP/D80 provato standalone su copie, non centratura hardware; nessuna milestone scientifica promossa.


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

## BKL-051 — chiusura con dati POST residui, 15 ottobre 2026

Il 404 può andare perso su Windows se la connessione chiude con dati non letti.
Correzione candidata riusa i limiti esistenti del rifiuto 403 anche per gli altri
errori. Non mascherare l'errore con retry o promuovere il gate precedente.
[Evidenze e regressioni](BKL-051-S1-REJECTED-HTTP-RESPONSES-2026-10-15.md).

## BKL-051 — confronto nativo delle coordinate, 15 ottobre 2026

Le coordinate vuote di un vecchio script non dimostrano equivalenza WCS.
Correzione candidata: richiedere tre coppie finite e coincidenti, conservando
gli esperimenti precedenti senza sanatoria retroattiva. Restano sconosciuti
covarianza completa, accuratezza temporale e astrometrica; sono requisiti aperti,
non debito scientifico accettato. [Evidenze e gate](BKL-051-S1-WCS-COPY-EVIDENCE-2026-10-15.md).

## Copertura temporale di guida — integrazione candidata 15 ottobre 2026

Metodo versionato da intervalli LIGHT N.I.N.A. e campioni PHD2 sul clock locale condiviso, con provenienza SHA-256 e missingness esplicita. Catalogo 1.5 con campo additivo e aggiornamento automatico dopo importazione; F4/F5 sperimentali, nessuna nuova authority. [Metodo, audit, limiti e rollback](HANDOVER_2026-10-15-GUIDING-TEMPORAL-INTEGRATION.md). Il risultato preliminare sulla presenza degli orari non è una misura pubblicabile senza i controlli di coerenza.

## BKL-051 — continuità dell'accesso, 15 ottobre 2026

Rifiuto reale di accesso interrompe la prova dopo un completamento diagnostico. Candidato locale verifica preventivamente la scadenza senza sostituire l'autenticazione server e conserva gli intenti incerti. 49 test locali PASS; consegna del commit e collaudo reale aperti. Capacità del campione, scienza e nuova finestra autorizzata restano necessari. [Limiti](BKL-051-OWNER-SESSION-EXPIRY-2026-10-15.md).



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


## BKL-051 — stato storico e capacità della coda, 15 ottobre 2026

Registro unico incompatibile con la nuova identità: rifiuto reale preservato; correzione locale a selezione esplicita, senza migrazione. Rimangono 32 binding/job e 1MiB: non coprono il collaudo completo di 59 triplette/177 job. Sono requisiti da completare, non scope eliminato o debito accettato. [Contratto e gate](BKL-051-CONTROL-STATE-ISOLATION-2026-10-15.md). Nessuna nuova attivazione attestata.

## Importazione sessioni — recupero del 15 ottobre 2026

Correzione richiesta Owner: separazione calibrazione/LIGHT nell'analizzatore e
promozione del pacchetto su main corrente con merge limitato, SHA-256, retry
concorrenza e nessun force push. Analisi solo dopo promozione su main. Sessione
14–15 ottobre da recuperare dal ramo upload conservato; zero errori nella
riproduzione corretta, gate di rilascio e riscontro pubblico da attestare nella PR.
[Diagnosi, contratto, prove e rollback](HANDOVER_2026-10-15-SESSION-IMPORT-RECOVERY.md).


## BKL-051 — piano e scheda del caso, 15 ottobre 2026

Residui espliciti: qualificazione e campione indipendente, modello di incertezza completo, astrometria/tempi/riferimenti validati, confronti e moto reali, recuperi indipendenti, servizio e revisione autenticati, reporting produttivo, accessibilità e acceptance. Sono requisiti aperti, non debito accettato o scope eliminato. Skip symlink Windows da coprire su runner idoneo; CI exact-head e QA visiva ampia restano gate. [Componenti, prove, gate residui e rollback](BKL-051-PLAN-CASE-WORKSPACE-2026-10-15.md).


## Planner: correzione delle tracce numeriche — 14 ottobre 2026

Su richiesta Owner, la policy advisory F9 1.3 distingue i residui fino a 1e-12 mm dalla pioggia positiva superiore a tale tolleranza. Il valore originale resta nella projection; cielo, tabella, semafori, fattori meteo e finestre usano la medesima normalizzazione. La ri-derivazione non rinnova gli orologi del forecast. Ore indeterminate, pioggia debole e altri vincoli restano bloccanti; nessuna modifica della Safety o di BKL-032. [Handover, evidenze e rollback](HANDOVER_2026-10-14-PLANNER-NUMERICAL-PRECIPITATION.md).

## Integrazione TVCC interna pubblica — 14 ottobre 2026

Richiesta Owner: ripresa interna pubblica, senza audio, tramite ponte privato RTSP e proiezione JPEG/MJPEG HTTPS. Vista Interno manuale o automatica con badge OPEN; freshness e rimozione del video indipendenti dalla telemetria. Nessun comando o Safety Authority. Configurazione autenticata esclusa dal repository. [Contratto e rollback](../developer/dome-camera-public-relay.md), [handover e limiti della verifica](HANDOVER_2026-10-14-PUBLIC-DOME-CAMERA.md). La ricevuta della PR deve attestare separatamente installazione e collaudo reale; nessun package scientifico viene promosso da questa integrazione.

## Riconciliazione del portale — 14 ottobre 2026

Risolti con PR587–589 i placeholder Processing/Publication e Scientific assets, link metriche404, Transfer non proiettato, rinnovo limitato a gallery/pacchetti con catalogo stale, tile Mission Control fisse e limite pilot 1 file presentato come corrente. Null/malformed manifest e config gallery senza deadline sono stati corretti prima delle approvazioni finali. Brand unico senza modifica dei pixel. [Ricevute](../releases/2026-10-14-session-lineage-and-brand.md), [manutenzione](../developer/session-lineage-and-mission-control.md).

Residui dichiarati: inventario RAW fotografici per sessione non esposto, contributi dei frame ed esecuzione completa non attestati; metriche generali di dettaglio conservate come ultima lettura quando il catalogo fallisce. Dati dinamici osservabili solo dopo la loro pubblicazione; un timer browser non sana una pipeline fallita. Nessuna certificazione scientifica/safety o chiusura BKL-050 deriva da questi fix. Lo scan link locale PR589 interrotto resta tale; scansioni GitHub complete SUCCESS.

## PixInsight — integrazione statistica candidata

Incremento autorizzato del ciclo adattivo: consenso separato per statistiche dei pixel, analisi locale dei master selezionati, evidence validata/binding immutabile e payload OpenAI senza hash o percorsi. PR #560 integrata, 14 workflow post-merge PASS, backend/worker aggiornati e flag abilitato; quota0 e gpt-6-luna conservati. Accesso browser non completato: nuova opzione autenticata e richiesta statistica reale non collaudate; nessuna chiamata API aggiuntiva o avvio nativo nel rilascio. Il planner conserva la ricetta V1: catalogo, analisi PSF/background, segmentazione e decisioni checkpoint multiple restano aperti. Quota0 attiva e P6/BKL-051 invariati. [Contratto e rollback](PIAI-ADAPTIVE-WORKFLOW-2026-10-11.md#collegamento-delle-misure-al-pianificatore).


## PixInsight — requisiti adattivi aperti, 11 ottobre 2026

Diagnostica iniziale locale candidata, non workflow adattivo completato. Adapter native/maschere/PSF, prerequisiti di calibrazione e linearità, catalogo/grafo, segmentazione, decisioni multiple, storage per decisione senza capacity globale V1, accounting/recovery, History/progetto e OAT sono requisiti aperti dell'estensione autorizzata. Nessuna soglia universale o rinuncia implicita; non debito accettato. Quota giornaliera rimossa nel runtime compatibile PR558, singolo piano/capacità16 V1 ancora presenti. [Contratto e acceptance](PIAI-ADAPTIVE-WORKFLOW-2026-10-11.md).

## Incremento autorizzato — pianificazione OpenAI, 10 ottobre 2026

Integrazione OpenAI autorizzata e rilasciata (PR #553/#555/#556). Collaudo reale M27 completato fino alla consegna privata: piano gpt-6-luna, conferma Owner esplicita, copie verificate, una esecuzione supervisionata PixInsight 1.9.5 build 1706, 29 operazioni e 15 checkpoint, originali invariati e pixel finiti/normalizzati. Una chiamata API (455 input / 769 output); nessuna chiamata aggiuntiva dal nativo. Presenza di clipping misurata privatamente, History a monte NOT_ESTABLISHED e modello ML caricato non attestato indipendentemente. Risultato privato visualizzato; nessuna accettazione scientifica o pubblicazione. Costo monetario non verificato; P6 Accepted e BKL-051 invariati. [Contratto, esito e runbook](PIAI-OPENAI-PLANNING-2026-10-10.md).

Residuo del collaudo M27: checkpoint XISF e istanze native conservati, ma progetto interattivo completo/History delle viste in memoria non esportati prima della terminazione automatica dell'istanza. L'archivio resta dipendente da checkpoint e master esterni; export del progetto completo e attestazione dei modelli caricati richiedono un gate futuro circoscritto. Nessuna ricostruzione retroattiva viene dichiarata come History originaria.

## Aggiornamento corrente — leggibilità dossier preliminare

Dossier preliminare privato con note e percorsi lunghi a capo, viewport e struttura main; due regressioni permanenti. Candidato byte-identico verificato manualmente su schermate Owner, con viewport/zoom non attestati e senza audit completo di accessibilità. Gate del rilascio esatto nella PR e ricevute. BKL-051 OPEN / NOT_VALIDATED, residui S1–S5 interi; nessun nuovo nativo/cloud/invio/spesa. Rapporti storici immutabili; P6/F4/F5/BKL-050/Safety/C→F invariati. [Dossier](BKL-051-S4-DRAFT-READABILITY-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-DRAFT-READABILITY.md).

## Snapshot precedente — prima della leggibilità del dossier

## Aggiornamento corrente — accessibilità rapporto locale

Correzione candidata del renderer del rapporto locale: regioni scorrevoli nominate e raggiungibili da tastiera, caption/focus e identificativi lunghi a capo. Quattro test aggiuntivi; gate exact-head, ARB poi RQ e post-merge nelle ricevute del presente incremento. Il candidato privato precedente aveva 12 test PASS e verifica browser circoscritta, non acceptance S5. JSON, sigillo, unità, coda e authority invariati; rapporti storici conservati. BKL-051 OPEN / NOT_VALIDATED, tutti i residui S1–S5 e reporting interi; cloud isolato concluso/spento, nessun nuovo nativo/cloud/invio/fotografia. P6/F4/F5/BKL-050/Safety/C→F invariati. [Dossier](BKL-051-S4-LOCAL-REPORT-ACCESSIBILITY-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-LOCAL-REPORT-ACCESSIBILITY.md).

## Snapshot precedente — prima della correzione del rapporto

## Aggiornamento corrente — preparazione concorrenza isolata

Owner approva la preparazione dell’ambiente isolato a due esecutori, distinta da una nuova attivazione cloud. Controller offline con due HTTPServer indipendenti, handler/coda di produzione invariati e storage MemoryStore sintetico comune; rendezvous dopo lettura della stessa generazione, due conflitti CAS sintetici, quattro commit e sei copie di backup verificate. Sei test dedicati PASS; credenziali e Google Owner sintetici, nessun HTTP412 provider attestato. L’immagine/gateway cloud, autenticazione Google, trasporto GCS e controller live restano da implementare e revisionare prima di chiedere attivazione. PR542 correttiva completata sul merge 765dee4e8e3f73e0817f0853ca260ba34ac84a35, 15 workflow post-merge e sette risorse verificate; PR540 resta storicamente non conforme, nessuna sanatoria. BKL-051 OPEN / NOT_VALIDATED: S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata; IRSA21929/21930 risposte tecniche non attestate nell’ultima verifica conservata. Restano calibrazione/rumore/covarianze, astrometria/timing, pipeline/rapporto completi, recuperi ciechi/falsi positivi, moving objects/tracklet, integrazione autenticata di revisioni/formati provider/trasporto/esiti e policy quantitativa Owner. P6 Accepted nei limiti; F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva. Nessuna nuova sessione cloud, credenziale, fotografia, soglia scientifica, invio astronomico o prova nativa; Safety e collegamento C→F invariati. [Handover corrente](HANDOVER_2026-10-09-BKL051-ISOLATED-CONCURRENCY.md).

## Snapshot precedente — prima della preparazione isolata

## BKL-051 — residui dopo le schede TNS/VSX, 9 ottobre 2026

Le schede sono preparazione locale e non payload provider: mappature/formati correnti, evidenze scientifiche reali, percorso integrato Owner, ledger/revoca/receipt/trasporto/autorizzazione, test provider/servizio e S5 restano requisiti interi; TNS apertura403 preservata. Nessun requisito eliminato o debito accettato implicitamente, dipendenza runtime o soglia nuova. [Dossier](BKL-051-S1-TNS-VSX-REVIEW-2026-10-09.md).

## BKL-051 — residui CBAT e reporting, 9 ottobre 2026

Anteprima CBAT API locale limitata a nova dichiarata; CLI/portale, dossier scientifico completo, controlli reali/provider, conferma payload/destinatario, ledger/invio/revoca/riconciliazione e TNS/VSX/estensioni MPC restano requisiti e gate. Non sono debito accettato o scope eliminato. Nessuna nuova dipendenza runtime, soglia o workaround operativo. [Dossier](BKL-051-S1-CBAT-NOVA-PREVIEW-2026-10-09.md).

## BKL-051 — residui di reporting ADES, 9 ottobre 2026

Export ristretto oggetti numerati/CCD/CMO/Gaia3, senza fotometria/PSV/altre designazioni o submission. Estensioni, aggiornamento requisiti provider, sito, astrometria/timing reali, dati mobili/tracklet, policy, payload approval, altri canali e test di invio sono requisiti pianificati e gate, non debito accettato o perimetro eliminato. Nessuna nuova dipendenza runtime o workaround operativo. [Dossier](BKL-051-S1-MPC-ADES-PREVIEW-2026-10-09.md).

## BKL-051 — residui di validazione, 8 ottobre 2026

L’[ispezione proposta delle evidenze](BKL-051-S1-MEASUREMENT-EVIDENCE-2026-10-08.md) non introduce un runtime operativo. Parser di trasporto stretto, verifica indipendente delle dichiarazioni/byte, modello completo di incertezza, gestione delle sorgenti confuse, validazione dei falsi positivi e adapter privato rimangono acceptance gate S1–S5, non capacità completate o fallback impliciti. Nessuna soglia numerica accettata, nessuna nuova infrastruttura o deroga ai gate. P6 resta Accepted nei propri limiti.

## Riesame del 7 ottobre 2026

L'inserimento di [BKL-051](BKL-051-SCIENTIFIC-TRANSIENT-CANDIDATES-2026-10-07.md) è pianificazione e non introduce codice o nuovo debito implementativo. Copertura dei provider, comparabilità fotometrica, falsi positivi, soglie scientifiche e scelte infrastrutturali restano decisioni e gate S1 del piano, da validare dopo P6; non sono debiti dichiarati risolti. Il registro esistente resta invariato.


> Stato corrente al 6 ottobre 2026: [gate residui e baseline](CURRENT_TECHNICAL_BASELINE_2026-10-06.md). Le sezioni precedenti conservano gli snapshot e i limiti delle prove; le note di candidato o consegna pendente sono superate soltanto nei perimetri del riepilogo corrente.

| Campo | Valore |
|---|---|
| Identificativo | DSG-GOV-DEBT-001 |
| Versione | 1.14 |
| Stato | Active |
| Data review | 23/09/2026 |

## 1. Scopo

Registrare esclusivamente debito tecnico noto, accettato e tracciato. Problemi operativi, difetti aperti e attività pianificate appartengono rispettivamente a incident management, bug tracking e backlog.

## 2. Regole

Ogni voce deve includere: identificativo, descrizione, causa, impatto, rischio, area, priorità, owner, strategia di rimozione, dipendenze, stato e data di revisione.

Stati ammessi: `Proposed`, `Accepted`, `Mitigated`, `Scheduled`, `Resolved`, `Rejected`. Priorità: `P0` critica, `P1` alta, `P2` media, `P3` bassa.

## 3. Registro

| ID | Area | Debito | Impatto/Rischio | Priorità | Stato | Strategia / evidence |
|---|---|---|---|---|---|---|
| TD-001 | Portal Theme | Gestione tema accoppiata al DOM interno di Material in `page-enhancements.js` | Pulsante fragile e responsabilità errata | P0 | Resolved | WP-03 Enterprise Theme Framework `Completed / Accepted`; Theme Service centralizzato in `dsg-theme-manager.js` |
| TD-002 | Portal JS | Presenza di logica inline in alcune pagine | Duplicazione, coupling e incompatibilità con Instant Navigation | P1 | Resolved | JavaScript eseguibile inline eliminato; gate `verify-no-inline-portal-js.mjs`; BKL-010 closure 30/08/2026 |
| TD-003 | Repository Entry Point | README root descriveva soprattutto il manuale storico | Onboarding incompleto | P1 | Resolved | README root riallineato alla piattaforma; BKL-008 closure 29/08/2026 |
| TD-004 | CI/CD | Coesistenza di workflow documentali attivi, disabilitati e storici | Ownership ambigua | P1 | Resolved | `deploy-pages.yml` unico owner Pages; `docs.yml` validation-only; BKL-007 closure |
| TD-005 | Projections | Roadmap e dashboard JSON possono divergere dalle fonti autorevoli | Stato visualizzato obsoleto | P1 | Resolved | Consistency gate AMP-002/roadmap/backlog attivo nel Developer Foundation; BKL-009 Done |
| TD-006 | Documentation IA | Project Governance Center non integrato nella nav MkDocs | Documenti canonici difficili da scoprire | P1 | Resolved | `mkdocs.yml` include Project Governance; BKL-002 Done |
| TD-007 | Release History | Guide e release storiche in root non sempre contestualizzate | Possibile confusione con baseline corrente | P2 | Accepted | Creare indice storico e dichiarare stato/supersession — BKL-016 |
| TD-008 | Knowledge Traceability | Collegamenti AP/ADR/componenti/evidence non machine-readable | Analisi manuale e rischio di gap | P2 | Resolved | BKL-015 F1-F3 accepted; merge F3 `c1a9f96b34a23407c5804e7fd6facfbad226f8fc` |
| TD-009 | EAGLE Reporting Automation | Launcher EAGLE inizialmente non governato dalla source of truth | Configuration drift | P1 | Mitigated | Runtime inspection, SHA/task definition e AP-014 OAT completati; mantenere change control |
| TD-010 | EAGLE Session Launcher | Un'eccezione dopo la creazione del session branch può lasciare il runtime clone fuori da `main` | Preflight successivo fail-closed e recovery manuale | P1 | Accepted | Introdurre restore-to-main governato in `finally` o equivalente, senza reset distruttivi; regression test obbligatorio |
| TD-011 | Reporting CI | Copertura quality gate 1.0.7/1.0.8 non ancora riconciliata formalmente con tutti i check storici pre-remediation | Possibile perdita silenziosa di controlli | P2 | Accepted | Confrontare gate storico/corrente e ripristinare check applicabili con workflow evidence |
| TD-012 | BKL-040 Timeline Contract | F2 accepted contract non riproduce tutti i minimum-envelope field dichiarati in F1 e usa il proprio tie-break deterministico basato su `replay_event_id` anziché il F1 `source_event_id` | Futuri consumer possono assumere una envelope uniforme inesistente o introdurre incompatibilità retroattiva | P2 | Accepted | Non retrofit silenzioso della F2 accepted baseline. Qualunque normalizzazione deve essere un incremento/versione compatibile, con migration contract, fail-closed tests e ARB review. Closure BKL-040 documenta esplicitamente il boundary. |

## 4. Criteri di rimozione

Una voce può essere chiusa solo quando la modifica è implementata, i test applicabili sono eseguiti, non sono introdotti debiti equivalenti, documentazione/backlog/decision log sono aggiornati o verificati non applicabili ed esiste evidence verificabile.

## 5. Review 08/09/2026

La review riconcilia il registro con BKL-040 e le foundation precedenti:

- TD-001–TD-006 e TD-008 restano `Resolved`;
- TD-007, TD-010 e TD-011 restano `Accepted`;
- TD-009 resta `Mitigated`;
- viene registrato **TD-012** per rendere esplicita la compatibilità bounded tra BKL-040 F1 e l'accepted F2 contract, evitando di nascondere o retrofittare il debito durante la closure;
- TD-012 non mette in discussione l'acceptance F2/F3/F4: governa una futura eventuale normalizzazione compatibile;
- la copertura eseguibile BKL-040 resta bounded: NINA/PHD2/CloudWatcher e session projection dove definita; nessuna dichiarazione implicita di materializzazione Power/Network/Safety;
- nessuna nuova authority, command path, remediation authority o Safety Authority coupling viene introdotta dalla closure.

## Review 23/09/2026 — RC2 closure

La chiusura RC2 non introduce nuovo debito tecnico e congela la compatibilità RC1. Il lavoro successivo AP-015 è registrato come preparazione architetturale/semantica; eventuale selezione tecnologica, materializzazione runtime, provider o AI execution dovrà essere valutata come incremento separato con propri gate e review.


## Review 30/09/2026 — BKL-049 F0 acceptance

[Phase acceptance](BKL-049-F0-ACCEPTANCE-2026-09-30.md) transfers the demonstrated identity/digest/duplicate, source retention, privacy and PXP mapping gaps to explicit F1/F4/F5 acceptance obligations. They are not silently repaired or waived; no production component is introduced. ARB M01 stale ADR-008 status wording is corrected by this reconciliation. Existing debt dispositions remain unchanged.

## Review 2026-10-05 — continuità M27 e pilota locale

La riconciliazione corregge i punti d’ingresso obsoleti. History disponibile incompleta, replay non garantito e worker/coda/IA di produzione assenti sono limiti e lavoro pianificato espliciti nel [piano pilota](../architecture/assessments/BKL-049-EXT-PIAI-Local-Pilot.md), non debiti dichiarati risolti. Le disposition TD esistenti restano invariate.

### 2026-10-05 — P2 local boundary

P2 adds a tested local coordinator and fixed linear executor; remote queue/model and full nonlinear pipeline remain planned. Crash recovery intentionally retains the reservation and requires confirmed stopped execution plus quarantine/new root; there is no expiry, automatic retry or forced unlock. This bounded pilot does not resolve production availability/recovery or scientific quality gaps. Existing TD dispositions remain unchanged.

### 2026-10-05 — P3 bounded nonlinear recipe

P3 supplies one M27-specific empirical recipe, not a universal image-planning model or production service. Compression/unsupported XISF layouts are rejected by pixel validation; model/version/license identity and commercial rights remain unverified. Pixel checks and visual comparison do not certify scientific effectiveness or no clipping. P4–P6 and all existing TD dispositions remain open/unchanged as applicable.

### 2026-10-05 — P4 transport candidate

Authenticated queue/client candidate does not resolve production cloud availability, identity provisioning, licensed commercial rights or native end-to-end recovery. SESSION_ASSISTED has zero new paid AI API calls and requires an active supervised conversation/operator. New cloud resources, dedicated credential, cloud restore/OAT and P5/P6 remain gated. Existing TD dispositions unchanged.

### 2026-10-05 — P4 approved deployment, partial live OAT

Resource/credential approval satisfied and bounded service deployed. Real PC HTTPS/role/root denial established. Owner Google authentication and bounded administrative native transport OAT are now proven; administrative GCS concurrent CAS is proven, while concurrent Owner HTTP operations remain synthetic. Broader operational acceptance, P5/P6 and scientific acceptance remain open; no production completion claimed. Infrastructure costs remain possible; no hard spending cap. Existing debt dispositions unchanged.

### 2026-10-05 — P4 bounded live/native OAT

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


## P6 — residui operativi e limiti riconciliati

Owner approva servizio, due bucket privati, identità e credenziale di prova dedicate. Ambiente cloud isolato attivo sul digest già rilasciato; concorrenza Owner e recupero nativo cloud reali ancora da eseguire. CFA/SHO reali e download CFA riconciliati con limiti espliciti. P6 resta aperta; accettazione operativa finale pendente. Nessuna mutazione del pilota operativo, gallery, dispositivi o Safety. BKL-051 Planned dopo chiusura P6. Piano corrente: [PIAI-P6-ISOLATED-OAT-2026-10-07.md](PIAI-P6-ISOLATED-OAT-2026-10-07.md)

## P6 — collaudo completo, accettazione operativa pendente

Concorrenza Owner HTTPS reale, interruzione nativa isolata e nuovo worker, offline oltre 120 s, restart/rollback/forward del servizio di prova: PASS nei limiti documentati. Ambiente sospeso, archivi e prenotazioni conservati; stato della coda operativa byte-identico al baseline. HOO nativo sui master reali Drizzle2 ora PASS tecnico: 26 processi, 14 checkpoint, 26 coppie History, originali invariati; non accettazione estetica. P6 resta aperta per accettazione operativa; CFA è fixture tecnica da singola esposizione con decisione scientifica pendente. BKL-051 Planned dopo chiusura P6; F4/F5 e BKL-050 invariati. [Dossier finale e limiti](PIAI-P6-OPERATIONAL-ACCEPTANCE-2026-10-07.md). Questa nota supera soltanto i residui tecnici provati, conserva snapshot e gate di consegna.

## P6 — accettazione operativa Owner

L’Owner conferma «Accetto operativamente P6 con i limiti del dossier». Nessuna esclusione HOO: collaudo nativo completato. Accettazione distinta da valutazione estetica e pubblicazione; CFA resta prova tecnica su singola esposizione, History a monte non attestata e recupero soltanto conservativo. [Chiusura](BKL-049-EXT-PIAI-P6-CLOSURE-2026-10-07.md), [handover](HANDOVER_2026-10-07-P6-CLOSURE.md). Gate di consegna exact-head e post-merge nella PR #499; nessun PASS anticipato.


## BKL-051 S1 — preparazione autonoma del 7 ottobre

P6 delivery verificata sulla PR #499 e sul merge `0bd6e20df0b449cd163543ed30bd69d9264862b0`: 16/16 workflow post-merge SUCCESS incluse Pages e proiezioni pubbliche conformi. [Handover corrente](HANDOVER_2026-10-07-BKL051-S1.md), [fattibilità e contratto proposto](BKL-051-S1-FEASIBILITY-AND-CONTRACT-2026-10-07.md). Accessi pubblici limitati verificati, tentativi negativi conservati, nove test di intake offline. S1 non accettata: decisioni su architettura/trasporto, query minime su campi Owner e dataset pilota ancora pendenti. Nessuna soglia, analisi Owner, runtime o foto pubblicata. Le sezioni precedenti restano snapshot storici.

## BKL-051 — 8 ottobre 2026: incertezza proposta

[Contratto offline](BKL-051-S1-UNCERTAINTY-CONTRACT-2026-10-08.md) con dati ignoti espliciti, covarianze e controllo del doppio rumore di lettura. Nessuna accettazione di modello completo, soglia, classificazione o runtime; residui scientifici e di trasporto invariati. La prova numerica non chiude BKL-051.

## BKL-051 — propagazione d’epoca proposta, 8 ottobre 2026

[Modello e verifiche](BKL-051-S1-EPOCH-MODEL-2026-10-08.md): sette test aggiuntivi e sei controlli numerici ESA, senza accettazione del matching o covarianze. Prosecuzione autonoma e revisioni ARB/RQ autorizzate; trasporto concreto e policy scientifica restano decisioni separate.

## BKL-051 — trasporto concreto approvato, 8 ottobre 2026

[Decisione Owner](evidence/BKL-051-OWNER-TRANSPORT-2026-10-08.json) e [coda candidata](BKL-051-S4-PRIVATE-QUEUE-2026-10-08.md). Implementazione separata e collaudi locali; attivazione, IAM/credenziale dedicata e percorso S4 completo ancora da verificare. Nessuna soglia/acceptance scientifica, nuova risorsa o fotografia pubblicata. Le precedenti decisioni pending sono snapshot superati soltanto per la scelta di trasporto.

## BKL-051 — segnalazioni approvate nello scope, 8 ottobre 2026

[Piano](BKL-051-SCIENTIFIC-REPORTING-PLAN-2026-10-08.md) e [evento Owner](evidence/BKL-051-OWNER-REPORTING-SCOPE-2026-10-08.json). Dossier, oggetti mobili, invio assistito e capacità autonoma condizionata sono requisiti da realizzare nella milestone. Adapters, formati, identità/credenziali, riconciliazione di esito e collaudi restano aperti; nessun invio attivo o policy quantitativa accettata. Rollback dei futuri invii conserva ledger/ricevute e non ritira automaticamente quanto già consegnato.

## BKL-051 — origini pixel e misure raccordate, 8 ottobre 2026

[Contratto proposto](BKL-051-S2-PIXEL-CONVENTION-2026-10-08.md): unità/origini esplicite, nessuna API attestata dal solo input dichiarato. Tre fixture native e due known-answer di apertura, vecchi export/misure conservati; ensemble comune raccordato per identità. Doppio/mancato offset risolto nel ramo corretto; budget dipendenti dalle aperture e covarianze complete ancora aperti. 55 test offline locali; CI/review/post-merge nella PR, non acceptance scientifica. Coda/invii rimangono disabilitati.

## BKL-051 — registro locale e budget parziali, 8 ottobre 2026

[Library e limiti](BKL-051-S4-LOCAL-EVIDENCE-REGISTRY-2026-10-08.md): verifica dei byte puntuale, manifest/receipt esclusivi privati; non execution snapshot, native journal o attestazione scientifica. Budget corretti raccordati senza promuovere sky-only a varianza completa. Restano adapter/report/UI/OAT e scientific noise/covariance validation; CI/review/post-merge nella PR, non acceptance.

## BKL-051 — snapshot/journal tentativi e teardown, 8 ottobre 2026

[Incremento candidato](BKL-051-S4-ATTEMPT-JOURNAL-2026-10-08.md): copie verificate, eventi esclusivi, parametri/runtime/checkpoint/History correlati e rapporto tecnico; receipt caller-reported, non native attestate. Bridge MemoryStore non trasporto operativo. Restano producer/coordinatore/outbox/report scientifico/UI/OAT e validation; native/rates/policy non dedotti. Handler condiviso gestisce diniego TCP con scarto raw bounded dopo 403; auth invariata, nessun deployment.

## BKL-051 — coordinatore ricevute, 8 ottobre 2026

[Library/loopback candidati](BKL-051-S4-RECEIPT-COORDINATOR-2026-10-08.md): outbox senza credenziali, GET worker dedicata e ACK dell'envelope completo; perdita risposta e restart conservati senza rilancio. Restano producer/cancel/crash/recovery operativa, scientific report/UI/cloud OAT e scientific validation/reporting. Nessuna attivazione o soglia/acceptance.

## BKL-051 — produttore nativo, 8 ottobre 2026

[Adapter e collector candidati](BKL-051-S4-NATIVE-APERTURE-2026-10-08.md): kernel installato, unità normalizzate e History/receipt conservate. Prove numeriche native e MemoryStore locale, non full workflow scientifico/cloud OAT. Restano supervisore operativo, recovery, report/calibrazione/variance/policy/UI e reporting. Nessuna attivazione o acceptance finale.

## BKL-051 — supervisore nativo, 8 ottobre 2026

[Lifecycle candidato](BKL-051-S4-NATIVE-SUPERVISOR-2026-10-08.md): avvio dopo ACK, handle corrente, cancel al punto sicuro; timeout/receipt mancanti non autorizzano terminate/replay. Prove componente native e MemoryStore, non cloud OAT o validazione scientifica. Restano driver/recovery/UI/OAT e workflow/report/variance/policy/reporting completi.

## BKL-051 — consultazione Owner, 8 ottobre 2026

[Vista candidata](BKL-051-S4-OWNER-EVIDENCE-VIEW-2026-10-08.md): solo GET manuale e ricevuta minimizzata, senza verifica del rapporto locale o attestazione scientifica. UI logged-out locale e contratti sintetici, non cloud OAT. Restano percorso selezione/decisione/report completi, driver/recovery, accessi/PC/cloud e validation/reporting.

## BKL-051 — comandi Owner, 8 ottobre 2026

[Incremento candidato](BKL-051-S4-OWNER-ACTIONS-2026-10-08.md): contratti di coda esistenti, selezione esplicita e intent immutabile conservato prima del POST, riconciliazione dopo lost-ack e dichiarazione Owner sul report esatto. Nessun runtime/claim/query/invio. Storage per sessione/tab, non backup durevole; recovery e cloud OAT pendenti.


## BKL-051 — rapporto locale, 8 ottobre 2026

[Incremento candidato](BKL-051-S4-LOCAL-REPORT-2026-10-08.md): esportazione passiva privata del journal sigillato, digest tecnico distinto dal derivato, misure del kernel e limiti conservati. Non modifica coda/authority o acceptance. Driver/recovery, workflow scientifico completo, OAT e reporting restano aperti; nessun nuovo collaudo nativo o attivazione. Gate nella PR.


## BKL-051 — driver locale candidato, 8 ottobre 2026

PR #515 integrata e post-merge verificata; [driver locale e riconciliazione](BKL-051-S4-LOCAL-DRIVER-2026-10-08.md) candidati per una prenotazione fornita dal chiamante fidato. Nessun claim, replay, credenziale su disco o reset della recovery server; ACK storico distinto dallo stato corrente. Tredici test mock/MemoryStore, non OAT nativa/cloud. Claim sicuro e recovery server restano aperti insieme al workflow scientifico, policy, reporting e acceptance. Runtime/invii disattivati; BKL-051 OPEN. Gate exact-head nella PR; rollback conservativo tramite revert, nessun cleanup delle evidenze.


## BKL-051 — prenotazione esplicita candidata, 9 ottobre 2026

PR #516 rilasciata e verificata. [Intent di prenotazione](BKL-051-S4-RESERVATION-INTENT-2026-10-09.md) candidato: selezione esplicita, singola POST, nessun lease su duplicazione o replay dopo incertezza. Recovery server e requisiti scientifici/OAT restano aperti; nessuna attivazione runtime o invio. Gate exact-head pending. BKL-051 OPEN.


## BKL-051 — recovery Owner candidata, 9 ottobre 2026

PR #517 rilasciata e verificata. [Recovery dichiarata](BKL-051-S4-OWNER-RECOVERY-2026-10-09.md) approvata come modalità dall’Owner: conserva RECOVERY_REQUIRED e consente solo nuovi job distinti, nessun replay o process kill. Gate release pending. RQ517 P3 conteggio test corretto in questo incremento. Caller/OAT, scientific workflow, validation/policy e reporting restano aperti; runtime e invii disattivati. BKL-051 OPEN.

## BKL-051 — caller locale candidato, 9 ottobre 2026

PR #518 recovery Owner rilasciata e verificata. [Caller locale](BKL-051-S4-OPERATOR-CALLER-2026-10-09.md) per un job selezionato, preflight offline e intento conservato; 15 prove sintetiche, release pending. Nessuna attivazione/credenziale/IAM o misura scientifica nuova. PC/cloud OAT, workflow scientifico, validation/policy, oggetti mobili e reporting restano aperti; BKL-051 OPEN.

## BKL-051 — dossier preliminare candidato, 9 ottobre 2026

PR #519 caller rilasciata, 15 workflow post-merge e sette endpoint verificati. [Dossier privato candidato](BKL-051-S4-REPORTING-DRAFT-2026-10-09.md): solo DRAFT e 12 prove sintetiche; nessun invio, validazione o authority derivata. Build proposta privata pending; PC/cloud OAT, scientific validation, moving objects e reporting produttivo restano aperti.

## BKL-051 — build verificata, OAT preparato, 9 ottobre 2026

PR #520 dossier DRAFT rilasciata e verificata. [Build/OAT](BKL-051-S4-BUILD-READINESS-2026-10-09.md): due tentativi autorizzati separatamente, primo fallito conservato, secondo SUCCESS 155/155 prove offline/digest immutabile. Runtime P6 invariato, attivazione proposta privata pending. [Dataset pubblico Atami](BKL-051-S3-MOVING-DATASET-PREPARATION-2026-10-09.md) preparato senza misure o validazione. OAT reale, pipeline scientifica, policy/moving/reporting produttivo ancora aperti; nessuna chiusura BKL-051.

## BKL-051 — diagnostica nativa non validata, 9 ottobre 2026

[Atami](BKL-051-S3-NATIVE-DIAGNOSTICS-2026-10-09.md): V3 INVALID per offset signed FITS provato su tutti i pixel; segnale e originali invariati. V4 path error conservato, esecuzione/fermata non confermate; genitore 49 file salvati/verificati, V5 solo preparato. Nessun nuovo lancio prima della verifica reale. Attivazione/OAT distinta ancora da autorizzare; scientific acceptance e chiusura BKL-051 assenti.


## BKL-051 — residui dopo il registro privato

Il registro locale non autentica attori e non concede invio. Integrazione privata autenticata, policy Owner, formati provider, trasporto, duplicati, timeout, esiti, validazione scientifica e S5 restano requisiti interi. Nessuna soglia o sessione cloud nuova.


## 2026-10-09 — gate PR540 non conforme

PR540 è MERGED sul commit `93be5531da5243c79c3f3f03f9762095700a6f45`, ma il gate pre-merge behind-main è fallito dopo avanzamento PR541 e il comando di merge è stato eseguito erroneamente. Questa non conformità storica non è sanata retroattivamente. Il rilascio del registro resta INCOMPLETE in attesa del presente incremento correttivo, CI esatta, nuove ARB poi RQ sull’albero corrente e gate pre/post-merge validi. Il delta concorrente di sei file Allsky/SEO/nav/template è stato letto integralmente: nessuna sovrapposizione con i sorgenti del registro, preservati senza modifica. BKL-051 OPEN / NOT_VALIDATED; nessuna accettazione scientifica o authority. Tutti i residui scientifici, servizio/Owner/reporting/S4/S5 e i limiti precedenti restano interi; nessuna nuova sessione cloud, credenziale, soglia, fotografia o prova nativa. P6 Accepted nei limiti, F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; Safety e C→F invariati.


## BKL-051 — profilo capacità candidato, 2026-10-15

[Capacità esplicita del registro candidato](BKL-051-S1-CAMPAIGN-CAPACITY-2026-10-15.md): implementazione offline 512 binding/job e 8 MiB con profilo trusted e registro isolato; default backend 32/1 MiB conservato. Browser: lettura massima 512/8 MiB. Prove sintetiche e verifica visiva locale, gate di rilascio ancora separati. Nessuna attivazione cloud; costi futuri da stimare includendo backup progressivi e versioni. BKL-051 OPEN / NOT_VALIDATED, 37% indicativo, zero controlli qualificati; R09 resta aperto per il collaudo operativo completo.


### BKL-051 — preparazione locale dei derivati, 2026-10-15

[Contratto e vista candidati](BKL-051-S1-DERIVED-PREPARATION-VIEW-2026-10-15.md): ricevuta passiva per tre operatori senza job selezionati, con piano/provenienza/head corrispondenti, otto associazioni e quattro blocchi conservati. Produttore locale e lettore in memoria; nessun avvio o nuova autorità. Preparazioni e tentativi restano distinti. R01/R02/R09/R10/R14 parziali; milestone OPEN / NOT_VALIDATED, 37% indicativo, zero controlli qualificati. Nessuna nuova attivazione cloud o spesa; rilascio subordinato ai gate esatti e a verifiche postmerge.

### BKL-050 Q7 — metadati delle sezioni scientifiche

PR #691 integrata e verificata (15/15 workflow push). Q7 e Q8, otto descrizioni specifiche nelle sezioni Osservatorio e Scienza e Analytics. Controllo esteso da 16 a 25 pagine includendo Scientific Intelligence. Restano aperte la revisione del resto del sito e la verifica di indicizzazione. Q10 aperto.

### BKL-050 Q7 — documenti tecnici

PR #694 integrata e verificata (22/22 workflow push). Q7 e Q8, descrizioni generate dai titoli e dalle sezioni di 797 documenti su 900 nella build locale. Restano 102 descrizioni generiche nei due gruppi e una descrizione editoriale. Indicizzazione e Q10 aperti. Restano da rivedere anche le altre sezioni del sito. La presenza dei metadati non dimostra efficacia nei risultati di ricerca.

### BKL-050 Q7 — reperibilità dei collaudi

Le pagine statiche P4 e P6 sono escluse dal menu e presenti nella sitemap pubblica. Riesaminare la scelta di indicizzazione con la governance del portale. Non è evidenza di accesso ai servizi. Restano da esaminare le pagine indipendenti e i documenti senza sezioni idonee.

### BKL-050 Q7 — manutenzione delle descrizioni storiche

In caso di spostamento o revisione sostanziale controllare la voce in hooks/archive_descriptions.json. Rimuoverla quando il documento riceve una descrizione propria. Il test segnala percorsi mancanti e testi discordanti. Il riscontro semantico resta editoriale.

### BKL-050 Q7 — pagine speciali

La pagina di collaudo S4 è l’unico HTML senza descrizione nella build locale. Coordinare una futura modifica con BKL-051. Il test di conservazione della copia S4 va riesaminato se cambia il percorso di pubblicazione. Restano da valutare i canonical delle pagine autonome e la visibilità dei collaudi.

### BKL-050 Q5-NAV-02 — salto dei blocchi

La correzione dipende dalla struttura del template Material. La CI verifica le destinazioni nella build e il percorso iniziale da tastiera. Ripetere con tecnologie assistive e dispositivi reali prima del collaudo finale.

### BKL-050 Q5-NAV-03 — menu laterale

La regola di visibilità segue il breakpoint e le caselle di controllo di Material. Ripetere le prove su cambi di tema o struttura. Il test copre una sottosezione della home e quattro percorsi, con verifica manuale ancora aperta.

### BKL-050 Q5-COLOR-02 — verifica manuale del contrasto

Restano 244 occorrenze escluse dal campionamento e 16 combinazioni con contrasto indeterminato per axe. Verificare anche immagini variabili, trasparenze, stati interattivi e dispositivi reali.

### BKL-050 Q5-COLOR-03 — seguito di Q5-COLOR-02

Recuperati i 236 testi misurabili. Le otto radici senza testo diretto richiedono interpretazione del contesto. Restano aperte le verifiche di gradienti, stati interattivi, effetti visivi, dispositivi reali e i 16 esiti indeterminati del controllo automatico.

### BKL-050 Q5-NAV-04 — percorso da tastiera

La prova campiona i primi 25 passaggi nel contenuto per direzione. Restano da verificare percorsi lunghi, zoom, contenitori con scorrimento interno, finestre molto basse, dispositivi reali e lettori di schermo. Ripetere se cambia la geometria della barra o del pulsante Torna su.

### BKL-050 Q5-PTR-01 — controlli ravvicinati

I punti SQM restano ravvicinati su mobile. Ripetere la verifica di equivalenza della tabella al variare delle sessioni e provare su dispositivi fisici. Completare il controllo delle eccezioni, dei bersagli dinamici, delle sovrapposizioni e dei menu compatti.

### BKL-050 Q5-PTR-02 — notti coincidenti

Per dati con coordinate identiche la posizione da sola non distingue due sessioni. Restano le destinazioni separate in tabella. Ripetere i test su import futuri, anche con alta densità di punti, e verificare la selezione assistita su dispositivi fisici.

### BKL-050 Q5-REF-01 — aggiornamenti automatici

La pausa riguarda Confronto sessioni. Restano da verificare gli altri flussi automatici, gli annunci con lettori di schermo e la gestione del focus su dispositivi fisici. Il ripristino delle sezioni usa il testo delle intestazioni, da mantenere univoco.

### BKL-050 Q5-REF-02 — catalogo delle sessioni

La pausa è limitata al catalogo nella pagina corrente. Verificare su dispositivi fisici il ritorno alla scheda dopo il cambio di ordinamento e con lettori di schermo gli annunci di stato. Restano da qualificare gli altri flussi automatici.

### BKL-050 Q5-REF-03 — qualità scientifica

La prova varia la data di validazione preservando la coorte. Ripetere dopo nuovi import con configurazioni aggiunte o rimosse e controllare gli annunci su lettori di schermo. In caso di errore la vista non conserva dati invalidi. Restano da qualificare gli altri flussi automatici.

### BKL-050 Q5-REF-04 — Planner F9

Restano le prove assistive e su dispositivi reali. Un avviso ResizeObserver intermittente in WebKit nella prima prova è assente nella successiva esecuzione completa. Mantenere il controllo degli errori del browser.

### BKL-050 Q5-REF-05 — dashboard esecutiva

Ripetere le verifiche con lettori di schermo e dopo un import reale che cambi le ultime sessioni. La prova automatica simula la sostituzione con le stesse righe. Il controllo strutturale della risposta non certifica i valori degli indicatori.

### BKL-050 Q5-REF-06 — dettaglio sessione

Una pausa può conservare associazioni nel frattempo ritirate. Messaggio di avviso dedicato e verifica manuale disponibile. Restano le prove assistive e il controllo manuale del contrasto sui fondi complessi.

### BKL-050 Q5-REF-07 — Mission Control

La pausa può lasciare visibili dati superati. Avviso dedicato e aggiornamento manuale disponibile. Restano da verificare gli annunci assistivi durante la sostituzione delle sessioni e la resa sui dispositivi reali.

### BKL-050 Q5-REF-08 — home

Una verifica già in corso può concludersi e i dati possono diventare obsoleti. Restano da verificare gli annunci su lettori di schermo e la resa del visualizzatore astronomico con provider reali. Il controllo riguarda i dati delle due sezioni, non le animazioni.

### BKL-050 Q3/Q5-REF-09 — Stato osservatorio

Major riprodotto e corretto nel browser. In attesa della lettura successiva restavano visibili valori scaduti. Il controllo dipende dall’orologio del dispositivo e dalla disponibilità del thread della pagina. Ricontrollo al ritorno dalla scheda nascosta. Restano le prove assistive, la sospensione reale del dispositivo e la verifica integrata con il produttore. I test sintetici non attestano condizioni operative.

### BKL-050 Q3-NUM-01 — dati mancanti nelle tabelle Stato

Major riprodotto e corretto. La conversione implicita trasformava misure assenti in zero, anche per la pioggia. La verifica interviene sulla rappresentazione. Restano da verificare la plausibilità fisica presso le fonti e la resa assistiva del segnaposto.

### BKL-050 Q3-NUM-02 — ultima osservazione

Major riprodotto e corretto. La home poteva mostrare coordinate non valide, attribuire J2000 senza evidenza e riportare totali nulli come zero. Il confronto verifica la rappresentazione della proiezione corrente. Restano separati la verifica scientifica degli input originali e il collaudo su dispositivi reali.

### BKL-050 Q3-NUM-03 — generazione e pubblicazione

Major riprodotto nel generatore con metriche sintetiche incomplete. Correzione senza variazioni sulle 27 sessioni archiviate. Il controllo successivo al rilascio segnala difformità senza annullare la pubblicazione. In caso di errore verificare SHA, cache Pages ed eventuale rilascio successivo prima di intervenire. Il confronto non rivalida i log scientifici originali.

### BKL-050 Q4-NAV-01 — navigazione primaria

Minor. Ridotto il peso ripetuto del menu. Il filtro dipende dai confini del tema Material. Verificarlo dopo ogni cambio di tema. Restano da misurare latenza, LCP e INP sul campo.

### BKL-050 Q4-LH-01 — errore nel profilo di laboratorio

Major per la validità del confronto. Corretto il runner e ripetute le prove. Restano aperti il miglioramento delle prestazioni mobili e la verifica sul campo.

### BKL-050 Q4-HOME-01 — avvio mobile

Major aperto. Il caricamento differito dei 38 script sposta il contenuto quando lo stile di navigazione arriva tardi. Anticipare il CSS risolve lo spostamento in laboratorio ma resta da ridurre il costo delle risorse iniziali e verificare LCP sul campo.

### BKL-050 Q4-HOME-02 — trasferimento del catalogo

Minor corretto per la home. Mantenere allineati i campi consumati, il generatore e la verifica indipendente quando cambia il contratto. Q4-HOME-01 resta aperto.

### BKL-050 Q3-LATEST-01 — compatibilità ultima osservazione

Major corretto. Per ogni nuova versione della proiezione aggiornare insieme produttore, riepilogo, vista astronomica, Stato e relative prove. Il formato non attesta la validità astronomica né la correttezza del calendario.

### BKL-050 Q5-PDF-02 — controllo di attribuzione

Major corretto nel test di equivalenza. Le formule testuali di entrambi i generatori sono verificate in CI. Rivedere i test a ogni modifica intenzionale del testo. Restano aperti Q3-RAW-01 e Q5-PDF-01.

### BKL-050 Q5-REPORT-01 — indice dei report

Minor corretto. Verificare nuovamente dopo modifiche alla struttura del tema Material. Rimane il rilievo intermittente ResizeObserver in WebKit, riprodotto anche senza questa modifica. Prova manuale con lettore di schermo aperta.

### BKL-050 Q6-SEARCH-01 — ricerca con inserimento in blocco

Major corretto. La notifica locale dipende dalla gestione degli eventi del tema Material. Ripetere le prove dopo aggiornamenti del tema e su tastiere virtuali reali. Q6-WK-01 ancora intermittente sulla pagina di luglio a 320 px.

Q6-WK-01 Minor, 18 dicembre. Il caso del report di luglio non si riproduce nella serie locale dopo la modifica. Mantenere il controllo WebKit e verificare Safari reale nel collaudo integrato. Nessuna estensione automatica alle altre pagine.

Q5-TRAIL-01 Minor, 18 dicembre. Simbolo del permalink duplicato nella pagina corrente del percorso. Correzione verificata sul campione. Verificare anche la lettura assistita in Q10.

Q5-PDF-01 Major, 18 dicembre. I 19 grafici LTE dispongono di tabelle HTML. Restano da verificare la comprensione assistita e la copertura degli altri tre allegati LTE. I PDF pubblicati restano invariati e non superano il controllo PDF/UA già documentato.

Q5-PDF-01 Major, 18 dicembre. Tutti e quattro i PDF LTE sono ora affiancati da contenuti HTML. Restano la verifica semantica assistita, la valutazione dei collegamenti esterni e la conformità dei PDF originali.

Q5-PDF-01 Major, 18 dicembre. Anche le quattro prove LTE superano il profilo automatico su copie locali. Restano 31 originali pubblicati con esito negativo nella baseline. Verificare manualmente lettura, comprensione dei profili, usabilità del formato, scelta editoriale e distribuzione prima di un eventuale rilascio.

Q5-PDF-02 Minor, 18 dicembre. Assenza di segnalibri nei prototipi, anche nel documento di 58 pagine. Corretto nelle copie locali. Verificare anche la navigazione da tastiera in un lettore PDF con tecnologie assistive. Restano Q5-PDF-01 Major e la scelta editoriale.

Q5-TABLE-01, 18 dicembre. WebKit saltava tutte le 16 tabelle larghe del campione LTE. Corretto sul campione. Verificare anche la lettura delle etichette con tecnologie assistive e i contenuti caricati dinamicamente fuori dalle tabelle standard.

Q5-TABLE-02, 18 dicembre. Corrette le 38 tabelle operative LTE esaminate. Aggiornare le associazioni se cambiano le intestazioni o si aggiungono tabelle. Verificare anche la lettura delle associazioni nei lettori di schermo.

Q3-SKY-01 Minor, 18 dicembre. Corretto il ritorno alla sessione precedente dopo un errore sincrono del visualizzatore e la discordanza di campo visivo. Verificare anche la resa WebGL e i servizi reali in Q10.

Q5-SKY-01. Ripetere la verifica con Aladin reale dopo cambi del DOM del fornitore. Restano aperte le prove con tecnologie assistive e dispositivi fisici.

Q2-SKY-01. Restano le richieste a fornitori astronomici e la selezione automatica dei mirror. Verificare nuovamente il traffico dopo aggiornamenti della libreria esterna.

Q4-SKY-01. Su reti lente la GIF può ancora essere richiesta. La soglia di quattro secondi è una scelta tecnica da rivedere con misure sul campo. Restano aperte le misure CWV reali.

Q4-SEARCH-01. Indice Material di 2.418.590 byte trasferiti nella prova mobile. Valutare alternative che preservino ricerca integrale e tempi di prima risposta. Ripetere su dispositivi fisici.

Q3-SEARCH-01. Il pannello presenta al massimo 50 risultati. Le priorità esistenti possono prevalere sul percorso. La compressione gzip locale del JSON riserializzato al livello 6 passa da 2.375.326 a 2.375.647 byte. Ottimizzazione scartata.

Q5-SEARCH-02. La paginazione limita i risultati nel DOM. Il servizio continua a ordinare il corpus filtrato per ogni pagina. WebKit ha scaricato nuovamente l’indice con HTTP 200 nella prova locale di rivalidazione. Restano aperte le prove con lettori di schermo e dispositivi fisici.

Q3-SEARCH-03. Prova di regressione per esportazioni durante il cambio di query. Restano da verificare su dispositivi fisici il salvataggio dei file e il comportamento degli appunti.

Q7-FRAG-01. Restano fuori dalla verifica statica le destinazioni create a runtime, i frammenti esterni e i formati non HTML. Valutare singolarmente le nuove ancore dinamiche. Il campionamento HTTP non dimostra continuità del servizio.

Q3-INDOOR-01. Il test assume due scritture nel primo salto temporale, scadenza e risposta scaduta. Rivedere insieme al contratto se cambia il timer del pannello.

Q2-HTTP-01. Campionamento associato ai deploy riusciti e alle verifiche manuali su main. Le verifiche annullate possono non produrre campioni. Durata dello storico limitata dalla conservazione dei log. Nessuna osservazione continua o misura SLA.

Q5-REPORT-03. Verifiche automatiche estese alle alternative HTML. Resta aperto Q5-PDF-01 sui PDF originali. Verificare anche la lettura delle note e delle unità di misura con tecnologie assistive reali.

Q5-KEY-01, Major. Sette tasti globali attivi senza opzione di disattivazione. Correzione verificata in laboratorio. Ripetere con tecnologie assistive e dispositivi reali, riesaminare i tasti a ogni cambio di Material.

Q5-KEY-02, Minor. La seconda scheda già aperta manteneva le scorciatoie attive. Corretto in laboratorio, resta da provare il ripristino da cache di navigazione su dispositivi reali.

Q5-KEY-03. Verificato il ripristino da cache per Q5-KEY-02 su Chrome ed Edge desktop automatizzati. Restano Firefox e WebKit con ripristino effettivo, dispositivi mobili e tecnologie assistive.

Q3-QUALITY-01, Major. Con qualità aggregata assente o non prevista il portale mostrava SAFE e 100/100 su dati sintetici. Correzione verificata in laboratorio. Restano le prove operative autorizzate.

Q3-ORDER-01, Major. Risposte in ritardo e scadenze non valide potevano presentare SAFE e 100/100. Correzione verificata con dati sintetici. L’ordine delle richieste non garantisce quello dei campioni prodotti a monte. Restano le prove operative autorizzate.

Q3-ORDER-02, Major. Una richiesta successiva poteva presentare un campione più vecchio come SAFE e 100/100. Controllo aggregato verificato con dati sintetici. Restano gli orari dei singoli segnali, la deriva degli orologi e la verifica alla fonte in OAT. Nessuna persistenza tra ricariche.

Q3-ORDER-03, Major. Con orario aggregato valido un segnale arretrato poteva lasciare visibili OPEN e 100/100. Correzione verificata con risposte simulate. Restano la verifica alla fonte in OAT e la deriva degli orologi. Il confronto non persiste tra ricariche.

Q3-EAGLE-01, Major. Un oggetto dati non vuoto bastava a sostenere 100/100 anche con misure mancanti o impossibili. Correzione verificata con risposte simulate. Restano le finestre di campionamento alla fonte e la verifica operativa autorizzata.

Q3-EAGLE-02, Major. Sei ingressi non validi davano 100/100 su Windows PowerShell. PowerShell 7 convertiva le date UTC in testo senza fuso. Corretti gli script del repository. Restano verifica di distribuzione alla fonte, continuità dei campioni e collaudo operativo autorizzato.

Q3-EAGLE-03, Major. Quattro misure del giorno precedente sopravvivevano in entrambe le versioni e PowerShell 7 ammetteva una lettura dopo 10 secondi. Verifica offline con sonde simulate. Valutare in OAT la cadenza effettiva, gli scostamenti del timer e il periodo iniziale senza punteggio dopo migrazione. Nessun aggiornamento sul dispositivo.

Q3-EAGLE-04, Major. Con dati nulli dopo un errore il convertitore si interrompeva lasciando la proiezione precedente su disco. Correzione verificata offline su cinque sonde. Restano distribuzione autorizzata, trasmissione al relay e verifica operativa della ripresa.

Q3-EAGLE-05, Major. Perdita del fuso su PowerShell 7 e accettazione di orari futuri o senza fuso. Correzione verificata offline in 5.1 e 7.6.9. Verificare in OAT sincronizzazione degli orologi, distribuzione e trasporto autorizzato al relay.

Q3-RETRY-01, Major. Tentativo eccedente, scadenza durante attesa ignorata, timeout senza Response e perdita del fuso in Observatory Status. Correzione provata con trasporto simulato. Restano distribuzione autorizzata, rete e ricevute effettive in OAT.

Q3-RECEIPT-01, Major. Risposte 2xx incoerenti potevano produrre una falsa conferma. Verifiche simulate e HTTP su loopback superate. Restano distribuzione autorizzata, ricevute dell’istanza operativa e verifica della lettura successiva in OAT.

Q3-RECEIPT-02, Major. Con Windows PowerShell 5.1 i caratteri Unicode provocavano HTTP 422 su entrambi i canali locali. Correzione verificata su loopback. Restano distribuzione autorizzata, trasporto remoto e persistenza operativa in OAT.

Q3-RECEIPT-03, Major. Un vecchio SAFE poteva sostituire UNSAFE nel relay locale. Corretto per singolo processo. Verificare sincronizzazione degli orologi, persistenza e ordinamento fra istanze prima di attestare la copertura operativa.

Q3-RECEIPT-04, Major. Un diverso payload allo stesso istante poteva sovrascrivere lo stato osservato. Corretto sul singolo processo locale. Verificare in OAT la stabilità dei byte, la risoluzione temporale dei produttori e la coerenza fra istanze. Il confronto copre soltanto il campione corrente.

Q4-CSS-01. Riprodurre lo spostamento osservato in una visita con preload e identificare gli elementi coinvolti. Rieseguire lo script comparativo dopo aggiornamenti e verificare LCP sul campo prima di attestare i Core Web Vitals.

Q4-LAYOUT-02, Major. Con consegna HTML parziale, spostamento orizzontale di 242 px sulla home desktop riprodotto e corretto in tre motori. Il caso mobile Q4-CSS-01 resta distinto e aperto. Da misurare la stabilità sul campo.

Q4-LAYOUT-03, Major. Con HTML interrotto dopo il titolo, la scena Allsky già visibile scendeva di 661 px a 390 px. Corretto nella prova locale. Restano la misura sul campo e l’attribuzione del campione storico Q4-CSS-01.

Q5-ALLSKY-01, Major. Una risposta tardiva poteva cambiare la ripresa durante la pausa. Corretto su entrambe le pagine e verificato in tre motori con immagini locali. Restano le prove manuali con tecnologie assistive e dispositivi reali.

Q5-KEY-04, compatibilità. WebKit automatizzato saltava i sei link introduttivi della home. Corretto in laboratorio. Verificare su Safari reale con le preferenze di navigazione da tastiera e VoiceOver.

Q3-ROADMAP-02, Major. Con aggiornamento manuale la testata poteva restare al pacchetto precedente e la home accettava il 137%. Corretto in laboratorio con tre motori. La validazione del browser non verifica la provenienza né sostituisce la generazione governata della roadmap.

Q3-ROADMAP-03, Major. Con 45 completati su 50 la home accettava il 99%. Correzione verificata su tre motori locali. Eventuali nuovi stati o cambi di arrotondamento nel generatore richiedono il corrispondente aggiornamento del lettore e dei test.

Q5-PDF-03. Il validatore accettava anche la numerazione illeggibile della prima prova. Conservare il confronto visivo. Q5-PDF-01 Major resta aperto sui PDF pubblicati. Verificare anche la lettura assistita prima di proporre la sostituzione.

Q5-PDF-04. Il protocollo di Chrome ha restituito solo i comandi e il contenitore del PDF nel tentativo su audit-v11. Verifica assistita ancora necessaria per annunci di titoli, celle, link e cambi pagina. Q5-PDF-01 Major aperto.

Q5-PDF-05, Major per chi usa le tabelle nel visualizzatore PDF di Chrome nel campione locale. Ruoli tabellari assenti e gerarchia appiattita. Mitigazione HTML esplicitata anche nel dossier LTE. Ripetere con altri visualizzatori e lettori di schermo. Q5-PDF-01 aperto.

Q5-PDF-06, Major nel campione locale Firefox. Il visualizzatore rende le intestazioni di riga come colonne. Verificare con tecnologia assistiva le associazioni e gli eventuali annunci ripetuti dei link. HTML disponibile per tutti i 31 documenti. Q5-PDF-01 aperto.

Q5-PDF-07. Verificare in Firefox con interfaccia visibile il passaggio dall’ultimo link ai controlli del browser. Il comportamento osservato senza interfaccia si ripete anche nel controllo HTML. Restano aperte le associazioni delle celle e la lettura assistita.

Q5-PDF-08. Anche con interfaccia grafica il controllo automatico su due link HTML si ferma come tre PDF. Il passaggio ai comandi nativi richiede ancora verifica interattiva. Il percorso HTML pubblicato consente uscita e ritorno sul riferimento finale negli otto casi.

Q4-FONT-01. Corretto lo scorrimento orizzontale della home senza script a 390 px. Il carattere effettivo dipende dalle installazioni locali. Controllare anche dispositivi reali e misure sul campo. Nessuna deduzione sul raggiungimento degli obiettivi LCP.

Q4-NAV-02. La forma HTML delle voci dipende da Material. Ripetere confronto integrale, dimensioni e istantanee ARIA dopo aggiornamenti del tema. Tempi di laboratorio variabili e Core Web Vitals sul campo aperti.


Q5, 19 dicembre. Dopo #822–824 la verifica CI ha rilevato due tabelle TerB senza nome e intestazioni di riga. Aggiunte le associazioni per cronologia SMS e consumi SIM2 senza cambiare i valori. Su otto pagine LTE, 40 tabelle controllate per motore in Chrome, Firefox e WebKit. TerB ha quattro tabelle, otto intestazioni di colonna e sedici di riga. Dopo #825 è stata aggiunta la quinta tabella TerB sui cicli SIM. Il generatore riconosce le colonne anche quando cambia l’orario del backup. Controllate ora 41 tabelle per motore, 12 intestazioni di colonna e 18 di riga su TerB. Ripetere test-bkl050-table-scroll.cjs sulla build Pages. Q10 aperta.


Q5-LTE-96, 19 dicembre. Sei tabelle prive di associazioni e otto righe con priorità ripetute corrette in HTML. Il controllo automatico rileva le nuove pagine Markdown LTE. Verificare anche la lettura assistita. La posizione del controllo dipende dal markup del footer Material, controllato nei test.


Q5-97, 19 dicembre. Cinque tabelle corrette. Il riconoscimento dipende dalle intestazioni generate. Riesaminare il test al cambio di schema e verificare la lettura assistita.


Q3-98, 19 dicembre. Un aggiornamento privo di una scheda KPI sostituiva i dati validi. Corretto il controllo strutturale. I cambi di schema richiedono ricaricamento e revisione del test. La versione HTML da sola non prova provenienza, ordine temporale o correttezza dei valori.


Q3-99, 19 dicembre. Il confronto dipende dal formato delle schede, dagli aggregati con denominatori positivi e da un caso storico al confine della finestra. Riesaminare variazioni di schema o nuovi scarti sulla base dei log. Resta aperto Q3-RAW-01.


Q3-100, 19 dicembre. Chiarito il significato delle medie parziali e della finestra del catalogo. Il test copre conteggi, zero e assenze. Resta la prova con tecnologia assistiva su dispositivo reale.


Q5-101, 19 dicembre. Risolto il dettaglio delle ore disponibile solo al passaggio del mouse. La verifica del refresh dipende dalla corrispondenza tra titoli delle barre e schede. Resta la prova vocale reale.


Q9-102, 19 dicembre. Eliminata la richiesta superflua per viste allineate su push. Pubblicazioni concorrenti per altre cause restano possibili. Verificare sempre compare sul commit pubblicato e usare il controllo manuale se assente.


Q3-RAW-01, 19 dicembre. Ancora Major. I 21 RAW difformi corrispondono a 15 contenuti distinti attesi. Nessun recupero tramite ricerca diretta degli oggetti Git. Servono originali con provenienza verificabile o decisione formale sul trattamento storico. Nessuna riscrittura.


Q3-RAW-01, 19 dicembre. Il contenuto atteso risulta disponibile in due checkout con conversione automatica attiva, dipendenti dallo stesso archivio. Restano aperti la provenienza e il trattamento governato degli scarti storici. Major invariato.


Q3-RAW-01 Major, 19 dicembre. Recupero tecnico simulato con successo. La sostituzione di 21 file attiva correttamente il controllo storico. Provenienza indipendente e decisione sul trattamento restano aperte.


Q5-106, 19 dicembre. Corretto lo sconfinamento del testo dei profili lunghi in prova sintetica. Q5-PDF-01 Major aperto per struttura semantica dei PDF e prove assistite. Segnalibri e lingua non dimostrano il rispetto di PDF/UA.


Q5-107, 20 dicembre. Il confronto limitato alla prima riga del profilo PHD2 dava falsi negativi sui valori lunghi. Corretto e coperto con test multipagina. Q5-PDF-01 rimane Major per la struttura dei documenti.


Q4-108, 20 dicembre. Il filtro dipende dai marcatori degli strumenti e dalla sequenza Material. Riesaminare il gruppo quando si introducono nuove funzioni sulla home. Resta aperto LCP mobile, senza stime di campo.


Q4-109, 20 dicembre. Verificare i selettori e i marcatori a ogni nuovo componente home. Firefox mostra larghezze variabili del menu durante ridimensionamenti consecutivi anche con due copie identiche. Resta da verificare su dispositivi reali.


Q5-110, 20 dicembre. La variazione Firefox Q4-109 ha interessato solo elementi nascosti nella ripetizione A/A. Rimangono prove con dispositivi reali, preferenze di navigazione Safari e tecnologie assistive. Material locale 9.7.7 e Pages 9.8.3 richiedono verifica dopo pubblicazione.


Q5-111, 20 dicembre. Rimossa la deroga WebKit dal test dei report. Confermare su Safari reale e con lettore di schermo. Il percorso fino al PDF non qualifica la struttura del file storico.


Q5-112, 20 dicembre. Ripetere le verifiche di navigazione su Safari reale con tecnologie assistive. Aggiornare le attese del test se varia il catalogo dei quattro PDF storici.


Q5-113, 20 dicembre. La prova di focus sulle alternative LTE non verifica le destinazioni esterne. Restano da provare Safari e la lettura vocale su dispositivi reali.


Q7-114, 20 dicembre. Riesaminare le cinque eccezioni HTML quando cambia il catalogo. Il confronto URL non verifica lastmod, indicizzazione effettiva o direttive HTTP di ogni pagina.


Q7-115, 20 dicembre. Il modello sitemap personalizzato richiede verifica dopo aggiornamenti MkDocs. Prima di reintrodurre lastmod, considerare anche dati incorporati e contenuti generati, definire una fonte attendibile e aggiornare i test.


Q7-116, 20 dicembre. In caso di modifica di search.exclude riesaminare le tre eccezioni storiche e i test. La corrispondenza delle destinazioni non misura la pertinenza dei risultati.


Q7-117, 20 dicembre. Le query sintetiche sono un campione editoriale. Riesaminare le attese quando cambia il catalogo. Telemetria comprende diversi sistemi e rimane una ricerca esplorativa.


Q7-118, 20 dicembre. EAGLE Health e telemetria AllSky non riportano Status nel primo gruppo. Distinguere le ricerche sul progetto dalle richieste di dati correnti prima di cambiare i pesi.


Q4-119, 20 dicembre. Se si aggiungono componenti dinamici alla home o si cambia versione di roadmap.js, riesaminare marcatori e lista script. Restano necessari i dati di campo.


Q6-120, 20 dicembre. Il messaggio alternativo dipende dalla dicitura italiana iniziale di Material. Verificarlo dopo aggiornamenti del tema o della lingua. Il 503 simulato resta segnalato da Material. La mappa richiede che il sito sia raggiungibile. Verificare su dispositivi fisici con tastiera virtuale e lettore vocale.


Q6-121, 20 dicembre. Verificare nuovamente le soglie 60 em e 62.01 rem al cambio di tema. Restano le prove su dispositivo fisico e con lettore di schermo.


Q6-122, 20 dicembre. Prova con tastiera fisica emulata. Verificare anche la tastiera virtuale su dispositivo reale e la lettura delle voci estese. La prova copre il primo risultato e il riepilogo delle altre occorrenze.


Q2-123, 20 dicembre. Allineare HEADINGS quando cambia intenzionalmente il titolo di una delle quattro pagine. Il campionamento post-deploy non rileva interruzioni tra due esecuzioni.


Q7-124, 20 dicembre. Sedici destinazioni dipendono dal ramo codex/bkl-049-f0. Prima di archiviarlo o rimuoverlo ricontrollare le citazioni. La presenza di un run non garantisce la conservazione dei suoi artefatti.


Q7-125, 20 dicembre. Otto risposte esterne non conclusive, 18 esclusioni e cinque frammenti di codice da verificare nella vista dinamica. Ricontrollare AAVSO e gli altri riferimenti con il responsabile dei documenti prima di eventuali sostituzioni. Dettagli nel rapporto SEO.


Q7-126, 20 dicembre. Riferimenti dinamici di Q7-125. Sezione Allsky corretta, quattro file GitLab riscontrati via API. Rimane il controllo dello scorrimento nella vista GitLab dopo HTTP 403. Alla prossima revisione del dossier F0 usare la riga 88 di SigningKeysGUI.js.


Q3-127, 20 dicembre. Q3-RAW-01 resta Major. Se cambia la baseline autorizzata, riesaminare insieme le note dei tre report, la nota di indice, il riepilogo Q3 e i relativi test. I PDF storici restano invariati.


Q5-128, 20 dicembre. Senza script il contenitore resta raggiungibile anche quando la tabella entra nello schermo. Con script il controllo si adatta alla larghezza. Restano le prove fisiche e vocali. Verificare separatamente il lieve superamento del capitolo 27 senza script, 323 px in Chrome e 322 in WebKit a 320 px.


Q5-129, 20 dicembre. Superamento del capitolo 27 segnalato in Q5-128 risolto a 320 px. Verificare di nuovo la soglia di quattro colonne dopo modifiche alla larghezza minima del tema. Senza script resta possibile una fermata Tab anche quando la tabella entra su schermi larghi.


Q5-130, 20 dicembre. Scansione completa locale con Chrome senza script. Ripetere sulla baseline finale. La larghezza del documento non dimostra che ogni componente sia leggibile o privo di tagli. Restano le prove vocali e fisiche.


Q5-131, 20 dicembre. Restano la verifica vocale e la distinzione tra archivio e vista corrente nelle revisioni future. Non dedurre la causa delle differenze dai soli dati pubblicati.


## BKL-050 Q3, 20 dicembre 2026, incremento 132

Rischio di confondere i byte Git con quelli della copia di lavoro. Per 27 metriche successive alla riconciliazione di ottobre le impronte della ricevuta coincidono soltanto dopo ricostruzione CRLF in memoria. Per le prossime ricevute registrare separatamente gli hash dei blob e dei file di lavoro. Q3-RAW-01 rimane aperto.


## BKL-050 Q3, 20 dicembre 2026, incremento 133

La ricerca generica dei campi start ed end nel consolidatore trova anche gli estremi SQM. Prima di cambiare il denominatore, definire e versionare la fonte temporale del KPI per mantenere confrontabili le serie. Il test indipendente verifica estremi, durata e diciture.


## BKL-050 Q3, 20 dicembre 2026, incremento 134

Il controllo di coerenza interna non rileva valori errati replicati in tutte le rappresentazioni. Mantenere il confronto indipendente con i CSV e la verifica della pubblicazione.


## BKL-050 Q5, 20 dicembre 2026, incremento 135

La scansione statica dei media non copre URL costruiti a runtime, provider esterni o tutte le API. Riesaminare i flussi in esercizio prima del giudizio finale sulle tracce audio e sui contenuti sincronizzati.


## BKL-050 Q5, 20 dicembre 2026, incremento 136

Le prove simulate coprono tre viste su tre motori. Rimangono da verificare la sequenza MJPEG effettiva e la corrispondenza tra alternative e informazioni visive in esercizio.


## BKL-050 Q5, 20 dicembre 2026, incremento 137

Q5-RESIZE-01 corretto nel menu della roadmap. Il controllo sintetico di dimensioni e navigazione va integrato con zoom nativo e ispezione delle sovrapposizioni.


## BKL-050 Q5, 20 dicembre 2026, incremento 138

Il titolo della roadmap supera il doppio al 300% nel campione Chromium. Estendere il confronto ad altri motori e controllare visivamente il contenuto dei singoli componenti.


## BKL-050 Q5, 20 dicembre 2026, incremento 139

Q5-RESIZE-02 corretto nella testata mobile. Restano da verificare i titoli contestuali durante lo scorrimento e gli altri motori con zoom nativo.


## BKL-050 Q5, 20 dicembre 2026, incremento 140

Q5-RESIZE-03 corretto per i titoli contestuali. La verifica del dialogo su schermo tattile fisico e con lettore vocale resta aperta.


## BKL-050 Q3 e Q5, 20 dicembre 2026, incremento 141

Q3-CHAT-01 e Q5-CHAT-01 corretti sul client e verificati con risposte simulate. Restano da verificare la lettura vocale e il percorso autenticato reale.


## BKL-050 Q5, 20 dicembre 2026, incremento 142

Q5-FILE-01 corretto sul modulo fotografico. Restano da verificare la lettura vocale e gli errori restituiti dal servizio reale. Il test dei limiti non misura le prestazioni di trasferimento.


## BKL-050 Q5, 20 dicembre 2026, incremento 143

Q5-FILE-02 corretto nel browser. Mantenere allineate le regole del modulo con quelle del servizio fotografico. Resta aperto il collaudo con identità reale e tecnologie assistive.


## BKL-050 Q3 e Q5, 20 dicembre 2026, incremento 144

Q3-PHOTO-01 e Q5-PHOTO-03, severità Major per il rischio di confermare una selezione diversa da quella esaminata. Corretti nel client e verificati con operazioni simulate. Nessuna evidenza di esposizione effettiva nella prova. Resta il collaudo integrato con account autorizzato.


## Conflitto di revisione fotografica

BKL-050, incremento 145 del 20 dicembre 2026. Q3-PHOTO-02, rischio di ripetere una richiesta obsoleta. Corretto nel client e verificato con servizio simulato. Rimane il collaudo con identità autorizzata. [Prove sintetiche](evidence/BKL-050-PHOTO-CONFLICT-2026-12-20.json).


## Accesso negato al modulo fotografico

BKL-050, incremento 146 del 20 dicembre 2026. Q3-PHOTO-03. Vista privata persistente dopo un 403 corretta nel client. Nessuna prova di accesso indebito reale. Il controllo scatta alla risposta del servizio. Restano da verificare la scadenza senza richieste e il provider reale. [Prove sintetiche](evidence/BKL-050-PHOTO-SESSION-2026-12-20.json).


## Scadenza della sessione fotografica

BKL-050, incremento 147 del 20 dicembre 2026. Q3-PHOTO-04. Scadenza senza richiesta e risposta tardiva verificate in simulazione. Restano sospensione reale, scarto orologio, accesso effettivo e operazioni lunghe. Il controllo locale non rileva da solo una revoca anticipata. [Prove sintetiche](evidence/BKL-050-PHOTO-EXPIRY-2026-12-20.json).


## Rinnovo durante il trasferimento

BKL-050, incremento 148 del 20 dicembre 2026. Q3-PHOTO-05. Corretto il mancato rinnovo durante una richiesta in corso. Prove con risposta ritardata e rinnovi multipli superate. Restano trasferimenti reali prolungati, provider reale e sospensione del dispositivo. [Prove sintetiche](evidence/BKL-050-PHOTO-TRANSFER-2026-12-20.json).


## BKL-050 Q2 e Q3, 21 dicembre 2026, incremento 151

Q2-FEED-01. Episodio 503 sul riepilogo della home il 18 dicembre. Risorsa disponibile nei controlli successivi, causa e durata indeterminate. In caso di ricorrenza confrontare orari, risorse e deploy tramite le righe BKL050_JSON_GET. [Evidenza](evidence/BKL-050-FEED-OBSERVATIONS-2026-12-21.json).


## BKL-050 Q3, 21 dicembre 2026, incremento 152

Q3-HOME-503. Corretto il problema di visualizzazione che rendeva indisponibile anche la sezione indipendente. Nove prove locali superate. Rimane distinto Q2-FEED-01 sulla causa del 503 storico. [Prove](evidence/BKL-050-HOME-ISOLATION-2026-12-21.json).


## BKL-050 Q3, 21 dicembre 2026, incremento 153

Q3-SESSION-01, Major per il rischio di attribuire misure a sessioni impossibili nei dati sintetici. Corretto sui tre percorsi esaminati. I 27 identificativi pubblicati superano il controllo. Ripetere sul catalogo finale. [Prove](evidence/BKL-050-SESSION-DATES-2026-12-21.json).


## BKL-050 Q5 e Q8, 21 dicembre 2026, incremento 154

Risolta la lacuna del test sulle associazioni di riga e colonna. [Prove con alterazioni controllate](evidence/BKL-050-PDF-TABLE-HEADERS-2026-12-21.json). Q5-PDF-01 resta Major sui documenti pubblici. Nessun PDF originale modificato.


## BKL-050 Q3-WX-01, 21 dicembre 2026

Major aperto. Recuperare un riepilogo verificabile per il 15 dicembre 2026 e confrontarlo con la sorgente EAGLE prima del ripristino. Verificare separatamente il publisher installato e la lettura Android in assenza della notte. [Evidenza](evidence/BKL-050-CLOUDWATCHER-2026-12-21.json).


## BKL-050 Q3-WX-01, prova di recupero del 21 dicembre

Disponibile la [verifica in sola lettura](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#recupero-offline-cloudwatcher). Restano necessari una copia stabile del CSV di origine e il riscontro della provenienza. Il recupero di agosto non chiude il Major di dicembre.


## BKL-050 Q5-PDF-01, 21 dicembre 2026

Il perimetro sale a 33 PDF. La trascrizione SMS aggiunge un percorso HTML. Restano da verificare manualmente contrasto, riconoscibilità dei collegamenti e ordine di lettura assistita degli schemi. Il PDF di riferimento resta privo di struttura. [Risultati](evidence/BKL-050-SMS-2026-12-21.json).


## BKL-050 Q5-PDF-01, trascrizioni UPS

Disponibile anche la [trascrizione del collaudo](../operations/collaudo-powerwalker-vevor.md). Verificata la sottolineatura dei collegamenti in entrambe le alternative UPS. Restano contrasto da controllare manualmente, lettura assistita, accessibilità dei PDF originali e verifica di equivalenza sul dispositivo reale.


## BKL-050 Q5, indice delle alternative UPS

Corretto il contrasto insufficiente della voce attiva in tema scuro nelle due pagine misurate. [Misure e limiti](BKL-050-PDF-ASSESSMENT-2026-12-17.md#contrasto-delle-alternative-ups). Restano aperti Q5-PDF-01 e la verifica assistita.


## BKL-050 Q5-PDF-01, 22 dicembre 2026

[Due prototipi UPS](BKL-050-PDF-ASSESSMENT-2026-12-17.md#prototipi-ups-con-struttura-logica) coprono anche le celle da compilare. Il superamento del profilo automatico riguarda le copie di prova. Restano aperti la verifica assistita e il trattamento dei documenti pubblicati.


## BKL-050 Q5-PDF-01, lettori del 22 dicembre

Le 33 copie di laboratorio non garantiscono da sole la navigazione tabellare nei lettori provati. Conservare i collegamenti alle alternative HTML. [Confronto dei lettori](BKL-050-PDF-ASSESSMENT-2026-12-17.md#lettori-dei-prototipi-pdf). Verificare su lettore di schermo le intestazioni di riga e il passaggio oltre l'ultimo collegamento.


## Q3-ANDROID-01 aperto al 30 dicembre 2026

Il 30 dicembre 2026 il controllo Q3-ANDROID-01 ha trovato nei due pacchetti locali archiviati come 0.2.15 (17) il campo rain_condition assente per 33 notti e altri scostamenti per sei di queste. Il 14 agosto la massima nel dato incorporato vale 999 invece di 36,8 °C. La pubblicazione registrata il 28 dicembre non dimostra quali byte Google Play abbia consegnato o quali valori siano apparsi sul dispositivo.

[Confronto delle due coppie](evidence/BKL-050-ANDROID-RECHECK-2026-12-30.json) con 33 notti da CSV sul catalogo pubblico di 288 notti. Candidato isolato allineato. Restano integrazione autorizzata, prova dei pacchetti finali e verifica sul dispositivo con e senza rete, anche dopo aggiornamento con cache precedente.


## Q2-HOME-01, 30 dicembre 2026

Secondo episodio osservato sulla home, esecuzione 52794354528 tentativo 1. Recupero confermato sullo stesso commit. Il difetto del comando con modulo mancante ha una correzione verificata in simulazione. Resta da isolare la causa in produzione tramite i contatori e lo stato del modulo descritti nel [rapporto Q2](BKL-050-SECURITY-ASSESSMENT-2026-12-17.md).


## Q5-PDF-01, lotto esterno r6 del 30 dicembre 2026

Corretta la scelta delle otto intestazioni di riga delle azioni LTE. Il controllo per posizione integra i conteggi aggregati. Il debito sui 33 PDF pubblicati resta aperto fino alla revisione e accettazione delle alternative. [Prova di laboratorio](BKL-050-PDF-ASSESSMENT-2026-12-17.md).
