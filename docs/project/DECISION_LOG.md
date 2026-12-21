# Decision Log

## BKL-050 — decisione Owner, 17 dicembre 2026

Il mandato autorizza esplicitamente l’avvio anticipato di assessment, audit, test, preparazione e correzioni indipendenti. Gate finale invariato, Authority NONE. [Piano operativo Q1–Q10](BKL-050-OPERATIVE-PLAN-2026-12-17.md).


Decisione tecnica Q5: dichiarare it-IT nei PDF futuri e verificare con test sintetico; conservare gli originali storici. La struttura semantica richiede una soluzione separata. [Dossier PDF](BKL-050-PDF-ASSESSMENT-2026-12-17.md).

Q4: derivato web del logo originale, misure Lighthouse prima/dopo; preservare ricerca completa fino a verifica di una strategia compatibile. Q5: ruoli group per etichette di contenitori, senza modifiche operative.

Q5: estendere lo shrink del titolo al breakpoint del vero header mobile per text spacing; verifica 16/16. Q6: mantenere la configurazione sticky Material dopo esperimento WebKit negativo; difetto tracciato. Q7: descrizioni delle pagine prioritarie, valutazione separata delle pagine legacy e S4.

Q5: preservare byte storici e migliorare semantica HTML nel build hook; generatore indice mantiene metadata. Prototipo Chromium tagged sintetico con struttura e scope verificati; migrazione del generatore richiede validazione e compatibilita.

Q2: policy documento CSP base-uri e object-src none, referrer esplicito, gate HTML/browser; header HTTP effettivi e framing restano distinti. Correzione del tipo `array<object>` come codice Markdown senza modificare il modello. Q5: screening EAA da confermare al gate finale.

Q5: limitare il profilo PDF/UA alla fixture di laboratorio. Nessuna riscrittura dei report o modifica alla pipeline produttiva. Q4: conservare le misure sintetiche separate dai dati di campo.

Q5, 17 dicembre. Sperimentazione solo su copie locali derivate da HTML. La mappatura Strong → Span e la struttura LBody sono specifiche della versione testata di Chromium. Prima di ogni adozione verificare enfasi, lettura, semantica e fedeltà dei contenuti.

Q3, 17 dicembre. Il confronto esatto usa i blob Git e i manifest della stessa revisione. Ricostruire CRLF in memoria serve solo a diagnosticare la discrepanza. Preservare file e manifest storici. Ogni eventuale ripristino delle evidenze richiede una decisione separata e una verifica di provenienza.

Q5, 17 dicembre. Il pannello Esplora usa dialog modale nativo con ritorno al comando di apertura. Verificare sempre scorrimento e ciclo completo in entrambi i sensi. Q3, il confronto di ricalcolo isola il solo campo generated_at tra le due prove. Nessuna autorizzazione a sostituire i RAW.

Q4, 17 dicembre. Usare no-cache per rivalidare la copia HTTP del solo indice MkDocs. Restano no-store per i dati scientifici e il caricamento forzato. Riutilizzare i campi normalizzati per identità di oggetto e restituire copie indipendenti delle parole chiave. Nessun cambiamento alle regole di ranking.

## N.I.N.A. — assestamento aggiornato, 8 dicembre 2026

C8 2 s e Skywatcher Copy 1 s, dai precedenti 3 s; esposizioni e altre impostazioni invariate. Backup preventivo privato su J: con CRC PASS e readback completo PASS: due profili conformi ai preparati, altri 15 file byte-identici. TEST attivo preservato; nessun caricamento dei profili o azionamento. **Collaudo sul cielo da effettuare**, senza precisione o risparmio temporale misurati. [Stato, backup e rollback della sola riduzione](../operations/nina-autofocus-platesolver-2026-12-08.md#aggiornamento-autorizzato-dellassestamento-8-dicembre-2026).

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

## BKL-051 — consegna degli errori HTTP, 15 ottobre 2026

Riutilizzare la chiusura half-close e lo scarto limitato per tutti i rifiuti del
gestore, mantenendo i controlli di accesso e senza interpretare o ripetere i dati
scartati. Fallimento postmerge PR601 conservato; gate del successore separati.
[Motivazione e rollback](BKL-051-S1-REJECTED-HTTP-RESPONSES-2026-10-15.md).

## BKL-051 — rifiuto delle prove WCS vuote, 15 ottobre 2026

Il verificatore candidato distingue stato terminale e prova del confronto
geometrico: proprietà JavaScript mancanti o oggetti vuoti non valgono come
coordinate. Richiedere tre sonde native finite e coincidenti senza tolleranze
scientifiche inventate, nuovi avvii o modifica delle ricevute storiche.
[Motivo, prove e rollback](BKL-051-S1-WCS-COPY-EVIDENCE-2026-10-15.md).

## Copertura temporale di guida — integrazione candidata 15 ottobre 2026

Metodo versionato da intervalli LIGHT N.I.N.A. e campioni PHD2 sul clock locale condiviso, con provenienza SHA-256 e missingness esplicita. Catalogo 1.5 con campo additivo e aggiornamento automatico dopo importazione; F4/F5 sperimentali, nessuna nuova authority. [Metodo, audit, limiti e rollback](HANDOVER_2026-10-15-GUIDING-TEMPORAL-INTEGRATION.md). Il risultato preliminare sulla presenza degli orari non è una misura pubblicabile senza i controlli di coerenza.

## BKL-051 — scadenza locale e richieste incerte, 15 ottobre 2026

Prima di HTTP o di un nuovo intento richiedere oltre 30 secondi residui sulla scadenza dichiarata dalla credenziale Google. È un controllo preventivo del browser, senza attestazione d'identità o sostituzione delle verifiche server. Disconnessione locale e nuovo accesso esplicito; richieste incerte preservate e nessun reinvio automatico. [Prove e confine](BKL-051-OWNER-SESSION-EXPIRY-2026-10-15.md).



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


## BKL-051 — conservare il registro preesistente, 15 ottobre 2026

Dopo il rifiuto HTTP400 della prova reale, conservare registro, worker e backup storici. La correzione tecnica candidata permette un riferimento opaco esplicito di configurazione, senza percorso arbitrario, fallback automatico o adozione dello stato altrui. Assenza del parametro conserva il contratto precedente. L’uso operativo richiede una proposta distinta; non estende il consenso alla precedente immagine. [Dettagli](BKL-051-CONTROL-STATE-ISOLATION-2026-10-15.md).

## Importazione sessioni — recupero del 15 ottobre 2026

Correzione richiesta Owner: separazione calibrazione/LIGHT nell'analizzatore e
promozione del pacchetto su main corrente con merge limitato, SHA-256, retry
concorrenza e nessun force push. Analisi solo dopo promozione su main. Sessione
14–15 ottobre da recuperare dal ramo upload conservato; zero errori nella
riproduzione corretta, gate di rilascio e riscontro pubblico da attestare nella PR.
[Diagnosi, contratto, prove e rollback](HANDOVER_2026-10-15-SESSION-IMPORT-RECOVERY.md).


## BKL-051 — piano e scheda del caso, 15 ottobre 2026

Conservare separati copertura tecnica, qualificazione, revisione dichiarata e validazione scientifica. Collegare piano, tentativi ed evidenze con versioni e impronte; importatori passivi e nessun replay implicito. Contesto sintetico separato dal caso. Enumera i test Python come moduli qualificati per evitare lo shadowing di `queue`; nessuna modifica della coda applicativa. [Componenti, prove, gate residui e rollback](BKL-051-PLAN-CASE-WORKSPACE-2026-10-15.md).


## Planner: correzione delle tracce numeriche — 14 ottobre 2026

Su richiesta Owner, la policy advisory F9 1.3 distingue i residui fino a 1e-12 mm dalla pioggia positiva superiore a tale tolleranza. Il valore originale resta nella projection; cielo, tabella, semafori, fattori meteo e finestre usano la medesima normalizzazione. La ri-derivazione non rinnova gli orologi del forecast. Ore indeterminate, pioggia debole e altri vincoli restano bloccanti; nessuna modifica della Safety o di BKL-032. [Handover, evidenze e rollback](HANDOVER_2026-10-14-PLANNER-NUMERICAL-PRECIPITATION.md).

## Integrazione TVCC interna pubblica — 14 ottobre 2026

Richiesta Owner: ripresa interna pubblica, senza audio, tramite ponte privato RTSP e proiezione JPEG/MJPEG HTTPS. Vista Interno manuale o automatica con badge OPEN; freshness e rimozione del video indipendenti dalla telemetria. Nessun comando o Safety Authority. Configurazione autenticata esclusa dal repository. [Contratto e rollback](../developer/dome-camera-public-relay.md), [handover e limiti della verifica](HANDOVER_2026-10-14-PUBLIC-DOME-CAMERA.md). La ricevuta della PR deve attestare separatamente installazione e collaudo reale; nessun package scientifico viene promosso da questa integrazione.

## 14 ottobre 2026 — consumer di catena e fonte unica del brand

Correzione di presentazione entro AP-013/AP-014/DSGP-SOL-001: associare pubblicazioni tramite ID esatto Owner, proiettare Transfer dal manifest documentale e byte reali, rileggere catalogo/gallery/pacchetti ogni 60s visibili e manualmente, aggregare Mission Control con denominatori e distinguere baseline AP-013/storico dai dispositivi presenti. PNG Owner copiato invariato e ridimensionato via CSS comune. Non introduce ADR, authority, nuova pubblicazione astronomica o modifica runtime. PR587–589 consegnate; [decisioni, limiti e ricevute](../releases/2026-10-14-session-lineage-and-brand.md). Questo aggiornamento registra fatti del portale e non sostituisce le decisioni dei package seguenti.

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

## 2026-10-09 — schede locali TNS/VSX nello scope reporting approvato

Schede private API/CLI per categorie dichiarate, senza schema provider, mapping ID o readiness attestati. Richiesta SHA fissata/registro verificato, precisione e unknown conservati; nessuna nuova authority, dipendenza, policy, architettura o invio. PR536 rilasciata e post-merge verificata. [Dossier](BKL-051-S1-TNS-VSX-REVIEW-2026-10-09.md).

## 2026-10-09 — anteprima CBAT locale nello scope reporting approvato

Incremento locale ASCII per possibile nova dichiarata, senza nuova authority, architettura, policy, dipendenza o invio. Null e precisione conservati, classificazione e controlli non attestati; nessuna discovery dedotta. PR534 rilasciata e refunc pubblico acquisito privatamente; semantica del rumore completa e risposta IRSA ancora non attestate. [Dossier](BKL-051-S1-CBAT-NOVA-PREVIEW-2026-10-09.md).

## 2026-10-09 — export ADES locale e comunicazione IRSA

Incremento nello scope reporting già approvato: anteprima privata, nessun invio astronomico, nuova policy o decisione strutturale. Owner autorizza un solo nuovo messaggio IRSA rumore/provenienza: invio completato e ricevuta privata conservata; calibrazione IRSASD-21929 separata. Validazione scientifica e accettazione BKL-051 non acquisite. [Dossier](BKL-051-S1-MPC-ADES-PREVIEW-2026-10-09.md).

## 2026-10-08 — BKL-051 evidenze di misura proposte, senza policy operativa

Riconciliate le prove private posteriori alla PR #501 e preparata un’ispezione offline delle evidenze, con nove nuovi test (24 complessivi). [Dossier e residui](BKL-051-S1-MEASUREMENT-EVIDENCE-2026-10-08.md), [handover](HANDOVER_2026-10-08-BKL051-MEASUREMENT.md). Non è una nuova decisione Owner su soglie o trasporto: ADR-020 rimane direction-only, S1/S2 aperte, S3 parziale. Due aperture pubbliche difettose/sature vengono rifiutate localmente; le restanti non diventano misure validate. Sorgenti raggruppate richiedono trattamento separato, nessun default di produzione promosso. Nessuna fotografia o dettaglio privato pubblicato. Consegna subordinata a CI/review/merge/post-merge; P6/F4/F5/BKL-050/S10/Safety invariati.

## Aggiornamento corrente — 7 ottobre 2026

P6 accettata operativamente dall’Owner il 7 ottobre 2026 con tutti i limiti del dossier, dopo collaudi reali e HOO completato. [Chiusura](BKL-049-EXT-PIAI-P6-CLOSURE-2026-10-07.md); [handover corrente](HANDOVER_2026-10-07-P6-CLOSURE.md). BKL-051 è il prossimo package approvato, preparazione S1; sviluppo subordinato alla consegna P6 verificata nella PR #499. Nessun modulo implementato o runtime attivato. F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; S10 e Safety invariati. Le sezioni precedenti sono snapshot storici, superati soltanto nei perimetri della chiusura accettata.


## 2026-10-02 — Actual Owner login verified before photo procedure activation

After PR #475 exact merge-SHA checks and actual Pages publication, the Google
button used the existing authenticated Owner browser session. The deployed
service accepted readonly archive retrieval and the UI displayed "Accesso Owner
verificato"; uploads and archive actions remained disabled throughout the staged
test. No token was extracted or persisted. This satisfies the actual Owner-login
gate for the separately reviewed enabling configuration. Final deployed browser
OAT uses labelled synthetic inputs only; real scientific files are not migrated,
uploaded or accepted by inference. The previous exact resource/cost approval and
authority boundaries remain unchanged.

## 2026-10-02 — Owner authorizes exact photo ingestion runtime and costs

After the reviewed source/portal release (PR #474) and concrete resource/cost
proposal, the Owner answered "Approvo" to activating the dedicated Google Cloud
service, identity, two private versioned buckets and Artifact Registry in
europe-west1, with usage-based costs and no automatic hard spending cap.
This is a new bounded grant; it does not broaden the earlier one-JPEG grant.
Deployment and real AV/GCS recovery tests use synthetic inputs only. The staged
portal permits Google login and readonly archive verification while uploads and
archive mutations remain disabled until actual Owner login OAT and reviewed
activation. No credentials are extracted or persisted for acceptance evidence.
See `SCIENTIFIC-PHOTO-RUNTIME-ACTIVATION-2026-10-02.md`. No science-file migration,
AP-014 promotion, scientific-quality inference or BKL-043/device mutation occurs.

## 2026-10-02 — Owner approves guided session photo and workflow ingestion

The Owner approved the complete guided upload proposal and clarified that the
initial manual procedure is reserved to the Owner. The successor implementation
links multiple already-imported sessions, retains originals and workflow exports
privately, provides review/private-save/publication/version/withdrawal actions,
and removes the M31/M42/NGC7000 examples from the visible gallery at the Owner's
explicit request. Association to the analytics catalogue is Owner-declared; it
does not silently grant AP-014 registry admission or scientific quality. Legacy
F2 contract/dry-run and BKL-049 exact publication profiles remain unchanged.
The independent runtime/resource proposal is
`infrastructure/scientific-photo-ingestion/deployment-plan.json`; new paid cloud
resources and live deployment need an exact Owner decision under DSG-AEM-001
section 5. No old one-JPEG IAM/budget grant is broadened by inference. Source/UI
delivery is governed separately from runtime acceptance. BKL-043 is untouched.


## 2026-10-02 — Owner removes automatic gallery expiry

The Owner explicitly requested removal of the expiry after clarification of its effect. The same approved real BKL-049 image/version/workflow and public fields now remain visible until explicit withdrawal. A new source-bound private selection V3 and public collection V2 represent null expiry; old timed approvals and collections keep their historical rules. No new public content, cloud grant, image processing or scientific-quality promotion is authorized. Exact current authority, revision and selection checks remain enforced. This supersedes the 24-hour display condition in the earlier release/closure entries, while preserving their evidence.

## 2026-10-02 — BKL-049 bounded closure after real gallery OAT

BKL-049 is CLOSED / ACCEPTED for the bounded available-history archive and exact gallery linkage. Separate real external registration/admission, retained delivery and local restore verified; Owner-approved JPEG and 21 DECLARED process names published through PR #471, with actual desktop/mobile/keyboard/exact-link OAT PASS. PARTIAL metadata, UNKNOWN quality and incomplete execution/history remain explicit. First gallery window ends 2026-10-03 12:04:35 UTC, without renewal; JPEG public until explicit withdrawal. Closure: docs/project/BKL-049-CLOSURE-2026-10-02.md. Same-volume recovery only; no native observer, processing or device authority. The [closure matrix](BKL-049-CLOSURE-2026-10-02.md) distinguishes actual private recovery, public release and browser evidence from synthetic failure tests. This technical acceptance follows the continuing delivery mandate and the separate Owner decisions; it grants no scientific-quality, future-upload, automatic renewal or operational-device authority.

## 2026-10-02 — Exact public preview and workflow release approved

After reviewing the concrete private publication sheet, the Owner approved the exact JPEG, selected title/attribution/alternative text, all 21 exported process names without parameter values, rights confirmation, dedicated-bucket public reads and first gallery window of at most 24 hours. The separate decision does not promote scientific quality or observed execution. The original remains private. The JPEG was uploaded with a create-only precondition and its anonymously served bytes matched the approved file. Public-read scope, expiry versus media withdrawal, and release/OAT gates are recorded in the [F5 release assessment](../architecture/assessments/BKL-049-F5-External-Public-Projection-and-Publisher.md). No automatic renewal, further upload, device action or unrelated program change is authorized. BKL-049 remains open until real gallery OAT and governed closure.

## 2026-10-02 — External record acts approved separately from public release

The Owner explicitly approved both distinct private acts for the reviewed BKL-049 external revision: AP-013 registration and AP-014 admission, with the disclosed local-only retention scope. The two events and private exact F4/PXP V2 delivery were retained, independently anchored and verified after local restore. This preserves PARTIAL metadata and UNKNOWN scientific quality. No private source identifiers or byte hashes are published. The [external F5 component](../architecture/assessments/BKL-049-F5-External-Public-Projection-and-Publisher.md) requires a separate exact public field/rights/preview approval; cloud activation and real gallery OAT remain open. BKL-049 remains open.

## 2026-10-01 — Owner approves separate retrospective external metadata profile

The Owner explicitly approved the concrete BKL-049 completion proposal: a versioned external scientific record with partial metadata, day-precision acquisition evidence and nullable historical configuration validity; no fabricated planning hierarchy or DSG session. [ADR-019](../architecture/ADR-019-External-Retrospective-Scientific-Records.md) records the scope, closed fields and decisions. Asset registration and catalog admission remain distinct AP-013/AP-014 acts; external admission never asserts scientific quality ACCEPTED. The additive private implementation provides an anchored global journal and external F4/PXP V2 handoff while V1 stays unchanged. Real registration/admission, operational retention/restore acceptance, public field/rights selection, publisher and real gallery OAT remain open. No private case identifiers, scientific source values or hashes are published here. BKL-049 remains open and BKL-043 current.

| Campo | Valore |
|---|---|
| Identificativo | DSG-GOV-DEC-001 |
| Versione | 3.2 |
| Stato | Active |
| Data baseline | 19/09/2026 |

## 1. Scopo

Registrare decisioni operative, di governance e di implementazione che devono essere tracciate ma non modificano principi architetturali, authority, boundary o invarianti al punto da richiedere un ADR.

## 2. Quando usare il Decision Log

Usare questo registro per decisioni reversibili, circoscritte a processo, naming, organizzazione o implementazione, senza modifica dei contratti pubblici, dei boundary tra layer/bounded context o di safety/security authority e command model.

Creare invece un ADR quando la decisione modifica un principio architetturale, introduce o cambia un boundary, modifica contratti pubblici o compatibilità, introduce una tecnologia strutturale difficilmente reversibile, modifica authority/safety/security/data ownership o condiziona più release/capability.

## 3. Stati

- `Proposed`
- `Accepted`
- `Superseded`
- `Rejected`
- `Retired`

## 4. Registro

| ID | Data | Decisione | Motivazione | Ambito | Stato | Riferimenti |
|---|---|---|---|---|---|---|
| DLG-001 | 04/08/2026 | Il repository GitHub è la fonte autorevole; le conversazioni sono solo contesto ausiliario | Ridurre dipendenza dalla memoria e garantire tracciabilità | Governance | Accepted | `ENTERPRISE_ARCHITECTURE_CONTEXT.md` |
| DLG-002 | 04/08/2026 | Introdurre `docs/project/` come Project Governance Center | Centralizzare baseline, standard, backlog e registri senza duplicare AP/ADR | Documentation IA | Accepted | `docs/project/index.md` |
| DLG-003 | 04/08/2026 | Usare `ENTERPRISE_ARCHITECTURE_CONTEXT.md` come bootstrap di ogni nuova sessione | Prima regola di bootstrap, successivamente sostituita dal root bootstrap universale | Governance | Superseded | Superseded by DLG-010; DSG-CTX-001 resta mandatory context dopo `AI_BOOTSTRAP.md` |
| DLG-004 | 04/08/2026 | Mantenere separati Context, Knowledge Map, Backlog, Technical Debt e Decision Log | Evitare ownership sovrapposte e ambiguità | Governance | Accepted | GP-001 |
| DLG-005 | 04/08/2026 | Il Navigation Manager resta in `page-enhancements.js`; la gestione tema ha un componente dedicato | Applicare responsabilità singola ed eliminare coupling fragile | Portal JS | Accepted | RC1-HF01, TD-001 |
| DLG-006 | 04/08/2026 | Lo Scientific Data Engine è l'unico access layer condiviso per i componenti scientifici del portale | Evitare parsing e accessi paralleli ai dataset | Scientific Portal | Accepted | `scientific-data-engine.js` |
| DLG-007 | 04/08/2026 | I dataset JSON del portale sono proiezioni e non fonti primarie | Preservare data authority e ricostruibilità | Data Governance | Accepted | AP-002, AMP-002 |
| DLG-008 | 04/08/2026 | Il Governance Framework viene completato prima di RC1-HF01 | Stabilizzare contesto e processo prima della hotfix | Sequencing | Accepted | GP-001, RC1-HF01 |
| DLG-009 | 04/08/2026 | I documenti governance vengono creati incrementalmente con commit coerenti | Ridurre rischio e consentire review puntuale | Delivery | Accepted | `DEVELOPMENT_WORKFLOW.md` |
| DLG-010 | 04/08/2026 | `AI_BOOTSTRAP.md` è il punto di ingresso root per persone e assistenti AI | Rendere immediatamente visibile il percorso di lettura e subordinare i documenti di contesto a un entry point universale | Onboarding | Accepted | `AI_BOOTSTRAP.md`; supersedes DLG-003 as entry point |
| DLG-011 | 05/08/2026 | Il Chief Architect AI è autorizzato a utilizzare autonomamente il connettore GitHub fino al completamento del progetto, entro roadmap e boundary approvati | Eliminare approvazioni ripetitive e consentire esecuzione end-to-end delle milestone | Delivery Governance | Accepted | `DEVELOPMENT_WORKFLOW.md` v2.0 |
| DLG-012 | 05/08/2026 | Le milestone approvate vengono eseguite autonomamente fino alla chiusura tecnica e documentale | Ridurre handoff e mantenere responsabilità unitaria sulla delivery | Delivery Governance | Accepted | `DEVELOPMENT_WORKFLOW.md` v2.0 |
| DLG-013 | 05/08/2026 | Per file grandi o change set controllati si adottano le Git Database API (`blob -> tree -> commit -> ref`) | Evitare limiti e rischi delle sostituzioni complete tramite Contents API | Repository Operations | Accepted | commit `801c6246983af85fba571515f48fc038cccfcbcf` |

| DLG-014 | 15/09/2026 | Promuovere BKL-031 F3-A1 come package documentale e definire normativamente gli intervalli UTC half-open prima di ogni materializzazione | Rimuovere l'ambiguità di ARB-191-MI02 senza anticipare schema, dati o runtime | BKL-031 F3-A1 | Accepted | F3-A1 handoff/contract/validation plan |
| DLG-015 | 15/09/2026 | Selezionare BKL-031 F3-A2 Setup Authority Contract come successore, iniziando da un Program Assessment/Handoff esclusivamente documentale | Completare in dependency order l'autorità setup dopo il contratto sito, senza anticipare materializzazione, provider o runtime | BKL-031 F3-A2 | Accepted | BKL-031-F3-A2-PROGRAM-001 |
| DLG-016 | 15/09/2026 | Attivare il mandato continuativo `DSG-AEM-001` e la deroga condizionata `W-DSG-AEM-RULESET-001` fino a completamento o revoca | Ridurre handoff autorizzativi mantenendo exact-head CI, review applicabile, rollback, privacy, safety, audit e post-merge | Delivery Governance | Accepted | `DSG-AEM-001-CONTINUOUS-AUTONOMOUS-EXECUTION-MANDATE-2026-09-15.md`; owner authorization 15/09/2026 |
| DLG-017 | 15/09/2026 | F3-A2 usa un reference envelope version-pinned verso una concrete approved baseline, distinta da AP-006 architecture authority e dall'observed state | Risolvere ARB-195-MI01 senza inventare baseline, owner o materializzazione e mantenere S09 fail-closed | BKL-031 F3-A2 | Accepted | `BKL-031-F3-A2-CONTRACT-001`; PR #197; ARB-197 |
| DLG-018 | 15/09/2026 | Accettare F3-A2 come contratto documentale e bloccare la materializzazione finché l'owner non risolve `ARB-197-MI01` | Il repository non determina concrete authority, approval source o prima baseline; mantenerne l'assenza fail-closed evita evidence inventata | BKL-031 F3-A2 | Accepted | `BKL-031-F3-A2-ACCEPTANCE-001`; ARB-197-MI01 |

| DLG-019 | 15/09/2026 | Notificare esplicitamente ogni stop condition prima della pausa, con stato, motivo, lavoro completato, decisione richiesta e criterio di ripresa | Rendere visibili i blocchi e preservare la continuità owner-assistente | Delivery Governance | Accepted | `DSG-AEM-001` v1.1; owner instruction 15/09/2026 |
| DLG-020 | 15/09/2026 | Materializzare il setup authority in un registro GitHub protetto fuori da `docs/`, con Repository Owner come Approval Authority e Architecture Office come custodian senza potere di auto-approvazione | Chiudere la parte authority/source di ARB-197-MI01 mantenendo separate baseline e assignment approval | BKL-031 F3-A2-D1 | Accepted | ADR-009; owner authorization 15/09/2026 |
| DLG-021 | 15/09/2026 | Registrare l’approvazione owner dell’exact payload `[protected digest recorded outside docs]` tramite receipt separata e promuovere solo l’envelope a `APPROVED` | Preservare immutabilità, audit e separazione dall’approvazione del site assignment | BKL-031 F3-A2-D2 | Accepted | PR #201; ADR-009; `DSG-SETUP-BASELINE-001-APPROVAL-001` |
| DLG-022 | 15/09/2026 | Accettare F3-A2-D2 dopo il merge/post-merge di PR #201 e selezionare F3-A1-M1 come prossimo owner decision gate | La baseline setup è integrata, ma sito e assignment restano authority separate; le coordinate protette e le semantiche aperte non possono essere inferite | BKL-031 F3-A1-M1 | Accepted | PR #201; `BKL-031-F3-A2-D2-ACCEPTANCE-001`; `BKL-031-F3-A1-M1-PROGRAM-001` |
| DLG-023 | 15/09/2026 | Registrare nel protected GitHub registry i fatti sito forniti dall'owner, con WGS84 decimal degrees, quota ortometrica MSL, timezone governata, validità unbounded e pubblicazione limitata alla generalizzazione comunale | Chiudere F3-A1-M1 senza inferire dati da telemetria, mappe o setup baseline e senza esporre coordinate, quota o indirizzo esatto | BKL-031 F3-A1-M2 | Accepted | owner-controlled source decision 15/09/2026; F3-A1 contract |
| DLG-024 | 15/09/2026 | Materializzare prima un record `DRAFT` ineligible e richiedere in seguito una distinta approvazione owner legata al digest canonico esatto | Separare autorizzazione alla registrazione, approvazione del payload e futura assegnazione; impedire che una generica autorizzazione di scrittura promuova il lifecycle | BKL-031 F3-A1-M2 | Accepted | protected decision evidence; ADR-009; DSG-AEM-001 |
| DLG-025 | 15/09/2026 | Accettare la decisione owner vincolata all'exact digest e alla validità unbounded e promuovere il Site Authority tramite receipt protetto ed envelope APPROVED separato, senza mutare il payload | Completare F3-A1 rispettando immutabilità, privacy, separazione dall'assegnazione e potere di approvazione esclusivamente umano | BKL-031 F3-A1-M3/M4 | Accepted | owner-controlled approval; F3-A1-M4 evidence; ADR-009 |
| DLG-026 | 15/09/2026 | Accettare F3-A1-M4 dopo PR #204 e selezionare F3-A2-D3 come owner decision gate separato per `CurrentSetupAssignment` | Site Authority e setup baseline sono approvati ma nessuna relazione current può essere inferita; mantenere S09 fail-closed preserva authority e approval separate | BKL-031 F3-A2-D3 | Accepted | PR #204; F3-A1-M4 acceptance; F3-A2-D3 assessment; ADR-009 |
| DLG-027 | 15/09/2026 | Registrare per il futuro `CurrentSetupAssignment` il registro GitHub protetto, Repository Owner come owner/Approval Authority, Architecture Office come custodian non approvatore e validità unbounded dalla baseline setup | Chiudere il gate decisionale senza inferire o approvare la relazione sito-baseline e mantenere DRAFT, approval e runtime come incrementi separati | BKL-031 F3-A2-D3/D4 | Accepted | owner decisions 15/09/2026; ADR-009; F3-A2-D3 decision; F3-A2-D4 handoff |

| DLG-052 | 17/09/2026 | Accettare F8 come bounded current-night astronomy + explicit setup-suitability integration proof, senza chiudere BKL-031, e promuovere esclusivamente F9 repeatable current-night planner closure | F8 dimostra il criterio scientifico su una notte reale ma non un ciclo ricorrente; mantenere separati provider operating authority, BKL-032 readiness e local Safety Authority | BKL-031 F8/F9 | Accepted / Post-Merge Verified | PR #279; exact head `3f05693482208df2b56b66dcb71162589880e72b`; merge `20669f7164460297d7318fc3b5874e4bc7f4bcde`; F8 acceptance |
| DLG-053 | 17/09/2026 | Autorizzare F9 con MeteoHub open data ItaliaMeteo/ARPAE ICON-2I, budget monetario EUR 0, massimo due acquisizioni al giorno, comportamento fail-closed e nessuna conservazione dei GRIB | Chiudere il gap di refresh corrente senza abbonamento Open-Meteo, mantenendo la stessa upstream model authority e limitando costi, retention, privacy e traffico ricorrente | BKL-031 F9 | Owner-Authorized / Implementation Candidate | Owner decision 17/09/2026; ADR-012; `BKL-031-F9-Repeatable-Current-Night-Planner.md` |
| DLG-054 | 17/09/2026 | Impedire l'attivazione F9 finché non sia verificato un hard stop agli overage GitHub Actions e registrato `F9_ZERO_EUR_GUARD=CONFIRMED` | Il repository è privato: MeteoHub è gratuito, ma i runner hosted consumano minuti inclusi e possono diventare fatturabili; il budget EUR 0 richiede un controllo esterno reale prima dell'allocazione del runner | BKL-031 F9 | Fail-Closed Cost Gate / Evidence Pending | GitHub repository visibility `PRIVATE`; ADR-012; refresh job-level activation guard |
| DLG-055 | 18/09/2026 | Rendere pubblico `maininimassimo-bit/digital-stargate-manual` e confermare `F9_ZERO_EUR_GUARD=CONFIRMED` | L'owner accetta l'esposizione della cronologia esistente, comprese le coordinate già presenti; il repository pubblico rende gratuiti i runner standard e abilita il modello MeteoHub a budget EUR 0 | BKL-031 F9 | Owner-Authorized / Applied | Repository visibility `PUBLIC`; variable `F9_ZERO_EUR_GUARD=CONFIRMED`; PR #282 merge `deeafa6` |

| DLG-056 | 18/09/2026 | Approvare la semantica BKL-032: `GO` richiede evidenze obbligatorie presenti, fresche, coerenti e superate; `NO_GO` indica evidenze correnti valide con almeno una condizione bloccante; `INDETERMINATE` indica evidenze mancanti, stale, conflittuali o non disponibili e fallisce chiuso | Separare la decisione applicativa di readiness dal Planner BKL-031, dallo scheduling, dai comandi e dalla Safety Authority locale | BKL-032 | Owner-Authorized / Conditions Open | Approvazione owner 18/09/2026; BKL-032-ARCH-001; ADR-013; PR #304 |
| DLG-057 | 18/09/2026 | Rendere obbligatori per `GO` forecast, astronomia corrente, compatibilità setup e telemetria live read-only di meteo, dome, mount, camera, power, network ed EAGLE health; freschezza massima sei ore; pioggia > 0 o vento/raffiche oltre limiti locali documentati = `NO_GO`; dominio mancante/stale = `INDETERMINATE` | Rendere la readiness pre-sessione completa e fail-closed senza introdurre comandi o modificare la Safety Authority locale | BKL-032 | Owner-Authorized / Source Mapping Open | Approvazione owner 18/09/2026; BKL-032-ARCH-001; ADR-013; PR #304 |
| DLG-058 | 18/09/2026 | Registrare la mappatura delle fonti telemetry obbligatorie senza promuoverla a runtime acceptance; mantenere aperto il transport/source contract per dominio | Gli adapter e contratti repository esistono ma non costituiscono una catena runtime BKL-032 completa | BKL-032 | Accepted / Gate Open | `BKL-032-TELEMETRY-SOURCE-MAPPING-2026-09-18.md`; PR #304 |
| DLG-059 | 18/09/2026 | Approvare per BKL-032, su apertura e prosecuzione, vento medio `>15 km/h`, raffiche `>20 km/h`, nuvolosità `>50%`, umidità `>90%` e margine temperatura ambiente − dew point `<10 °C` come condizioni `NO_GO`; uguaglianza alla soglia supera il controllo; dato mancante/stale/conflict resta `INDETERMINATE` | Rendere deterministica la policy meteo della readiness senza trasferire authority alla capability e senza modificare gli interlock fisici | BKL-032 | Owner-Authorized / Source Mapping Open | Conferma owner 18/09/2026; `BKL-032-TELEMETRY-SOURCE-MAPPING-2026-09-18.md`; ADR-013; PR #304 |
| DLG-060 | 18/09/2026 | Implementare il primo evaluator BKL-032 puro, deterministico e fail-closed con contratti versionati e fixture sintetiche bounded; limitare l’output a decision support read-only e mantenere il runtime source/transport gate separato | Consentire la verifica eseguibile delle semantiche e delle soglie approvate senza traffico, apparati, scheduling, comandi o Safety Authority | BKL-032 | Implemented / Runtime Gate Open | `contracts/readiness/`; `.github/scripts/bkl-032-readiness-evaluator.mjs`; test script; PR #304 |
| DLG-061 | 18/09/2026 | Chiudere BKL-032 come capability deterministica read-only dopo exact-head CI 17/17, merge expected-head PR #304 e 19/19 workflow post-merge; promuovere BKL-036 come package successivo | La semantica, i contratti, le soglie, l’evaluator e i test sono verificati; live source/transport e public runtime GO restano esplicitamente fuori closure | BKL-032 → BKL-036 | Closed / Accepted / Post-Merge Verified | `docs/project/BKL-032-CLOSURE-2026-09-18.md`; merge `7e38453b2e499fe577efa0231aeb7bb06329016e` |
| DLG-062 | 18/09/2026 | Avviare BKL-036 con source discovery e semantic contract, senza implementare score, soglie, runtime, Safety Score, remediation o comandi | BKL-030, BKL-031 e BKL-032 restano separati; la comparabilità cross-domain e la qualità delle fonti devono essere verificate prima di qualunque aggregate health score | BKL-036 | Proposed / Gate Open | `BKL-036-ARCH-001`; `BKL-036-VAL-001`; `BKL-036-SOURCE-DISCOVERY-2026-09-18.md` |
| DLG-063 | 18/09/2026 | Chiudere il gate BKL-036 come source discovery e semantic contract accettati dopo exact-head CI 14/14, merge expected-head PR #306, 15/15 workflow post-merge e verifica pubblica HTTP 200 | La chiusura non accetta score, soglie, runtime, remediation, comandi o Safety Authority; mandatory source mapping, comparability e future score policy restano separati; la capability BKL-036 resta corrente per i follow-on | BKL-036 | Closed / Accepted / Post-Merge Verified | `docs/project/BKL-036-CLOSURE-2026-09-18.md`; merge `b0d3a8b1a10ce71610e4592d5c876e9fd0c8d7c5`; follow-on BKL-036 |
| DLG-064 | 19/09/2026 | Autorizzare BKL-036-F3 come score `0–100` pubblicato nel portale, calcolato solo su telemetria già acquisita e archiviata nel repository, con peso uguale sui sette domini e risultato `UNAVAILABLE` se anche un dominio non è `PRESENT/COMPARABLE/CURRENT` | Rendere immediatamente visibile una projection deterministica e auditabile senza usare telemetria live, score parziale, readiness, Safety Authority o comandi | BKL-036-F3 | Owner-Authorized / Implementation Candidate | ADR-017; BKL-036-F3 handoff; owner decisions 19/09/2026 |
| DLG-065 | 19/09/2026 | Rimuovere permanentemente il limite di due acquisizioni/schedule F9 al giorno: nessun contatore giornaliero blocca più i run schedulati o i `workflow_dispatch` autorizzati; mantenere cron 09:30/17:15 UTC, `F9_ZERO_EUR_GUARD=CONFIRMED`, budget monetario EUR 0, GRIB effimeri, nessun retry automatico e boundary read-only | Eliminare il blocco che ha impedito l’aggiornamento dell’Observation Planner mantenendo invariati costi, retention, privacy, fail-closed e authority boundary | BKL-031 F9 | Owner-Authorized / Implementation Candidate | Owner authorization 19/09/2026; ADR-012 superseding update; branch `fix/remove-f9-daily-acquisition-limit` |
| DLG-067 | 19/09/2026 | Chiudere BKL-036 come capability bounded, read-only e repository-only dopo l’accettazione F1/F2/F3/F4; mantenere F3 `UNAVAILABLE` e trasferire ogni live/runtime gate a un nuovo pacchetto owner-authorized | Consolidare la milestone senza promuovere dati sintetici o incompleti a score operativo e senza modificare la Safety Authority | BKL-036 | Accepted / Post-Merge Verified | `docs/project/BKL-036-CLOSURE-2026-09-19.md`; F4 PR #320/#321; merge closure `f029e8ae447dd135bad75d1c8f4e5d755ed84218` |
| DLG-066 | 19/09/2026 | Accettare BKL-036-F4 come gate repository-only per import snapshot read-only e archiviazione deterministica dei sette domini, dopo CI exact-head, review ARB/Release Quality, merge expected-head e post-merge verification | Rendere disponibile un percorso verificabile per l’archiviazione senza attivare trasporto live, runtime, credenziali, retention operativa, score promotion, readiness, scheduling, remediation, comandi o Safety Authority | BKL-036-F4 | Accepted / Post-Merge Verified | PR #320; merge `c58f0cb241e1b8432ec81c17d9d6b967d023e102`; closure `BKL-036-F4-CLOSURE-2026-09-19.md` |

## 5. Delega operativa GitHub

La delega comprende, entro lo scope approvato: lettura e ricerca nel repository; creazione/aggiornamento/ritiro di file; commit e aggiornamenti fast-forward; controllo GitHub Actions, job, log e artifact; verifica GitHub Pages; correzione autonoma di errori coerenti con la milestone; review AI-assistite; merge condizionati; post-merge verification; aggiornamento dei registri di governance. `DSG-AEM-001` è la definizione operativa corrente.

Richiedono sempre approvazione esplicita: force push o aggiornamento non fast-forward; operazioni distruttive non previste; ampliamento dello scope o deviazione dalla roadmap; nuove integrazioni o dipendenze strutturali; cambi di boundary, authority, safety, security o contratti pubblici.

## 6. Relazioni con altri registri

- un compromesso accettato con costo futuro va in `TECHNICAL_DEBT.md`;
- un'attività da eseguire va in `BACKLOG.md`;
- un difetto va nel sistema di issue/bug tracking;
- una decisione strutturale va in un ADR;
- una variazione di roadmap va prima nella source governata applicabile e poi nelle proiezioni.

## 7. Review 08/09/2026

La closure BKL-040 e la promozione dependency-driven di BKL-038 non introducono una nuova decisione architetturale: applicano dipendenze e governance già approvate. La review elimina invece l'ambiguità storica tra DLG-003 e DLG-010: `AI_BOOTSTRAP.md` è l'unico root entry point; Enterprise Architecture Context e Repository Knowledge Map restano documenti obbligatori nella sequenza di bootstrap.

| DLG-028 | 15/09/2026 | Materializzare F3-A2-D4 come DRAFT protetto, immutabile e resolver-ineligible con schema decisionale chiuso, schema assignment, canonicalizzazione, validator e test | Implementare unicamente quanto determinato da ADR-009 e dalle decisioni owner, preservando l'approvazione exact-digest come successivo atto umano separato | BKL-031 F3-A2-D4 | Accepted | PR #207; merge `e99e6b5ff5ea7247ee447a1c6c62dcaa479dee1b`; 7/7 post-merge workflows |
| DLG-029 | 15/09/2026 | Fermare la progressione del lifecycle al gate di approvazione umana dell'exact digest protetto | CI, review AI-assistite e merge non equivalgono all'approvazione umana obbligatoria; receipt e promozione restano separati | BKL-031 F3-A2 | Resolved | owner exact-digest approval 15/09/2026; ADR-009; PR #207 post-merge evidence |
| DLG-030 | 15/09/2026 | Registrare l'approvazione owner dell'exact assignment digest nel registro protetto e promuovere un envelope separato a `APPROVED` senza modificare payload o digest | Rendere auditabile l'atto umano, preservare immutabilità e mantenere runtime/Safety separati | BKL-031 F3-A2-D5 | Accepted | owner-controlled approval; PR #209; merge `bc4307c2042a45985622044e11631421de5b2c3d`; F3-A2-D5 evidence |

| DLG-031 | 15/09/2026 | Accettare F3-A2-D5 dopo exact-head review, expected-head merge e 7/7 post-merge workflow; mantenere la disponibilità limitata al repository e sottoporre il successore al Program Architect | La repository authority è completa, ma il runtime adapter non esiste e non può essere inferito dalla disponibilità repository | BKL-031 post-D5 | Accepted | PR #209; merge `bc4307c2042a45985622044e11631421de5b2c3d`; `ARB-204-MI02`; D5 acceptance reconciliation |

| DLG-032 | 15/09/2026 | Selezionare F3-A3 Method ADR and validation spike come successore dependency-ready, iniziando da un handoff esclusivamente documentale | F3-A1/A2 hanno completato le autorità repository e F3-B dipende da una decisione metodologica accettata; il handoff prepara i gate senza scegliere provider o introdurre runtime | BKL-031 F3-A3 | Accepted | `BKL-031-F3-A3-PROGRAM-001`; PR #210; F3-OD04–F3-OD10 |

| DLG-033 | 15/09/2026 | Avviare F3-A3 come decision-preparation package composto da Solution Architecture, ADR-010 proposto e validation-spike plan non eseguito | Rendere F3-OD04–F3-OD10 decision-ready senza trasformare una raccomandazione in selezione di provider o autorizzazione allo spike | BKL-031 F3-A3 | Accepted | `BKL-031-F3-A3-SOLUTION-001`; `ADR-010`; `BKL-031-F3-A3-VAL-001`; PR #211 |

| DLG-034 | 15/09/2026 | Registrare la baseline prudente F3-A3 e preparare un host Google Cloud Run Job isolato tramite Terraform e GitHub OIDC/WIF, mantenendo F3-OD05 aperto | Rendere eseguibile il prossimo incremento senza chiavi statiche, costi di VM idle o accoppiamento con EAGLE/N.I.N.A.; impedire apply e spike fino al kernel esatto | BKL-031 F3-A3 | Partially Accepted | `ADR-010`; `BKL-031-F3-A3-OD-2026-09-15`; `BKL-031-F3-A3-INFRA-001` |

| DLG-035 | 16/09/2026 | Approvare F3-OD05 con l'identità immutabile `de442s.bsp`, copertura, catene SPICE, provenienza NAIF, MD5, SHA-256 e URI privata content-addressed | Chiudere la scelta proprietario del kernel senza trasformarla in autorizzazione a upload, Terraform o validazione scientifica | BKL-031 F3-A3 | Accepted at decision level | `BKL-031-F3-A3-F3-OD05-APPROVAL-2026-09-16`; `ADR-010`; ARB-213-MI01/MI02 restano aperti |

| DLG-036 | 16/09/2026 | Materializzare i valori approvati F3-OD04–F3-OD10 nel profilo immutabile `BKL-031-F3-A3-METHOD-PROFILE-001` con SHA-256 `e69f60e5ed7f71cd982437f6ca3556b732d6ae9a46718995134aa64a7b7f67ca` e preflight fail-closed | Eliminare la duplicazione dei limiti runtime e fornire evidence statica ARB-213-MI01 senza costruire o eseguire container | BKL-031 F3-A3 | Accepted at repository-contract level | `ADR-010`; `ARB-213-MI01`; container/IERS/cloud/scientific evidence remain open |

| DLG-037 | 16/09/2026 | Applicare l'exact saved bootstrap plan `9bf2804a…`, migrare immediatamente lo state in GCS e fermarsi sul mismatch seriale previsto dal runbook | Materializzare il bootstrap autorizzato mantenendo 0 update/0 destroy e applicare fail-closed alla prima divergenza; correggere la regola MI02 al persist remoto `serial +1` solo con lineage e managed content invariati | BKL-031 F3-A3 | Applied / post-promotion verified | `main@af8b18f2…`; `ARB-213-MI02-I01`; PR #219; merge `6c6a9454f1f1f13f72b4ae5098c0f2475b537d60` |

| DLG-038 | 16/09/2026 | Dichiarare ARB-213-MI02 soddisfatta dopo permanent-backend promotion, remote-state identity check, recovery-candidate read-only, locking check e zero-drift exit code `0` | Chiudere il lifecycle bootstrap con evidenza attribuibile senza estendere l'autorizzazione a platform apply, upload, container o campagna scientifica | BKL-031 F3-A3 | Accepted / post-promotion verified | PR #219; merge `6c6a9454f1f1f13f72b4ae5098c0f2475b537d60`; generation `1789570006160390`; plan transcript `5268bf29…` |

| DLG-039 | 16/09/2026 | Fissare come evidence statica il futuro container linux/amd64, dieci wheel esatte e lo snapshot IERS-A tramite `BKL-031-F3-A3-CONTAINER-MANIFEST-001` SHA-256 `7923206d85c5670ef56f9310a813c165c7d516d226c994561516c843b338412e` | Rendere verificabile l'inclusione futura e rifiutare drift prima di acquisire byte o costruire l'immagine, mantenendo separati build, push, platform e calcolo scientifico | BKL-031 F3-A3 | Accepted at static repository-evidence level | IERS SHA-256 `43786a0a9b60c7a55a85e12307c0050d75ea0679710378141255ded9d1bd8ebc`; Stage V0 `A3-S01`; all operational controls `NOT_EXECUTED` |

| DLG-040 | 16/09/2026 | Accettare come evidence di build il run CI `35122782246`: acquisizione effimera con SHA-256 esatti, due build linux/amd64 isolate e no-cache con image config ID identico, preflight senza rete e copertura IERS verificata | Dimostrare riproducibilità e fail-closed behavior senza pubblicare l'immagine, caricare artefatti, pianificare/applicare la piattaforma o avviare calcolo scientifico | BKL-031 F3-A3 | Accepted at reproducible offline build-evidence level | `BKL-031-F3-A3-CONTAINER-BUILD-EVIDENCE-001` SHA-256 `00546062e78887af003adb010bb60dcfbdfb1480429e22314e4476673c7633a3`; image config ID `sha256:411df908f3938e0ff21b47986d4d5d9fcd91e1d0da3b64ffb00618aa48bbd5d0`; registry digest unavailable/not published; all downstream controls `NOT_EXECUTED` |

| DLG-041 | 16/09/2026 | Applicare tramite main-only WIF l'exact saved plan delle quattro risorse piattaforma dopo pubblicazione immutabile e verifica registry-resolved | Materializzare soltanto VPC, subnet, Cloud Run Job digest-pinned e invoker binding, con zero update/destroy, zero job executions e verifica immediata zero-drift | BKL-031 F3-A3 | Applied / zero-drift verified | PR #233; merge `af81b807c8f6d8861ede3ecf3ae9b34e66df7790`; run `35141947085`; `BKL-031-F3-A3-PLATFORM-APPLY-EVIDENCE-001` SHA-256 `ca5952b67904f514e2e05b7abfd8aeb4df71cfdba89958441ca233bd01e710b8`; artifact upload and scientific execution remain `NOT_EXECUTED` |

| DLG-042 | 17/09/2026 | Accettare ItaliaMeteo/ARPAE ICON-2I come autorità del modello forecast e Open-Meteo Single Runs come delivery interface vincolata a modello e run espliciti | Preservare provider/model/run, validità e applicabilità spaziale; impedire best-match, stitching e fallback silenzioso prima del traffico provider o dell'uso del sito protetto | BKL-031 F4-A | Accepted / Post-Merge Verified | `BKL-031-F4-A-CONTRACT-001`; accepted ADR-011; `BKL-031-F4-A-VAL-001`; PR #263; merge `02a829f21bf76a0dc5d9ef29998ca5690d71395c` |
| DLG-043 | 17/09/2026 | Accettare F4-B come tre contratti JSON chiusi, fixture forecast sintetica TEST/NONE e validatore deterministico con 24 casi fail-closed | Rendere eseguibile il contratto ADR-011 senza traffico provider, coordinate protette, runtime, ranking o readiness | BKL-031 F4-B | Accepted / Post-Merge Verified | `BKL-031-F4-B-CONTRACTS-001`; digest `a96a8268c571c2fc7fbe715cce8183ecc3ee02d45cbea91aaaa1a46506533d48`; PR #265; merge `b3a136efc2bd8b7afd16a817a22cfaa9211f069e` |
| DLG-044 | 17/09/2026 | Preparare F4-C come workflow manuale main-only per una singola richiesta forecast al punto generalizzato 42.0,12.0 | Ottenere evidence reale bounded senza divulgare il sito protetto o introdurre retry, schedulazione, runtime o uso produzione | BKL-031 F4-C | Executed / Failed HTTP 400 / Request consumed | `BKL-031-F4-C-GATE-001`; merge `48bd61a3337523b7790d78a37813eaf5e1228724`; run `35201479378` |
| DLG-045 | 17/09/2026 | Usare una nuova chat per ogni work package importante e produrre, prima del cambio, un handover compatto limitato ai nove campi owner-defined | Ridurre il trascinamento di contesto tra package mantenendo continuità verificabile e GitHub come unica source of truth | DSG-AEM-001 v1.2 | Active / Owner-Authorized | stato; branch; PR; commit; ADR; file; comandi; errori aperti; prossimo passo |
| DLG-046 | 17/09/2026 | Correggere F4-B a v1.1 con Single Runs, escludere visibility non disponibile in ICON-2I e preparare un'unica richiesta sostitutiva F4-C con limite cumulativo due | Rimediare al difetto deterministico che ha consumato gate 001 senza produrre forecast evidence, preservando fail-closed e audit completo | BKL-031 F4-B/F4-C | Executed / Two-request budget exhausted | `BKL-031-F4-C-FAILURE-001`; PR #269; merge `053fc766bfc7908a984828cc335eef07a558909c`; run `35214129960` |
| DLG-047 | 17/09/2026 | Riconciliare offline il raw HTTP 200 del secondo tentativo escludendo l'unico istante iniziale incompleto, senza imputazione, e rimuovere il path di acquisizione esaurito | Preservare i 71 istanti completi e il raw immutabile senza violare il tetto di due richieste o trasformare missingness in dato inventato | BKL-031 F4-C | Accepted / Post-Merge Verified | artifact `10494298154`; raw `e51c6935…`; evidence `350a7b9a…`; `DROP_INCOMPLETE_INSTANT_NO_IMPUTATION`; PR #270; merge `79fe51e71782fff6c952e9291fe8ca567da74e98`; 15/15 post-merge workflows |
| DLG-048 | 17/09/2026 | Accettare F4-D come projection forecast pubblica metadata-only `EVALUATION/NONE/READ_ONLY`, derivata esclusivamente dall'evidence F4-C riconciliata, e promuovere F5 come successore separatamente governato | Dimostrare lineage e integrazione portale senza coordinate, serie valori, ulteriore traffico provider, ranking, readiness, scheduling, command path o Safety Authority | BKL-031 F4-D / F5 transition | Accepted / Post-Merge Verified | `BKL-031-F4-D-PROJECTION-001`; PR #271; exact head `f6aa9c5dffbc172d554872f9072029f56d1195ec`; merge `8f948ba9593dc2bfde291d2658fe92eafd4cce28`; 7/7 post-merge workflows |
| DLG-049 | 17/09/2026 | Accettare F5 come metodo di ranking spiegabile deterministico EVALUATION/NONE/READ_ONLY con fixture a valori sintetici, decomposition completa e nessuna autorità operativa; PR #273 merge `777924e2638430f15bf717fa33dd71057751625a` verificato 7/7 post-merge. A seguito della gap review owner-approved, differire la capability closure e promuovere esclusivamente F6 real-evidence setup-aware E2E planner integration. | Il metodo F5 è validato ma i valori sono sintetici e F4-D è metadata-only; BKL-031 non può essere chiuso prima di una prova E2E che consumi evidence meteo reale e setup governato. F6 riusa l’evidence F4-C già acquisita senza nuova provider traffic; il refresh forecast/runtime resta un gate successivo separato. | BKL-031 F5 / F6 transition | Accepted / Post-Merge Verified / Successor revised by owner approval | `BKL-031-F5-RANKING-001`; `BKL-031-F5-EXPLAINABLE-RANKING-ACCEPTANCE-2026-09-17`; PR #273; exact head `dfda963e7e9d088282516200a6bd8bb64dd0dd1d`; merge `777924e2638430f15bf717fa33dd71057751625a` |
| DLG-050 | 17/09/2026 | Accettare F6 come bounded E2E integration proof `EVALUATION/NONE/READ_ONLY` che lega real F4-C forecast values, setup authority governata e session evidence senza nuova provider traffic; PR #275 merge `f75303c9575c77f23de777d55c6067bf08bc99f1` verificato 14/14 post-merge. Promuovere esclusivamente F7 fresh forecast supply and runtime boundary e mantenere BKL-031 In Progress. | F6 dimostra il percorso dati reale ma non un forecast runtime fresco, non geometria astronomica corrente e non suitability OTA/camera/filtri. Il budget di validazione resta `2/2_EXHAUSTED`; F6 acceptance non autorizza ulteriori request. | BKL-031 F6 / F7 transition | Accepted / Post-Merge Verified | `BKL-031-F6-SOLUTION-001`; `BKL-031-F6-REAL-EVIDENCE-SETUP-AWARE-E2E-ACCEPTANCE-2026-09-17`; PR #275; exact head `ad7cad8267eaee1e27e7b1373d34f422efd8f088`; merge `f75303c9575c77f23de777d55c6067bf08bc99f1` |
| DLG-051 | 17/09/2026 | Accettare F7 come primo forecast reale site-specific del Planner, con coordinate protette usate solo server-side, budget one-shot 1/1 esaurito e proiezione pubblica sanitizzata; promuovere F8 senza chiudere BKL-031 | F7 soddisfa il requisito di evidence meteo reale riferita al sito senza trasformare il one-shot in runtime ricorrente né introdurre readiness/safety/action authority | BKL-031 F7/F8 | Accepted | PR #277; merge `59a1d690406d733b6e61e64220f84cef9b6fb1a2`; F7 acceptance |
| DLG-052 | 19/09/2026 | Avviare BKL-036-F4 come gate governato per importare snapshot telemetry read-only e archiviarle nel repository, mantenendo separati live transport, runtime, comandi, scheduling, remediation e Safety Authority | Rendere disponibile un percorso verificabile per l'archiviazione dei sette domini senza promuovere dati incompleti a comparabili né alterare lo score F3 | BKL-036-F4 | Owner-authorized / Implementation candidate | ADR-018; BKL-036-F4-ARCH-001; BKL-036-F4-VAL-001 |
| DLG-068 | 20/09/2026 | Riconciliare AP-007 contro la baseline corrente e mantenere i ruoli non verificati come DA VALIDARE prima della review ARB | Evitare nomine implicite, promozioni operative o confusione tra service management e Safety Authority | AP-007 | Accepted for review preparation | AP007-BASELINE-RECON-001; DSG-AEM-001 v1.2 |
| DLG-069 | 20/09/2026 | Accettare AP-007 e OPS-REF-001 con condizioni come baseline architetturale dopo ARB-AP007-001 e RQ-AP007-001; trasferire il prossimo package a AP-008 senza promuovere readiness operativa | Chiudere la milestone enterprise operations mantenendo DA VALIDARE per i ruoli non evidenziati e Safety Authority locale invariata | AP-007 | Accepted with conditions / Ready with conditions | ARB-AP007-001; RQ-AP007-001; DSG-AEM-001 v1.2 |
| DLG-070 | 22/09/2026 | Chiudere AP-008 per la bounded read-only integration dopo rollout production, portal deployment, continuous EAGLE30154 publication, advancing read-backs e command-path negative verification | Consolidare il transport read-only senza introdurre broker, remediation, device command, runtime event publication o Safety Authority | AP-008 | Accepted / Bounded scope closed / Post-Merge Verified | `docs/project/AP-008-CLOSURE-2026-09-22.md`; PR #345; merge `9f17a799785873219659aeb4438cdfad2788f429` |
| DLG-071 | 22/09/2026 | Aprire BKL-036-F5 come nuovo gate owner-authorized per definire uno score descrittivo live sui sette domini AP-008 | Separare il futuro score live dalla capability F3 archived-evidence già chiusa; richiedere mapping, comparability, freshness, ARB/RQ e OAT prima della promozione | BKL-036-F5 | Owner-authorized / Implementation Candidate | `docs/architecture/packages/BKL-036-F5-Live-Read-Only-Health-Score-2026-09-22.md`; handoff `docs/project/BKL-036-F5-LIVE-READ-ONLY-SCORE-HANDOFF-2026-09-22.md` |
| DLG-072 | 23/09/2026 | Chiudere RC2 dopo acceptance integrata dei WP-01–WP-06, congelamento della baseline, verifica RC1/API/Instant Navigation, CI governata e GitHub Pages | Dichiarare RC2 CLOSED / ACCEPTED / POST-MERGE VERIFIED senza modificare authority, command path, broker, remediation o Safety Authority | RC2-BASELINE | Accepted / Post-Merge Verified | `docs/project/RC2-CLOSURE-2026-09-23.md`; `docs/architecture/baselines/RC2_BASELINE.md`; commit `9108dcab` |
| DLG-073 | 23/09/2026 | Promuovere AP-015 come package corrente successivo per la sola preparazione architetturale/semantica di CAP-40 | Avviare vocabolario, relazioni, citation model, conflitti e query target mantenendo fuori scope tecnologia definitiva, runtime AI/provider e authority operativa | AP-015 / BKL-014 | Active / Owner-Authorized | `.github/roadmap/roadmap-source.json`; `docs/project/RC2-CLOSURE-2026-09-23.md`; DSG-AEM-001 v1.2 |
| DLG-074 | 23/09/2026 | Chiudere AP-015 dopo schema, fixture bounded, validator, validation plan e review ARB/RQ del contract CAP-40 | Accettare il semantic baseline design-only preservando authority delle fonti, citation/provenance, conflict/unknown e divieto di runtime/provider/materializzazione | AP-015 / CAP-40 | Accepted / Post-Merge Verified | `docs/project/AP-015-CLOSURE-2026-09-23.md`; `docs/architecture/reviews/ARB-AP015-CAP40-ARCHITECTURE-REVIEW-2026-09-23.md`; `docs/architecture/reviews/RQ-AP015-CAP40-RELEASE-QUALITY-2026-09-23.md` |
| DLG-075 | 23/09/2026 | Promuovere BKL-033 come successore per un asset/dependency model descrittivo e read-only basato sul contract AP-015 | Mantenere fuori scope controllo operativo, readiness, command, remediation, scheduler decisionale e Safety Authority | BKL-033 | Active / Owner-Authorized | `.github/roadmap/roadmap-source.json`; AP-015 closure; DSG-AEM-001 v1.2 |
| DLG-076 | 23/09/2026 | Chiudere BKL-033 dopo contract, fixture bounded, validator e review ARB/RQ dell’asset/dependency projection | Accettare il Digital Twin come projection descrittiva/read-only con current/stale/unknown/unavailable espliciti e senza authority operativa | BKL-033 | Accepted / Post-Merge Verified | `docs/project/BKL-033-CLOSURE-2026-09-23.md`; `docs/architecture/reviews/ARB-BKL033-DIGITAL-TWIN-2026-09-23.md`; `docs/architecture/reviews/RQ-BKL033-DIGITAL-TWIN-2026-09-23.md` |
| DLG-077 | 23/09/2026 | Promuovere BKL-034 come successore per una projection read-only di immagini, sessioni, target e processing provenance | Escludere image mutation, processing execution, command, remediation e Safety Authority | BKL-034 | Active / Owner-Authorized | `.github/roadmap/roadmap-source.json`; BKL-033 closure; DSG-AEM-001 v1.2 |
| DLG-078 | 23/09/2026 | Chiudere BKL-034 dopo contract, fixture bounded, validator e review ARB/RQ della Scientific Image Gallery | Accettare la projection descrittiva/read-only con session, target, provenance, source, stale e unknown semantics; escludere image mutation, processing execution e authority operativa | BKL-034 | Accepted / Post-Merge Verified | `docs/project/BKL-034-CLOSURE-2026-09-23.md`; `docs/architecture/reviews/ARB-BKL034-SCIENTIFIC-IMAGE-GALLERY-2026-09-23.md`; `docs/architecture/reviews/RQ-BKL034-SCIENTIFIC-IMAGE-GALLERY-2026-09-23.md` |
| DLG-079 | 23/09/2026 | Promuovere BKL-042 come successore per una capability advisory/read-only con citation e provenance | Escludere automatic apply, provider action, command, remediation, scheduler decisionale e Safety Authority | BKL-042 | Active / Owner-Authorized | `.github/roadmap/roadmap-source.json`; BKL-034 closure; DSG-AEM-001 v1.2 |
| DLG-080 | 23/09/2026 | Riaprire BKL-034 perché il contract bounded è stato chiuso senza consegnare il consumer portale implicito nella “Gallery evoluta” | Mantenere valido contract/fixture/validator, ma sospendere la chiusura fino a portal consumer, Pages verification e acceptance end-to-end | BKL-034 | Reopened / Owner-Authorized | `docs/project/BKL-034-CLOSURE-2026-09-23.md`; `.github/roadmap/roadmap-source.json`; DSG-AEM-001 v1.2 |
| DLG-081 | 23/09/2026 | Auditare AP-015 e BKL-033 rispetto al requisito portale | Confermare AP-015 e BKL-033 come correttamente chiusi nei rispettivi scope espliciti design/contract-only; nessuna UI era inclusa nei loro gate | AP-015 / BKL-033 | Accepted scope clarification | `docs/project/MILESTONE-SCOPE-AUDIT-2026-09-23.md`; AP-015/BKL-033 closure |
| DLG-082 | 23/09/2026 | Chiudere BKL-034 dopo il consumer portale bounded read-only, build strict, Pages rendering e workflow post-merge verdi | Accettare gallery, ricerca, filtro stato, session/target/provenance/source refs e fail-closed stale/unknown semantics; escludere image mutation, processing execution e authority operativa | BKL-034 | Accepted / Post-Merge Verified | `docs/project/BKL-034-CLOSURE-2026-09-23.md`; `docs/scientific-image-gallery/index.md`; DSG-AEM-001 v1.2 |
| DLG-083 | 23/09/2026 | Aprire BKL-034-F2 per governare ingestion, archiviazione metadati e relazioni workflow PixInsight | Richiedere checksum, quarantine, metadata completeness e object/provenance refs; mantenere storage runtime scrivibile, upload authority, processing execution e Safety Authority separati | BKL-034-F2 | Accepted / Post-Merge Verified | `docs/project/BKL-034-F2-CLOSURE-2026-09-23.md`; DSG-AEM-001 v1.2 |
| DLG-084 | 23/09/2026 | Implementare e accettare il preflight dry-run del boundary storage BKL-034-F2 | Verificare MIME/magic bytes, checksum, malware state, EXIF policy, metadata completeness e workflow PixInsight senza tentare scritture | BKL-034-F2 | Accepted / Post-Merge Verified | `docs/project/BKL-034-F2-CLOSURE-2026-09-23.md`; `docs/architecture/packages/BKL-034-F2-Storage-Boundary-Preflight.md` |
| DLG-085 | 23/09/2026 | Avviare BKL-042-F1 per source discovery e advisory semantic contract dell'AI Observatory Assistant | Separare facts, evidence, inference, recommendation, human decision ed execution; mantenere citation/provenance obbligatorie e nessuna authority operativa | BKL-042 | Active / Owner-Authorized | `docs/architecture/scientific-assets/BKL-042-F1-Observatory-Assistant-Source-Discovery-and-Advisory-Contract.md`; DSG-AEM-001 v1.2 |
| DLG-086 | 23/09/2026 | Definire BKL-042-F2 advisory response contract con fixture e validator fail-closed | Rendere machine-readable citation/provenance/explanation/human disposition; `INSUFFICIENT_EVIDENCE` su provenance unavailable; nessun model/provider/runtime o action authority | BKL-042 | Active / Contract Verified | `schemas/bkl042-f2-advisory-response.schema.json`; `docs/data/bkl042-f2-advisory-response-fixture.json`; DSG-AEM-001 v1.2 |
| DLG-087 | 23/09/2026 | Implementare BKL-042-F3 deterministic advisory demonstrator | Applicare `BKL042-F3-CLOSED-RULES-1` su fixture F2 con ramo nominale e fail-closed; nessun modello/provider/runtime o action authority | BKL-042 | Active / Demonstrator Verified | `docs/architecture/scientific-assets/BKL-042-F3-Deterministic-Advisory-Demonstrator.md`; DSG-AEM-001 v1.2 |
| DLG-088 | 23/09/2026 | Implementare BKL-042-F4 consumer statico read-only | Visualizzare output F3 con controlli bounded freshness/accessibility e fail-closed authority; non promuovere fixture sintetica a live | BKL-042 | Active / Consumer Verification Open | `docs/bkl042-advisory/index.md`; `.github/scripts/test-bkl042-f4-consumer.mjs`; DSG-AEM-001 v1.2 |
| DLG-089 | 23/09/2026 | Inserire nella roadmap BKL-042-F6 per una chat AI read-only con citazioni e provenance | Pianificare una prima chat consultiva per diagnosis/RCA/planning/science; mantenere tool execution, apply, command, remediation, scheduler e Safety Authority come gate separati | BKL-042 | Planned / Separate Governed Gate | `docs/project/BKL-042-F6-AI-CHAT-FUNCTIONAL-ROADMAP-2026-09-23.md`; `.github/roadmap/roadmap-source.json`; DSG-AEM-001 v1.2 |
| DLG-090 | 23/09/2026 | Eseguire BKL-042-F5 technical real-evidence evaluation | Chiudere tecnicamente solo la capability deterministica read-only; mantenere `NOT_EVALUABLE_CURRENT_EVIDENCE`, nessun modello/provider/runtime e acceptance ARB/RQ/owner come gate separato | BKL-042 | Technical Closure Prepared / Formal Acceptance Open | `docs/data/bkl042-f5-real-evidence-evaluation.json`; `docs/project/BKL-042-F5-TECHNICAL-CLOSURE-2026-09-23.md`; DSG-AEM-001 v1.2 |
| DLG-091 | 23/09/2026 | Preparare BKL-042-F5 governance acceptance package | Rendere verificabili condizioni ARB/RQ e owner-witnessed senza confondere review assistita con approvazione umana; mantenere F6 planned fino alla formal acceptance | BKL-042 | Governance Package Prepared / Acceptance Open | `docs/architecture/validation/BKL-042-F5-GOVERNANCE-ACCEPTANCE-PACKAGE-2026-09-23.md`; `docs/architecture/reviews/ARB-BKL042-F5-TECHNICAL-CLOSURE-2026-09-23.md`; `docs/architecture/reviews/RQ-BKL042-F5-TECHNICAL-CLOSURE-2026-09-23.md` |
| DLG-092 | 23/09/2026 | Avviare BKL-042-F6 con contratto e consumer bounded | Implementare solo un dimostratore chat statico deterministico con citazioni; nessun modello/provider/retrieval runtime, tool, command, apply o Safety Authority | BKL-042 | F6 Contract / Consumer Prepared | `schemas/bkl042-f6-read-only-chat.schema.json`; `docs/data/bkl042-f6-read-only-chat-fixture.json`; `docs/bkl042-chat/index.md`; DSG-AEM-001 v1.2 |
| DLG-093 | 23/09/2026 | Preparare acceptance F6 per contract e consumer statico | Accettare solo la projection bounded deterministica; mantenere provider/runtime chat e funzioni operative come gate separati | BKL-042 | Conditional Acceptance / Runtime Not Implemented | `docs/architecture/validation/BKL-042-F6-READ-ONLY-CHAT-ACCEPTANCE-PACKAGE-2026-09-23.md`; DSG-AEM-001 v1.2 |
| DLG-094 | 23/09/2026 | Definire BKL-042-F6 runtime provider readiness gate | Preparare prerequisiti privacy/security/audit/budget/fail-closed senza selezionare provider, creare credenziali o generare traffico esterno | BKL-042 | Readiness Design / Runtime Not Authorized | `docs/architecture/packages/BKL-042-F6-Runtime-Provider-Readiness.md`; `docs/architecture/validation/BKL-042-F6-RUNTIME-READINESS-GATE-2026-09-23.md` |
| DLG-095 | 23/09/2026 | Eseguire BKL-042-F6 runtime adapter dry-run | Verificare deterministicamente `NOT_AUTHORIZED`, provider `NONE_SELECTED`, no external call e authority completamente `NONE` | BKL-042 | Dry-Run Verified / No Runtime Traffic | `schemas/bkl042-f6-runtime-adapter-dry-run.schema.json`; `docs/data/bkl042-f6-runtime-adapter-dry-run.json`; DSG-AEM-001 v1.2 |
| DLG-096 | 23/09/2026 | Preparare review BKL-042-F6 runtime dry-run | Validare solo il blocco `NOT_AUTHORIZED`; mantenere provider, secret, traffico esterno e runtime come gate futuri | BKL-042 | Conditional Readiness Review / Runtime Not Authorized | `docs/architecture/validation/BKL-042-F6-RUNTIME-DRY-RUN-ACCEPTANCE-PACKAGE-2026-09-23.md` |
| DLG-097 | 23/09/2026 | Preparare owner-witnessed attestation BKL-042 F5/F6 | Registrare la decisione owner solo dopo verifica diretta del baseline; mantenere formal closure e runtime promotion OPEN fino all'attestazione | BKL-042 | Owner Action Required | `docs/architecture/validation/BKL-042-F5-F6-OWNER-WITNESSED-ATTESTATION-2026-09-23.md` |
| DLG-098 | 23/09/2026 | Registrare owner-witnessed acceptance BKL-042 F5/F6 | Massimo Mainini accetta il perimetro bounded read-only sul baseline `52403dfb`; `NOT_EVALUABLE_CURRENT_EVIDENCE` e runtime/provider `NOT_AUTHORIZED` restano invariati | BKL-042 | Accepted / Bounded Scope Only | `docs/architecture/validation/BKL-042-F5-F6-OWNER-WITNESSED-ATTESTATION-2026-09-23.md` |
| DLG-099 | 23/09/2026 | Chiudere BKL-042-F6 bounded read-only milestone | Chiudere contract, consumer statico e runtime dry-run; interrompere prima di provider, credenziali o traffico esterno per mancanza di nuova autorizzazione | BKL-042 | CLOSED / ACCEPTED / OWNER-WITNESSED — Bounded Scope | `docs/project/BKL-042-F6-BOUNDED-CLOSURE-2026-09-23.md` |
| DLG-100 | 24/09/2026 | Rendere esplicita in F9 la policy meteo per GO/NO-GO orario e ammissibilità delle finestre | Escludere dal ranking ogni finestra con almeno un'ora fuori dai limiti meteo; applicare nuvolosità ≤20% come vincolo di pianificazione proprietario, senza alterare BKL-032 (50%) o conferire readiness/dome/command authority | BKL-031 F9 | Accepted / Post-Merge Verified | PR #373; `docs/architecture/scientific-assets/BKL-031-F9-Repeatable-Current-Night-Planner.md`; `docs/observation-planner/index.md` |
| DLG-101 | 24/09/2026 | Registrare la disposizione owner BKL-043 F3 e autorizzare la sola preparazione del gate runtime separato | Massimo Mainini approva la preparazione di un’autorizzazione pilota esatta; nessun parametro runtime è selezionato e non sono autorizzati implementazione, accesso live, installazione, polling, scrittura, trasporto o deployment | BKL-043 F3/F4 | Owner Approved for Separate Exact Authorization Preparation — No Runtime Authorization | `docs/architecture/validation/BKL-043-F3-EXACT-PILOT-AUTHORIZATION-DECISION-2026-09-24.md`; `docs/architecture/validation/BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-102 | 25/09/2026 | Estendere la preparazione BKL-043 F4 al design di controlli schedulati sulla salute di tutti gli script attualmente in produzione, su richiesta esplicita dell'owner | Inventariare popolazione, confini di esecuzione, fonti autorevoli degli esiti e semantica di ritardi/assenze prima di definire un monitor; non autorizzare controlli runtime né assimilare salute script a uptime, disponibilità osservatorio, attività scientifica o MTBF | BKL-043 F4 | Owner-Requested / Design Only / Runtime Not Authorized | `docs/architecture/validation/BKL-043-F4-PRODUCTION-SCRIPT-HEALTH-EXTENSION-DRAFT-2026-09-25.md`; owner request 25/09/2026 |
| DLG-103 | 25/09/2026 | Registrare la revisione indipendente della qualità dei draft BKL-043 F4, comunicata dall'owner | Leonardo Di Egidio approva la qualità dei draft al PR head `83110cd9e80cf8e0d2751c52e51d5b3a892fffed`, secondo quanto riferito da Massimo Mainini; la successiva selezione del perimetro all-DSG e la mappa repository-wide non erano in quello snapshot. La disposizione non è una review GitHub, non chiude review security/privacy o ARB/Release Quality del runtime esatto e non autorizza accessi o attività runtime | BKL-043 F4 | Draft Quality Approved for Prior Snapshot (Owner-Reported) / New Scope Map Review Pending / Runtime Not Authorized | `docs/architecture/validation/BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md`; comunicazione owner 25/09/2026 |
| DLG-104 | 25/09/2026 | Definire il perimetro dell'estensione di monitoraggio della salute script richiesta per BKL-043 F4 | Massimo Mainini seleziona tutti gli script di produzione Digital StarGate, inclusi quelli eseguiti fuori da EAGLE; resta da determinare quali workflow evento-driven/release costituiscano esecuzioni di script di produzione e quale inventario/receipt sia autorevole; servizi ospitati non sono script di per sé. Nessuna verifica runtime o attività di monitoraggio autorizzata | BKL-043 F4 | Owner Scope Selected / Repository-Only Design / Runtime Not Authorized | `docs/architecture/validation/BKL-043-F4-PRODUCTION-SCRIPT-HEALTH-EXTENSION-DRAFT-2026-09-25.md`; owner decision 25/09/2026 |
| DLG-105 | 25/09/2026 | Registrare la revisione indipendente aggiornata della qualità dei draft BKL-043 F4, comunicata dall'owner | Massimo Mainini riferisce che Leonardo Di Egidio approva la qualità dei draft aggiornati, inclusi perimetro all-DS degli script produttivi e mappa repository-wide, al PR head `854b15f6f50df3c0e2713d1ea3275889aebd5bbc`; resta una disposizione owner-reported e non è una review GitHub né approvazione di runtime/security/privacy | BKL-043 F4 | Updated Draft Quality Approved (Owner-Reported at Exact Head) / Runtime Not Authorized | `docs/architecture/validation/BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md`; comunicazione owner 25/09/2026 |
| DLG-106 | 25/09/2026 | Eseguire AI-assisted Architecture Review Board sul package documentale di preparazione BKL-043 F4 | ARB approva con limiti la preparazione repository-only; nessun blocker/major; inventario produttivo corrente e semantiche runtime restano gate futuri. La review non autorizza accesso live, log reali, implementazione o pilot | BKL-043 F4 | AI-Assisted ARB Approved — Preparation Only / Runtime Not Authorized | `docs/architecture/reviews/ARB-BKL043-F4-SHUTDOWN-AND-SCRIPT-HEALTH-DRAFT-2026-09-25.md`; technical head `58d29c05e3ea44d9a840991306db50b4331f70de` |
| DLG-107 | 25/09/2026 | Eseguire Release Quality sul package documentale BKL-043 F4 dopo ARB | RQ raccomanda merge condizionato dei soli draft documentali; il final publication head deve superare i sei workflow applicabili, rimanere zero-behind e mergeable. Pages/post-merge da verificare; nessuna promozione Cloud Run o attività runtime | BKL-043 F4 | Conditionally Ready for Merge — Exact-Head CI and Post-Merge Pending | `docs/architecture/reviews/RQ-BKL043-F4-SHUTDOWN-AND-SCRIPT-HEALTH-DRAFT-2026-09-25.md`; ARB `ARB-BKL043-F4-DRAFT-AI-001` |
| DLG-108 | 26/09/2026 | Migliorare il ranking advisory dell'Observation Planner per ordinare i target secondo le migliori finestre della notte e richiedere altezza target minima di 20° | Massimo Mainini approva la graduatoria basata sulla migliore finestra meteo-astronomicamente eleggibile e fissa il limite target a 20°; la finestra meteo resta comune, la Luna contribuisce dinamicamente tramite illuminazione, altezza e separazione, e il punteggio resta advisory/read-only. L'implementazione F9 usa una funzione euristica versionata, espone i componenti e non attribuisce readiness o autorità operativa | BKL-031 F9 | Owner Decision / Implementation and Review In Progress | conversazione owner 26/09/2026; `docs/architecture/scientific-assets/BKL-031-F9-Repeatable-Current-Night-Planner.md` |
| DLG-109 | 26/09/2026 | Registrare la preferenza owner per Cloud Run come candidato del witness indipendente BKL-043 | Massimo Mainini preferisce Cloud Run come receiver indipendente rispetto a GitHub Actions schedulato. È una preferenza di design: non seleziona configurazione, storage durevole, regione, identità, trasporto, limiti/costi, né autorizza risorse, traffico o spesa. GitHub come archivio resta non selezionato; le autorizzazioni separate per recorder locale di shutdown e riconciliazione storica restano aperte | BKL-043 F4 | Owner Preference Recorded / Exact Design and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-GITHUB-WITNESS-FEASIBILITY-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-110 | 26/09/2026 | Preparare il design repository-only del receiver Cloud Run per il witness indipendente BKL-043 F4 | Proposta receiver HTTPS Cloud Run con ledger oggetti Cloud Storage create-only; separa l'arrivo delle ricevute dalla rilevazione/alert per heartbeat mancanti, documenta opzioni e decisioni residue senza scegliere configurazione, identità, cadenza, retention o costi. Reviews esatte e approvazione runtime restano aperte; nessun accesso live, risorsa, traffico o spesa | BKL-043 F4 | Design Draft Prepared / Owner and Independent Review Pending | `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md`; fonti Google Cloud ufficiali consultate 26/09/2026 |
| DLG-111 | 26/09/2026 | Registrare le scelte owner sullo scopo del witness e sulla direzione d'identità per BKL-043 F4 | Massimo Mainini sceglie archivio ricevute e ricostruzione offline, senza alert entro una finestra definita; preferisce Workload Identity Federation senza chiavi statiche, subordinata a una verifica futura e separatamente autorizzata della disponibilità di un IdP sorgente supportato. Nessuna identità o configurazione è selezionata, nessun accesso live è autorizzato | BKL-043 F4 | Owner Design Decisions Recorded / Capability Verification and Exact Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-112 | 26/09/2026 | Definire la preferenza di resilienza geografica del ledger ricevute BKL-043 F4 | Massimo Mainini sceglie un ledger di ricevute in singola regione per il design. Riduce complessità di replica e costo rispetto alla replica geografica, mantenendo esplicita l'esposizione a interruzioni regionali; progetto e regione specifica, residenza, collocazione del receiver, retention e recupero restano da definire. Nessuna risorsa o spesa autorizzata | BKL-043 F4 | Owner Design Preference Recorded / Exact Location and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-113 | 26/09/2026 | Definire l'orizzonte preferito di conservazione delle ricevute BKL-043 F4 | Massimo Mainini sceglie 90 giorni come orizzonte di design, riducendo permanenza/esposizione rispetto a 12 mesi ma limitando l'analisi retrospettiva oltre tale periodo. Lifecycle, cancellazione effettiva, autorità, prova di cancellazione e smaltimento restano da progettare; non è configurata né approvata una policy runtime e Bucket Lock non è autorizzato | BKL-043 F4 | Owner Design Horizon Recorded / Retention Implementation and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-114 | 26/09/2026 | Definire il criterio per selezionare la regione del witness BKL-043 F4 | Massimo Mainini sceglie di confrontare costo, latenza e requisiti di residenza prima di selezionare una regione; non impone un vincolo esclusivo UE. La decisione è limitata alla futura valutazione progettuale: nessun account o risorsa cloud è stato ispezionato e la regione resta non selezionata | BKL-043 F4 | Owner Selection Criterion Recorded / Comparative Design Analysis Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-115 | 26/09/2026 | Definire quando fissare il tetto mensile di spesa del witness BKL-043 F4 | Massimo Mainini sceglie di fissare il tetto mensile solo dopo un confronto dei costi per configurazione e regione concrete. L'attuale stima resta indicativa; tetto numerico mensile e una tantum, billing owner, prodotti ammessi, limiti e stop action restano non selezionati. Nessuna risorsa o spesa autorizzata | BKL-043 F4 | Owner Cost-Ceiling Timing Recorded / Updated Estimate and Numeric Limits Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md`; `BKL-043-F4-COST-ESTIMATE-2026-09-25.md` |
| DLG-116 | 26/09/2026 | Definire la cadenza di design delle ricevute del witness BKL-043 F4 | Massimo Mainini sceglie una ricevuta al minuto, restringendo la granularità degli intervalli di silenzio rispetto a cadenze meno frequenti ma aumentando il volume delle richieste. È una decisione di design e non autorizza schedule, installazione, endpoint o esecuzione; timeout, retry, freshness e semantica UNKNOWN restano da definire | BKL-043 F4 | Owner Design Cadence Recorded / Contract Details and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md`; `BKL-043-F4-COST-ESTIMATE-2026-09-25.md` |
| DLG-117 | 26/09/2026 | Definire la soglia di design per marcare intervalli potenzialmente senza ricevute | Massimo Mainini sceglie circa due minuti senza una ricevuta ricevuta per marcare un intervallo candidato nel report offline. La soglia segnala solo una lacuna potenziale: non prova indisponibilità, causa o shutdown pianificato e non autorizza evaluator/alert live; limiti temporali e UNKNOWN devono conservare incertezza di clock e consegna | BKL-043 F4 | Owner Offline Gap Threshold Recorded / Boundary Semantics and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-118 | 26/09/2026 | Definire la gestione delle ricevute durante interruzioni di rete BKL-043 F4 | Massimo Mainini sceglie di conservare localmente le ricevute prodotte mentre EAGLE è operativo e inviarle alla riconnessione. Ciò consente backfill con source-observed time e receiver-received time distinti; non genera evidenza mentre EAGLE è spento. Coda locale, limiti, protezione, ack/retry, deduplica e revisione dei report dopo receipt tardive restano da definire; installazione non autorizzata | BKL-043 F4 | Owner Outbox/Backfill Design Direction Recorded / Contract and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-119 | 26/09/2026 | Definire la sopravvivenza della coda locale dopo riavvio o perdita di alimentazione BKL-043 F4 | Massimo Mainini sceglie che la coda locale sopravviva a riavvii e interruzioni inattese di alimentazione come obiettivo di design. La proprietà deve essere verificata sul meccanismo scelto e non è ancora una garanzia: semantica di flush/scrittura atomica, capacità, disco pieno, corruzione/recupero, ACL/cifratura e test di fault restano aperti. Nessuna installazione o attività runtime autorizzata | BKL-043 F4 | Owner Durability Objective Recorded / Mechanism, Failure Contract and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-120 | 26/09/2026 | Definire il comportamento quando la coda locale delle ricevute raggiunge il limite BKL-043 F4 | Massimo Mainini sceglie di conservare tutte le ricevute non confermate e segnalare esplicitamente la coda piena, senza espellere elementi pendenti. Finché non torna spazio, nuove ricevute non possono essere accodate durevolmente e devono apparire come evidenza mancante; il limite, la persistenza/visibilità del segnale e il recupero restano da definire. Nessuna installazione o attività runtime autorizzata | BKL-043 F4 | Owner Full-Queue Policy Recorded / Capacity, Signal Contract and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-121 | 26/09/2026 | Definire la forma dei limiti della coda locale delle ricevute BKL-043 F4 | Massimo Mainini sceglie limiti simultanei per byte e anzianità della coda. Il raggiungimento di uno dei due attiva il comportamento di coda piena senza eliminare ricevute non confermate; soglie numeriche e criterio temporale restano da calibrare su budget locale approvato, dimensione/cadenza ricevute e orizzonte offline desiderato. Nessuna ispezione di EAGLE o installazione autorizzata | BKL-043 F4 | Owner Dual Outbox Limit Policy Recorded / Numeric Thresholds and Runtime Authorization Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-122 | 26/09/2026 | Definire la fonte temporale per valutare l'anzianità della coda locale BKL-043 F4 | Massimo Mainini sceglie di usare l'ora di osservazione della sorgente quando la qualità dell'orologio è affidabile e di dichiarare l'anzianità incerta quando non lo è. L'incertezza non consente di assumere che il limite sia rispettato né di eliminare ricevute pendenti; i criteri di qualità dell'orologio e il comportamento di ammissione durante l'incertezza restano aperti. Nessuna ispezione di EAGLE o attività runtime autorizzata | BKL-043 F4 | Owner Queue-Age Time Basis Recorded / Clock-Quality and Uncertain-Age Contract Pending | conversazione owner 26/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-123 | 27/09/2026 | Definire l'ammissione di ricevute quando l'anzianità della coda è incerta | Massimo Mainini sceglie di sospendere l'ammissione durevole di nuove ricevute finché l'anzianità delle voci pendenti non è nuovamente valutabile. Le ricevute non confermate già in coda restano intatte; le nuove osservazioni non accodabili devono apparire come evidenza mancante e non possono essere considerate accettate da sola memoria volatile. L'ammissione riprende solo quando il limite d'anzianità può essere verificato. La regola può creare un gap esplicito durante l'incertezza dell'orologio; non autorizza correzione dell'orologio, eliminazione delle ricevute o attività runtime | BKL-043 F4 | Owner Fail-Closed Admission Policy Recorded / Clock-Quality Criteria and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-124 | 27/09/2026 | Rinviare la soglia numerica di anzianità della coda ricevute BKL-043 F4 | Massimo Mainini sceglie di non fissare ora il massimo di età della coda. La soglia sarà definita dopo avere stabilito dimensione massima della ricevuta, budget di storage locale approvato e orizzonte di recupero offline desiderato, considerando la cadenza selezionata. I valori byte/età restano non selezionati; nessuna capacità locale EAGLE può essere ispezionata o inferita in questa fase repository-only. Nessuna installazione o attività runtime autorizzata | BKL-043 F4 | Owner Deferral Recorded / Inputs and Derived Limits Pending / Runtime Not Authorized | owner decision 27/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-125 | 27/09/2026 | Definire l'orizzonte di recupero offline della coda locale BKL-043 F4 | Massimo Mainini seleziona 24 ore di indisponibilità della rete mentre EAGLE è operativo come orizzonte di design per conservare e recuperare ricevute; alla cadenza selezionata di una al minuto corrispondono fino a 1.440 record nominali, prima di overhead implementativi. Il periodo in cui EAGLE è spento è escluso perché non produce nuove ricevute. La scelta non fissa il limite massimo d'età né la capacità in byte: questi valori richiedono dimensione massima della ricevuta e budget storage locale approvato. Nessuna ispezione EAGLE o attività runtime autorizzata | BKL-043 F4 | Owner Recovery-Horizon Preference Recorded / Receipt Size, Storage Budget and Derived Limits Pending / Runtime Not Authorized | owner decision 27/09/2026; `BKL-043-F4-CLOUD-RUN-INDEPENDENT-RECEIVER-DESIGN-DRAFT-2026-09-26.md` |
| DLG-126 | 27/09/2026 | Includere un marcatore locale della richiesta di shutdown nel contratto BKL-043 F4 | Massimo Mainini approva di includere nel design un marcatore locale, registrato prima della richiesta di arresto, da riconciliare separatamente con l'evento nativo Windows di shutdown e con la successiva evidenza di boot. Il marcatore prova soltanto che la richiesta è stata annotata; non prova completamento dello shutdown, pianificazione o assenza di incidente. Senza riscontri indipendenti o revisione umana causa e intervallo restano UNKNOWN. Trigger, identità dell'operatore/meccanismo, writer, storage, durabilità e gestione degli errori restano da definire. Nessuna installazione, accesso EAGLE o lettura/importazione di log reali autorizzati | BKL-043 F4 | Owner Design Element Selected / Exact Contract and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-127 | 27/09/2026 | Limitare il marcatore BKL-043 F4 alla categoria del meccanismo senza identificativo individuale | Massimo Mainini sceglie che il marcatore di richiesta di shutdown registri soltanto la categoria controllata del meccanismo, senza nome, account, SID o altro identificativo individuale. La scelta riduce l'esposizione di dati personali ma non attribuisce la richiesta a una persona. La tassonomia controllata, il writer, il trigger, la conservazione e ogni uso runtime restano da definire; nessun recorder o accesso EAGLE autorizzato | BKL-043 F4 | Owner Data-Minimization Decision Recorded / Mechanism Vocabulary and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-128 | 27/09/2026 | Definire le categorie controllate del meccanismo nel marcatore di shutdown BKL-043 F4 | Massimo Mainini seleziona i valori `INTERACTIVE_LOCAL_REQUEST`, `APPROVED_AUTOMATED_REQUEST` e `UNKNOWN` per la sola categoria del meccanismo; `UNKNOWN` si usa quando la fonte non consente di stabilirla. Nessuna identità individuale è inclusa. I valori descrivono soltanto la categoria della richiesta annotata: non dimostrano completamento dello shutdown, pianificazione, causa o assenza di incidente. Writer, trigger, persistenza e attività runtime restano non autorizzati/in sospeso | BKL-043 F4 | Owner Controlled-Value Set Selected / Writer and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-129 | 27/09/2026 | Definire il comportamento del percorso di shutdown se il marcatore locale non può essere persistito | Massimo Mainini seleziona una direzione fail-closed per il solo percorso di richiesta controllato dal writer: se non è possibile persistere durevolmente il marcatore, quel percorso non emette la richiesta ordinata e rende visibile l'errore affinché una persona decida. La scelta non blocca controlli indipendenti/manuali del sistema operativo e non dimostra che il meccanismo possa garantire la durabilità; compatibilità, trigger, implementazione e revisione restano aperti. Nessuna installazione, modifica di controlli OS/sicurezza o attività runtime autorizzata | BKL-043 F4 | Owner Failure-Handling Design Direction Selected / Compatibility and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-130 | 27/09/2026 | Selezionare il modello di interazione per il marcatore locale di shutdown BKL-043 F4 | Massimo Mainini seleziona un comando locale dedicato che annota il marcatore prima di emettere la richiesta di arresto tramite lo stesso comando. La scelta restringe il percorso coperto e rende verificabile l'ordine marcatore-richiesta, ma non copre arresti avviati da altre interfacce o procedure. Implementazione, invocazione, writer, storage, compatibilità e revisione restano aperti; nessun comando è stato installato o collegato a EAGLE. Non autorizza accesso, scrittura runtime o modifica di controlli OS/sicurezza | BKL-043 F4 | Owner Interaction Model Selected / Implementation and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-131 | 27/09/2026 | Limitare il comando locale di shutdown BKL-043 F4 all'uso interattivo | Massimo Mainini sceglie che il comando locale dedicato sia utilizzato interattivamente da un operatore locale e non sia invocato da automazioni. `APPROVED_AUTOMATED_REQUEST` resta nel vocabolario controllato, ma non ha un trigger di produzione selezionato o autorizzato in questo design. Arresti da altri percorsi possono essere privi di marcatore e vanno riconciliati usando evidenze proprie senza inferire intenzione. Non è autorizzata alcuna implementazione, installazione o attività runtime | BKL-043 F4 | Owner Invocation Scope Selected / Implementation and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-132 | 27/09/2026 | Richiedere conferma esplicita prima di registrare il marcatore di shutdown BKL-043 F4 | Massimo Mainini sceglie che il comando interattivo richieda conferma esplicita prima di persistere il marcatore e inviare la richiesta di arresto. Se l'operatore annulla, il comando non invia la richiesta e non registra il marcatore di richiesta. La conferma è solo una prova della scelta operativa dichiarata, non dimostra pianificazione o causa. Nessuna implementazione o attività runtime autorizzata | BKL-043 F4 | Owner Confirmation Requirement Selected / Implementation and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-133 | 27/09/2026 | Definire la forma della conferma del comando di shutdown BKL-043 F4 | Massimo Mainini sceglie una conferma interattiva Sì/No; solo un Sì esplicito consente di proseguire. No, input vuoto o non valido e annullamento non devono produrre né marcatore né richiesta di arresto. Questa forma di conferma non prova pianificazione, causa o assenza di incidente. Nessuna implementazione o attività runtime autorizzata | BKL-043 F4 | Owner Confirmation Form Selected / Implementation and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-134 | 27/09/2026 | Mostrare host e azione prima della conferma di shutdown BKL-043 F4 | Massimo Mainini sceglie che il prompt mostri l'identità dell'host destinazione e dichiari chiaramente che verrà richiesta la procedura ordinata di arresto di quell'host. Solo dopo tale contesto si presenta la scelta Sì/No. L'identità mostrata deve essere verificata in un'eventuale fase runtime autorizzata; il prompt non prova che l'host sia quello corretto né che lo shutdown sia pianificato. Nessuna implementazione o accesso runtime autorizzato | BKL-043 F4 | Owner Confirmation Context Selected / Target Attestation and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-135 | 27/09/2026 | Impostare No come opzione predefinita nella conferma di shutdown BKL-043 F4 | Massimo Mainini sceglie No come opzione preselezionata nel prompt Sì/No; la procedura prosegue soltanto dopo un Sì esplicito. In caso di No, risposta assente/non valida o annullamento non si scrive il marcatore e non si invia la richiesta di arresto. Nessuna implementazione o attività runtime autorizzata | BKL-043 F4 | Owner Safe-Default Confirmation Policy Selected / Implementation and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-136 | 27/09/2026 | Consentire sessioni remote interattive per il comando shutdown BKL-043 F4 | Massimo Mainini sceglie di consentire l'invocazione interattiva del comando sia dalla console locale dell'host sia da una sessione interattiva remota, ad esempio RDP. “Locale” indica che il comando viene eseguito sull'host target, non che l'operatore sia fisicamente presente. L'invocazione automatizzata resta esclusa e non si registra l'identità personale. Verifica del tipo di sessione e implementazione restano da definire; nessuna attività runtime autorizzata | BKL-043 F4 | Owner Interactive Session Scope Selected / Detection and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-137 | 27/09/2026 | Consentire l'uso del comando shutdown a tutti gli account interattivi BKL-043 F4 | Massimo Mainini sceglie che qualunque account già dotato di accesso interattivo all'host possa invocare il comando, da console locale o sessione remota. La scelta non modifica account, gruppi o controlli di accesso OS e non autorizza configurazioni. Il marcatore non contiene nome account, SID o identità individuale; le automazioni restano escluse. Nessuna implementazione o attività runtime autorizzata | BKL-043 F4 | Owner Invocation Permission Scope Selected / No OS Access Changes / Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-138 | 27/09/2026 | Non registrare il tipo di sessione d'invocazione nel marcatore shutdown BKL-043 F4 | Massimo Mainini sceglie di non distinguere nel marcatore tra console locale e sessione remota interattiva. La modalità di accesso non sarà dedotta a posteriori dalle evidenze del marcatore; resta solo il contesto operativo noto al momento dell'invocazione, se disponibile altrove e validato indipendentemente. Questa scelta riduce dati e complessità di rilevamento, ma rinuncia a tale dimensione di riconciliazione. Nessuna implementazione o attività runtime autorizzata | BKL-043 F4 | Owner Session-Context Recording Omitted / Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-139 | 27/09/2026 | Aggiornare il margine dewpoint del planner meteo BKL-031 F9 | Massimo Mainini sceglie per ogni campione orario F9 di calcolare il margine come temperatura ambiente in °C meno dewpoint in °C: un risultato ≤3 °C è NO-GO, un risultato >3 °C supera questo controllo. Si applica a ogni riga della tabella e ai filtri delle finestre; dati mancanti restano NO-GO. È una regola advisory del planner e non modifica la soglia di readiness BKL-032 di 10 °C né gli interlock locali. Nessuna autorità operativa aggiunta | BKL-031 F9 | Owner Advisory Weather Threshold Selected / BKL-032 and Safety Boundaries Unchanged | owner decision 27/09/2026; `BKL-031-F9-Repeatable-Current-Night-Planner.md`; `docs/observation-planner/index.md` |
| DLG-140 | 27/09/2026 | Conservare la provenienza temporale degli eventi BKL-043 F4 | Massimo Mainini sceglie l'opzione A: conservare la rappresentazione originale del timestamp sorgente e il relativo fuso/offset; derivare l'istante UTC solo quando semantica della sorgente, fuso/offset e qualità dell'orologio rendono la conversione difendibile. Timestamp dell'evento e timestamp di persistenza del marcatore restano distinti. Fuso/ora legale ambigui, offset mancante o qualità dell'orologio incerta lasciano la normalizzazione UTC UNKNOWN senza correzioni silenziose. Scelta di contratto progettuale; nessun accesso a EAGLE, lettura/importazione log o attività runtime autorizzati | BKL-043 F4 | Owner Timestamp-Provenance Decision Recorded / Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-141 | 27/09/2026 | Distinguere conferma interattiva e persistenza del marcatore shutdown BKL-043 F4 | Massimo Mainini sceglie di conservare due timestamp distinti per il percorso interattivo: il momento in cui l'operatore conferma esplicitamente Sì e il momento in cui il writer riporta la persistenza durevole del marcatore. Entrambi restano distinti dal timestamp dell'evento OS di shutdown; ogni istante conserva rappresentazione sorgente e fuso/offset, con UTC derivato solo se difendibile secondo DLG-140. In caso di fallimento o impossibilità di provare la persistenza, l'istante di persistenza resta assente/UNKNOWN e il percorso controllato non invia la richiesta di shutdown. Prova e implementazione della persistenza restano aperte; nessuna attività runtime autorizzata | BKL-043 F4 | Owner Confirmation-and-Persistence Timestamp Decision Recorded / Persistence Evidence and Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-142 | 27/09/2026 | Non inferire timestamp UTC in presenza di ambiguità BKL-043 F4 | Massimo Mainini sceglie di conservare il timestamp originale e lasciare UTC `UNKNOWN` quando fuso, ora legale o evidenza di qualità dell'orologio sono ambigui. Non si ricostruisce l'offset per inferenza dalla sola località o da impostazioni storiche presunte dell'host. La scelta evita una precisione temporale non provata, ma può lasciare più intervalli non riconciliati; una conversione successiva richiede evidenza temporale adeguata. Nessun accesso a EAGLE, lettura/importazione di log reali o attività runtime autorizzati | BKL-043 F4 | Owner Fail-Closed Timestamp Normalization Decision Recorded / Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-143 | 27/09/2026 | Richiedere offset esplicito e qualità orologio documentata per normalizzare UTC BKL-043 F4 | Massimo Mainini sceglie l'opzione A: normalizzare un timestamp in UTC solo se la sorgente fornisce esplicitamente il fuso/offset e la qualità dell'orologio è documentata, oltre a una semantica temporale difendibile. Timestamp locali privi di offset, transizioni DST ambigue o qualità orologio non documentata restano nel formato originale con UTC `UNKNOWN`; non si ricostruisce l'offset da località o impostazioni host presunte. La soglia riduce falsi allineamenti ma può lasciare più intervalli non riconciliati. Nessun accesso a EAGLE, lettura/importazione log o attività runtime autorizzati | BKL-043 F4 | Owner Explicit-Offset and Clock-Quality Evidence Requirement Selected / Runtime Authorization Pending | owner decision 27/09/2026; `BKL-043-F4-SHUTDOWN-EVIDENCE-AND-HISTORICAL-RECONCILIATION-DRAFT-2026-09-25.md`; `BKL-043-F4-EXACT-PILOT-RUNTIME-AUTHORIZATION-DRAFT-2026-09-24.md` |
| DLG-144 | 27/09/2026 | Modificare la soglia dewpoint di readiness BKL-032 | Massimo Mainini sceglie per la readiness BKL-032 di calcolare il margine come temperatura ambiente meno dewpoint: margine ≤3 °C è `NO_GO`; solo un margine >3 °C supera questo controllo. Dato mancante/stale/conflict resta `INDETERMINATE`. Questa decisione sostituisce esclusivamente il componente dewpoint della soglia DLG-059 `<10 °C`; gli altri limiti meteo e le semantiche readiness restano invariati. Aggiornamento di decision-support read-only: nessuna modifica a device command, interlock fisici o Safety Authority e nessuna autorizzazione runtime aggiuntiva | BKL-032 | Owner-Authorized Threshold Amendment / Runtime Gate Unchanged | owner decision 27/09/2026; `BKL-032-TELEMETRY-SOURCE-MAPPING-2026-09-18.md`; `BKL-032-VALIDATION-AND-ACCEPTANCE-PLAN-2026-09-18.md`; `BKL-032-CLOSURE-2026-09-18.md` |
| DLG-145 | 28/09/2026 | Autorizzare l'analisi offline dell'export storico Windows fornito per BKL-043 F4 | Massimo Mainini autorizza la lettura offline e read-only dello snapshot EVTX fornito, limitatamente ai dati presenti nell'export (2025-10-02–2026-09-27), per determinare la copertura storica e correlare evidenze aggregate. L'autorizzazione non comprende ulteriori snapshot, accesso live a EAGLE, installazione, importazione degli export originali o payload grezzi nel repository, o attività runtime | BKL-043 F4 | Bounded Historical Snapshot Analysis Authorized and Completed / Runtime Not Authorized | owner authorization 28/09/2026; `BKL-043-F4-HISTORICAL-EAGLE-EXPORT-RECONCILIATION-2026-09-28.md` |
| DLG-146 | 28/09/2026 | Autorizzare la pubblicazione del riepilogo redatto della riconciliazione storica BKL-043 F4 | Massimo Mainini autorizza a registrare nel repository pubblico solo il riepilogo redatto e aggregato dell'analisi storica. Export grezzi, percorsi locali, identificativi, campi personali e payload non sono pubblicati. L'autorizzazione non chiude né amplia il gate runtime F4 | BKL-043 F4 | Redacted Aggregate Publication Authorized / Runtime Gate Unchanged | owner authorization 28/09/2026; PR #425; `BKL-043-F4-HISTORICAL-EAGLE-EXPORT-RECONCILIATION-2026-09-28.md` |


## 29/09/2026 — redesign visuale immersivo del portale

Richiesta owner in sessione: procedere con il redesign completo preservando dati e
contenuti delle pagine, quindi aggiornare i documenti tecnici. Scope implementativo:
shell Material condivisa, scene WebGL illustrative e opzionali, nessuna nuova
fonte o modifica di authority. La scelta Three.js procede dai prototipi richiesti;
la versione è vendorizzata e non è una dipendenza di dominio o del runtime EAGLE.

Stato aggiornato: owner ha richiesto di procedere; PR #429 integrata e workflow
Pages completato sul merge `2ea44f897b22a675cb8fd7bfe00734d86eaf6ddc`.
Review AI-assistite e limiti espliciti sono registrati nelle note di rilascio;
nessuna approvazione umana indipendente o prova fisica è implicita.
BKL-043 e la roadmap canonica non vengono modificati o dichiarati completati da
questa richiesta visuale. Riferimenti:
[implementazione](../ui/immersive-portal-implementation.md),
[note di rilascio](../releases/immersive-portal.md).

## 29/09/2026 — strumenti digitali nei pannelli status

### Collegamento visuale alla cupola osservata

Owner richiede CLOSED → esterno chiuso e OPEN → interno. L'incremento collega
soltanto il preset del modello al badge esistente; UNKNOWN resta neutro. Sono
mantenuti l'esplorazione manuale esplicita e il ritorno «Segui badge». Nessuna
modifica alla telemetria, alle soglie o all'autorità degli apparati. Dettagli,
test e rollback nella guida dell'implementazione immersiva; rilascio tracciato
nella PR dedicata.

Owner approva l'integrazione della proposta: quadranti 3D per EAGLE/meteo,
simboli di stato per gli apparati. La presentazione resta read-only e conserva
le policy governate; valori assenti/scaduti non diventano zero o percentuali.
Implementazione, correzioni di freshness delle precedenti barre, test e rollback:
[DSG-UI-INSTRUMENTS-001](../ui/digital-status-instruments.md).
Review, CI e pubblicazione saranno tracciate nella PR; nessuna closure BKL-050
o nuova autorizzazione di attività sugli apparati deriva da questa modifica.

## 29/09/2026 — cielo illustrativo collegato al forecast F9

Su richiesta Owner il badge ◎ di Observation Planner viene sostituito da immagini atmosferiche realistiche. La sintesi riusa la projection verificata e i campioni della notte già mostrati. Le convenzioni di scelta immagine sono esclusivamente visive: non alterano semafori, ranking, contratti dati o autorità. [Implementazione, limiti e rollback](../ui/planner-weather-sky.md). Review e pubblicazione tracciate nella PR; nessuna closure di capability scientifiche o operative.

## 29/09/2026 — navigazione visibile e inquadratura dell'atlante

Owner richiede di rendere visibili per gruppi logici le destinazioni poco esposte al di fuori del footer e di contenere interamente il globo del Planner. Si riusa la gerarchia MkDocs con collegamenti contestuali, mappa statica completa generata al build e menu laterale completato. Report e Planner sono accessibili dalla sezione Scienza. Nessun contenuto scientifico, dato o authority viene modificato. La camera atlas adatta la distanza all'area disponibile; l'osservatorio mantiene i preset esistenti. Audit, test e limiti nella guida di implementazione immersiva; rilascio nella PR dedicata.

## 29/09/2026 — continuità serale del Planner

Owner segnala forecast scaduto alle 20:00 locali. Causa: run 00 UTC con validità massima 18 ore e successivo refresh pianificato alle 18:15 UTC, soggetto a ritardi GitHub. Avviato recupero governato del run 12 UTC; autorizzazione Owner applicata alla correzione della cadenza: discovery oraria con skip dello stesso run/notte validi, polling pagina cinque minuti e invalidazione esplicita dei pannelli alla scadenza. Il limite di freshness e le policy scientifiche non cambiano; nessuna garanzia SLA né nuova autorità di comando. ADR-012 aggiornato e verifiche nella PR dedicata.


## 29/09/2026 — Roadmap leggibile e allineamento della hero Planner

Owner richiede badge meno ingombranti, un indicatore di progresso moderno e l'allineamento del Celestial Atlas. Si adottano dettagli nativi per testi estesi preservati integralmente, schede responsive e indicatore prospettico CSS alimentato dalla stessa projection. Cielo previsto e scena 3D condividono la seconda riga della hero, con disposizione verticale su mobile. Aggiornati documentazione tecnica e test di regressione; nessuna variazione a stato governato, fonti, calcoli o autorità. Review e pubblicazione registrate nella PR dedicata.


## 30/09/2026 — avvio parallelo BKL-049 F0

L’Owner autorizza SDK/licensing and feasibility, ricerca ufficiale, verifica tecnica non invasiva e documentazione su worktree/branch dedicato da origin/main aggiornato. BKL-043 resta corrente e aperta; monitor, pilot e PR #428/#438/#439 non sono modificati. Nessun codice di produzione, installazione, acquisto, elaborazione scientifica o accesso EAGLE è autorizzato. Versione PixInsight 1.9.4 build 1695 e stessa workstation Windows riconfermate dall’Owner, senza pubblicarne identità.

[Dossier F0](../architecture/assessments/BKL-049-F0-SDK-Licensing-Feasibility-Dossier.md): raccomandazione tecnica preliminare di continuare la verifica, senza approvare la cattura passiva universale. Restrizioni di licenza, esatto abbinamento SDK/ABI e interfacce cross-module/progetto restano gate aperti; F0 non conclusa, F1 non promossa. Questa registrazione non seleziona un’alternativa architetturale.

L’Owner ribadisce come obiettivo l’archiviazione dell’intero workflow PixInsight abbinato alle immagini della Scientific Image Gallery. Il piano e il dossier richiedono navigazione dall’immagine al workflow archiviato e correlazione esatta asset/run tramite AP14-W06, preservando AP-013. La matrice di supporto non autorizza riduzioni implicite dell’obiettivo; gap restano PARTIAL/UNAVAILABLE e una riduzione materiale richiede decisione Owner. Nessuna nuova autorizzazione a pubblicare immagini o a eseguire processing deriva da questa precisazione.


### 2026-09-30 — BKL-049 F0 autonomous evidence follow-up

During the Owner-authorized absence, official PCL/PJSR revisions were inventoried and twelve isolated synthetic contract probes reproduced existing boundaries, including order, capacity, privacy and image-binding gaps. See the [evidence addendum](../architecture/assessments/BKL-049-F0-Evidence-Addendum.md). No native code, install, runtime processing, vendor contact or production fix was performed. F0 remains open, PR draft; questions are held for the Owner return. The full workflow linked to gallery images remains the objective; BKL-043 stays current/next.


### 2026-09-30 — BKL-049 Owner-confirmed PixInsight upgrade

Owner confirmed the unified RC Astro repository, upgrade to PixInsight 1.9.5 build 1706 and working BlurXTerminator, NoiseXTerminator and StarXTerminator. Recorded as DECLARED evidence, superseding the installed 1695 baseline while retaining historical OAT. No native capture, scientific processing or independent validation is implied. Updated dossier and unsent vendor inquiry; F0 remains open and BKL-043 scope unchanged.


### 2026-09-30 — BKL-049 sanitized Owner-assisted history findings

Owner deferred PixInsight vendor contact, then authorized publication of documentation needed for the repository. Published a [sanitized evidence report](../architecture/assessments/BKL-049-F0-Owner-Assisted-History-Evidence.md) without raw exports or private asset names. Project history supplies RC Astro, nested-process, mask and recombination evidence; single-image final export showed a bounded omission. Overall PARTIAL, F0 OPEN; no F1 architecture, SDK implementation or catalog authority change. BKL-043 remains outside this work.


### 2026-09-30 — BKL-049 isolated export reader feasibility

Added an original standard-library nonexecuting reader for a bounded JavaScript export subset under experiments, with 27 synthetic tests and sanitized count observations on two privately supplied artifacts. See the [reader report](../architecture/assessments/BKL-049-F0-Nonexecuting-Export-Reader.md). No production importer, SDK dependency, execution, public raw data, PXP classification or scientific authority change; F0 remains open.


### 2026-09-30 — BKL-049 synthetic export-to-consumer feasibility

A fixed synthetic export traverses the nonexecuting research reader, an experiment-only DECLARED/PARTIAL sidecar and existing PXP/AP14-W06 validator, manifest, ledger, reconciliation, projection and read-model functions. Nine assertions verify preservation and fail-closed boundaries; no real source ingestion or production contract change. See the [pipeline report](../architecture/assessments/BKL-049-F0-Synthetic-Pipeline-Experiment.md). F0 remains open; BKL-043 unchanged.


### 2026-09-30 — BKL-049 synthetic identity boundary and F0 consolidation

Ten generated-file scenarios characterize a research identity envelope, including a counterexample showing that replaced trust anchors defeat an authenticity claim. Updated G3/G4 evidence status without closing F0 or altering AP-013/AP14-W06. See the [identity experiment](../architecture/assessments/BKL-049-F0-Identity-Packet-Experiment.md). No real images accessed, public raw data, vendor contact or BKL-043 changes.


### 2026-09-30 — BKL-049 real final-file identity and private evidence index

Owner-specified XISF hashing established a real final-file identity; a different-project candidate was explicitly excluded. Local records and the original project export were fingerprint-checked without decoding pixels or publishing raw sources. Subsequent bounded header inspection found the matching recombination and two additional saved steps, DynamicCrop and CurvesTransformation. See the [sanitized index report](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). Association is corroborated by embedded text but not independent execution evidence; coverage remains PARTIAL, gallery binding UNRESOLVED within inspected fixture scope, F0 OPEN. No scientific catalog writes or BKL-043 changes.


### 2026-09-30 — BKL-049 repeatable bounded header reader

An isolated counts-only XISF header reader reproduces the three-instance final-file observation and explicitly scopes history to its image. Synthetic malformed/unsupported input checks pass; attached history and full-workflow capture remain unsupported. See the [evidence report](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). No pixel reads beyond the header, image mutation, production adapter or F0 acceptance; BKL-043 unchanged.


### 2026-09-30 — BKL-049 published gallery boundary verified

Read-only HTTP checks confirmed the published gallery selects the three-entry bounded fixture and the published gallery/archive JSON equals the checked-in data at `9058402e`. Documented the required real version, upstream branch, mask and governed gallery associations without changing fixtures or scientific authority. See the [evidence and association sequence](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 OPEN; no upload, processing, vendor contact or BKL-043 intervention.


### 2026-09-30 — BKL-049 consolidated F0 recommendation, no false closure

Reconciled the plan's obsolete 1695 target and dossier's obsolete live-gallery access statement. Consolidated evidence for all five requested research subjects and the negative recommendation for a universal passive native recorder, with retained artifacts as a conditional research candidate. Separated F0 evidence/decision gates from later build and production gallery OAT. Owner scope decision, SDK-dependent disposition and supported extraction/continuity evidence remain open. See the [dossier completion boundary](../architecture/assessments/BKL-049-F0-SDK-Licensing-Feasibility-Dossier.md#10-completion-boundary-and-recommendation-for-decision). No F0 closure, F1 promotion, vendor contact or BKL-043 change.


### 2026-09-30 — BKL-049 retained project structural evidence

Owner-selected project bundle located. Read-only bounded XML structure inspection found five image-window elements and additional processing/mask structures; raw blocks, seal and calibration directories were not inspected. Structural element counts do not become executed-step evidence or a supported XOSM importer. Private index fingerprint retained outside the repository; see the [sanitized report](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 OPEN.


### 2026-09-30 — BKL-049 project/export/XISF content corroboration

Nonexecuting structural comparisons matched the MAIN export's 19 class labels/order and all three FINAL parameter/table/time representations against the XISF header. A separate initial ImageIntegration and two RangeSelection views expose additional coverage/identity questions. No XOSM semantic support, executed-event promotion, pixel reads or catalog writes are claimed. See the [cross-artifact report](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 remains OPEN.


### 2026-09-30 — BKL-049 bounded parameter comparison and mask disambiguation

Compared 303 direct MAIN assignments: 129 supported value comparisons match; 174 remain outside direct comparison and are not treated as missing or equivalent. One RangeSelection candidate matches all seven supplied values; another differs in three. This corroborates configuration identity without asserting historical mask-version or execution proof. See the [parameter comparison](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). No production mapping, scientific processing or F0 closure.


### 2026-09-30 — BKL-049 Curves representation comparison

Pinned official parameter definitions support comparison of 66 curve-table assignments and 66 interpolation enums, all matching retained project/export representations. Direct MAIN comparison now corroborates 261/303 assignments, with 42 unresolved; nested PixelMath remains separately unverified. Two official source fingerprints added, no vendor source redistributed. See the [follow-up evidence](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 OPEN, no automatic-capture or historical runtime claim.


### 2026-09-30 — BKL-049 nested PixelMath comparison

All 78 assignments across three nested PixelMath instances match the retained project representation, including exact expression text without evaluation. Two official parameter-definition fingerprints support enum comparison. Cumulative MAIN assignment coverage is 339/381, with 34 RC Astro and eight other representation questions unresolved. This is not workflow completeness or execution proof. See the [consolidated comparison](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 OPEN; no image or production changes.


### 2026-09-30 — BKL-049 non-RC representation checks resolved for supplied export

Seven symbolic enum labels agree directly; the remaining MultiscaleMedianTransform table agrees in all 35 cells using explicit source column labels. Consolidated supplied MAIN assignment correspondence is 347/381, leaving 34 RC Astro fields unresolved. This is bounded artifact comparison, not a general supported importer, model-version equivalence or workflow completeness. See the [current evidence](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 OPEN.


### 2026-09-30 — BKL-049 RC Astro preservation boundary and evidence-index successor

Two-sided RC parameter inventory found 34 export-only and 20 project-only occurrences. Official schema-change documentation does not establish their full equivalence. Preserve original and exported representations separately; never treat 347/381 correspondence as a completeness score. A private successor index verified 13 analysis records while retaining the original index unchanged. See the [archival consequence](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 OPEN, no source-image copies or production changes.


### 2026-09-30 — BKL-049 RC schema-change versus migration matrix

Consolidated the accumulating evidence report and distinguished 11 officially documented changed/removed project-only RC parameter occurrences from nine without established mapping. These explanations do not resolve 34 export-only assignments or establish reversible migration. Owner reported current BlurXTerminator, NoiseXTerminator and StarXTerminator 2.6.9 (DECLARED). No historical model/runtime identity inferred. See the [current report](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 OPEN and native implementation not authorized.


### 2026-09-30 — BKL-049 current RC update chronology separated from historical models

Owner confirmed the three RC tools were updated today. Retained-project presence-only inspection found nonempty model-file references in six RC instance elements across MAIN/STARS, without following paths or identifying model binaries. Current 2.6.9 declarations cannot certify May runtime/model versions. See the [chronology and model-reference boundary](../architecture/assessments/BKL-049-F0-Real-Identity-Evidence-Index.md). F0 OPEN; no installation, processing or image change by the assistant.

Owner backup availability response: UNKNOWN, not absent. Preserve the historical model-identity gap without restore or broad filesystem search.


### 2026-09-30 — BKL-049 SYN-01 ready for specific Owner authorization

Prepared a concrete Owner-operated 64×64 synthetic PixelMath sequence with independent expected order and expressions, followed by XISF save/reopen and supported UI history exports. It tests retained artifact coverage without native code, SDK, RC Astro, real-image processing or vendor contact. The exact scope and stop conditions are in the [protocol](../architecture/assessments/BKL-049-F0-Vendor-Inquiry-and-Probe-Protocol.md#4-concrete-next-experiment-syn-01-owner-operated-retained-history-check). NOT AUTHORIZED/NOT EXECUTED; F0 OPEN. Specific approval is required by the Owner's initial runtime/processing constraints.


### 2026-09-30 — BKL-049 SYN-01 authorized and post-reopen text corroborated

Owner specifically authorized and performed the synthetic sequence, then supplied a post-reopen three-entry export. Manual comparison matches 78 parameter assignments plus recorded start/duration fields to the separate pre-save texts. Exact XISF location requested for pending S6 header/integrity verification. No assistant PixInsight control, pixel measurement, original export-byte verification or universal capture claim. See the [bounded result](../architecture/assessments/BKL-049-F0-Vendor-Inquiry-and-Probe-Protocol.md#5-syn-01-result-beforeafter-pasted-history). F0 OPEN.


### 2026-09-30 — BKL-049 SYN-01 file inspection completes bounded persistence proof

Owner-selected synthetic XISF contains the three planned ordered instances, all 78 matching parameters and start timestamps; two durations differ from displayed text by sub-microsecond precision, retained explicitly. Header metadata matches the synthetic configuration. File fingerprint recorded privately, no pixel decoding/modification. S6 completed and SYN-01 has a positive bounded outcome; native automatic capture and F0 remain open. See the [file result](../architecture/assessments/BKL-049-F0-Vendor-Inquiry-and-Probe-Protocol.md#6-syn-01-file-verification-and-bounded-outcome).


### 2026-09-30 — BKL-049 SYN-02 negative control prepared

Prepared a separate Owner-operated Save As/reopen of the existing synthetic image with per-save history disabled, new filename only and no reprocessing. Missing history must remain UNAVAILABLE, never COMPLETE or silently backfilled from SYN-01. Original SYN-01 integrity will be rechecked. Specific authorization remains pending because SYN-01 excluded this variant. See the [protocol](../architecture/assessments/BKL-049-F0-Vendor-Inquiry-and-Probe-Protocol.md#7-syn-02-history-disabled-negative-control-prepared-for-approval). F0 OPEN.


### 2026-09-30 — BKL-049 SYN-02 authorized negative control verified

Owner explicitly authorized the history-disabled synthetic Save As/reopen and reported an empty History Explorer. File inspection found no direct image history property; reader result UNAVAILABLE. SYN-01 original digest remains unchanged. No pixel decoding, history backfill, image writes or COMPLETE zero-step claim. See the [negative-control result](../architecture/assessments/BKL-049-F0-Vendor-Inquiry-and-Probe-Protocol.md#8-syn-02-result-missing-history-preserved-as-unavailable). F0 OPEN.


### 2026-09-30 — BKL-049 F0 evidence checkpoint after SYN-01/SYN-02

Updated the support matrix and G3 to include the completed positive/negative retained-history tests. Distinguished their bounded result from native automatic capture, historical completeness, licensing and gallery acceptance. No repetitive PixelMath test or implementation promotion is justified by these results. See the [review checkpoint](../architecture/assessments/BKL-049-F0-SDK-Licensing-Feasibility-Dossier.md#11-f0-evidence-review-after-controlled-positive-and-negative-tests). F0 OPEN; BKL-043 current, no new runtime authorization.


### 2026-09-30 — BKL-049 Owner retains integral automatic capture

Owner explicitly retained automatic entire-workflow capture; an archive of available history may support but not replace it. Scope question settled without accepting technical feasibility. F0 gate NOT PASSED/OPEN; no F1 promotion, vendor contact, install or new runtime permission. Updated backlog to accurately include authorized SYN-01/SYN-02 instead of the obsolete no-PixInsight-activity statement. See the [gate disposition](../architecture/assessments/BKL-049-F0-SDK-Licensing-Feasibility-Dossier.md#12-owner-decision-integral-automatic-capture-retained). BKL-043 remains current.


### 2026-09-30 — BKL-049 scope supersession: partial archive accepted, gallery binding mandatory

Owner explicitly changed the earlier integral-capture decision and confirmed acceptance of available/partial workflow evidence **with mandatory correct image-to-workflow linkage in the gallery**. The previous scope reconfirmation is superseded, not erased. Revised plan, ADR planning amendment, backlog and canonical roadmap retain partial/unavailable semantics and exact governed identity. Native-only feasibility gates become inapplicable to the non-SDK route, not retrospectively passed. F0 remains open for revised review; no F1/production promotion or new runtime/catalog/vendor authority. BKL-043 remains current. See the [current plan](../architecture/assessments/BKL-049-PixInsight-Native-Workflow-Capture-Module-Plan.md).


### 2026-09-30 — BKL-049 revised-scope F0 technical assessment ready

Recommended detailed architecture review for the explicitly selected available-history export route, with XISF as supplementary evidence and mandatory exact gallery image/version linkage. Native dependencies are outside this route; retained research findings are not declared resolved. RC/history gaps are acceptable if disclosed; missing or wrong image association is not. Assigned concrete retention/privacy, PXP context, identity/digest/uniqueness, derivative and end-to-end obligations to F1/F4/F5. Technical review package ready, formal F0 gate OPEN pending review/delivery; no F1 promotion or production change. See [assessment](../architecture/assessments/BKL-049-F0-SDK-Licensing-Feasibility-Dossier.md#13-revised-f0-exit-assessment-and-transfer-obligations).


## 2026-09-30 — BKL-049 F0 accepted after review and delivery

La [riconciliazione F0](BKL-049-F0-ACCEPTANCE-2026-09-30.md) registra PR #445, merge `fc281eb80342c746303c58c2d2a8f61d134a5f5b`, review ARB/RQ e 17/17 workflow post-merge SUCCESS con Pages verificato. F0 è accettata nel perimetro archivio parziale con collegamento obbligatorio immagine/versione–workflow. Questa decisione successiva supera gli stati F0 OPEN precedenti; F1 è pronta per progettazione dettagliata, non ancora accettata. BKL-049 resta aperta e BKL-043 corrente. Nessuna funzionalità gallery reale, codice di produzione o autorità runtime viene dichiarata completata.


## 2026-09-30 — BKL-049 F1 detailed architecture prepared

Following F0 acceptance/reconciliation PR #448 (`88445810ff6e2f2091a2a69ade8dd6cca029b72f`, 17/17 post-merge SUCCESS and Pages verified), prepare [F1](../architecture/assessments/BKL-049-F1-Workflow-Archive-Architecture.md) for separate review: nonexecuting artifact import, source retention, truthful PXP mapping, upstream identity guard and minimized gallery projection. No production code, real asset registration or raw-source publication is included. BKL-043 remains current; F1 is not accepted before its review/delivery evidence.


## 2026-09-30 — BKL-049 F1 accepted, F2 bounded importer prepared

F1 PR #449 passed separate ARB/RQ (zero findings), 17/17 exact-head and 17/17 post-merge workflows at `32050f0a12ac1942c017f393c17b2e52466d6bd5`; Pages verified. [F2](../architecture/assessments/BKL-049-F2-Bounded-Importer-Implementation.md) implements selected nonexecuting import/private retention only, with synthetic tests and explicit skipped local symlink coverage to be exercised in Linux CI. No real private import, PXP delivery, catalog registration, scientific processing or gallery publication occurred. BKL-043 remains current.


## 2026-09-30 — BKL-049 F2 accepted; F3 private declared-evidence adapter

F2 PR #450 accepted after separate ARB/RQ, cleanup-outcome remediation and 19/19 post-merge workflow successes on `b57adb0e8ee8d43b5bf7d5e05a718341520128ab`; Pages verified. [F3](../architecture/assessments/BKL-049-F3-Declared-Evidence-Adapter.md) adds a private source-bound DECLARED/PARTIAL PXP adapter with exact lexical preservation and synthetic AP14-W06 compatibility tests. No real catalog association/publication or observed-execution promotion. Owner-declared external origin of the demonstration material will remain external; no Digital StarGate session is inferred. BKL-043 current.


## 2026-09-30 — BKL-049 F3 accepted; F4 exact-binding guard increment

F3 PR #451 passed separate ARB/RQ, 20/20 exact-head checks and 19/19 post-merge runs at `f689bea2d0b0aba11774c589d47669486bf61978`; Pages verified. The [F4 guard](../architecture/assessments/BKL-049-F4-Exact-Binding-Guard.md) checks selected governed identities, independent measurements and source-bound Owner association before AP14-W06. Synthetic-only implementation; full F4 remains open for immutable retention/delivery and a real eligible external-origin asset/context. No real scientific publication or catalog registration. BKL-043 stays current.


## 2026-09-30 — BKL-049 F4 guard delivered; preview provider selected

The F4 guard increment passed separate ARB/RQ after M01/M02 remediation, 19/19 exact-head checks and 19/19 post-merge runs at `171a42b09e7191563210a47b85a84f19a0f8f468` (PR #452); Pages verified. Full F4 remains open for private retention/delivery and real authoritative association. Owner confirmed absence of an online image space and selected the [dedicated Google Cloud preview architecture](../architecture/assessments/BKL-049-Public-Preview-Hosting-Proposal.md), with a EUR 5/month monitoring objective, not a guaranteed cap. This does not authorize new/extracted credentials or workload-identity reuse, resource activation, image changes or public upload. Bounded metadata reads with the existing interactive user session remain within the standing noninvasive-work authorization. BKL-043 remains current; external-origin image context is not replaced with a fabricated observatory session.


## 2026-09-30 — BKL-049 policy preflight completed; private bucket plan prepared

PR #453 is post-merge verified at `731cc8ce1dd3322d088ca15811cd1476ed1a332a` with 17/17 successful runs and live Pages verification. The Owner separately authorized only Organization Policy API activation and four effective-policy reads; activation and reads succeeded. The four selected constraints do not prohibit the candidate configuration at read time; resource permissions and publication remain unproven. The [hosting plan](../architecture/assessments/BKL-049-Public-Preview-Hosting-Proposal.md#reviewable-next-operation-empty-private-preview-bucket) now specifies one empty private bucket with enforced public-access prevention, requiring explicit resource authorization. No bucket, IAM grant, budget, image upload or publication occurred. Monitoring recipients and real image/catalog/privacy gates remain open. BKL-049 stays open; BKL-043 remains current.


## 2026-09-30 — BKL-049 private storage verified; immutable workflow handoff prepared

PR #454 passed separate ARB/RQ, 7/7 exact-head and 7/7 post-merge workflows at `454129a8847dc31f13f9c559aad8326a0480f642`, with Pages verified. Explicit Owner authorization enabled one empty private preview bucket only; configuration, no public members and zero objects were verified. Monitoring/upload/publication remain inactive; the Owner selected only the existing account email for future alerts. The F4 private delivery increment retains source and guarded binding atomically and revalidates current authority before private AP14-W06 handoff. Synthetic tests do not establish real catalog context, publication or OAT. BKL-049 remains open and BKL-043 current.


## 2026-09-30 — BKL-049 dedicated cost-alert plan prepared

The [exact alert plan](../architecture/assessments/BKL-049-Public-Preview-Hosting-Proposal.md#exact-alerts-only-activation-plan) uses the existing APIs, the Owner-selected account email only, a dedicated preview-bucket label and EUR 5 monthly alerts at 50/80/100%, excluding credits and default IAM recipients. It leaves the general project budget untouched and requires specific activation authority. Label attribution/email delivery and trial-account continuity remain explicit operational gates; no account upgrade, image upload or public access is included. The private workflow delivery implementation is integrated via PR #455, merge `a57927934431586421092e2684a29259606b7605`, after 17/17 exact-head checks and zero ARB/RQ findings; post-merge verification is pending at this entry. BKL-049 remains open and BKL-043 current.


## 2026-09-30 — BKL-049 real export compatibility and label-command correction

The real selected export was retained privately but exceeded importer 1.0's string limit. A versioned 1.1 profile raises only that bound to 16,384 characters and preserves historical packet verification. A read-only dry run parsed all 21 process instances/381 assignments without execution or public release. The Owner declared acquisition date 2026-05-27, precision day only; no time or timezone is inferred. PR #455 is accepted with 16/16 post-merge runs and live Pages verified.

The authorized preview label attempt failed locally on an unsupported CLI flag, before cloud mutation. The [corrected installed-command path](../architecture/assessments/BKL-049-Public-Preview-Hosting-Proposal.md#label-command-correction-after-authorized-attempt) preserves the three-write authorization using the supported single-key update and before/after private configuration checks, without claiming a caller-pinned atomic concurrency guarantee. A read-only gsutil probe lacked configured credentials and was abandoned without login or extraction. Channel/budget activation remains pending. BKL-049 stays open, BKL-043 current.


## 2026-10-01 — BKL-049 authorized monitoring and real reimport evidence

Record the completed Owner-authorized preview-only label/email/budget configuration and the profile-1.1 real private reimport. [Hosting execution receipt](../architecture/assessments/BKL-049-Public-Preview-Hosting-Proposal.md#authorized-monitoring-execution-receipt-2026-10-01) and [real importer evidence](../architecture/assessments/BKL-049-F2-Bounded-Importer-Implementation.md#real-retained-source-reimport-2026-10-01) preserve the exact limits. No image was uploaded or published; billing attribution and email delivery are not claimed tested. The pre-existing general budget remains unchanged.

The Owner supplied the selected acquisition date (day precision) and subject label, both DECLARED and retained in private receipts. No time, timezone or independently verified astronomical designation is inferred. External origin and exact preview-to-original derivation remain Owner declarations, not Digital StarGate acquisition evidence or catalog acceptance. Real AP-013/AP-014 context, exact gallery binding and selected public preview/projection acceptance remain open; no fixture may substitute for them. BKL-043 remains the current open package; its monitor, pilot, EAGLE and protected PRs remain outside this increment.

## 2026-10-01 — BKL-043 F4: riesame eseguibile accettato, lifecycle pendente

L’Owner accetta il riesame conclusivo v2 e l’ultima prova GET autenticata estranea nel solo perimetro documentato, quindi richiede l’allineamento della roadmap. Le precedenti accettazioni reporter quattro esiti, cinque fixture integrate, task/heartbeat e cost-stop documentale restano valide; nessuna nuova esecuzione è autorizzata. Il [riepilogo tecnico minimizzato](BKL-043-F4-STATUS-2026-10-01.md) mantiene F4 OPEN per lifecycle realmente maturato e successiva accettazione finale complessiva; F5 resta Planned e subordinato a F4. Evidenze operative private, nessun account o payload pubblicato. Nessuna modifica al lavoro BKL-049.


## 2026-10-02 — PixInsight portal importer 1.2

The Owner requests adapting the portal to the complete available-history export. Adopt a versioned 131,072-character string bound for new imports, preserving old profile verification and all other bounds. Local private verification parses all 49 processes without truncating the spectral parameter. No real image or workflow is uploaded or published by the reader release. [Compatibility, synthetic evidence and governed runtime rollout](../architecture/assessments/BKL-049-Portal-Importer-1.2.md) retain manual scientific acceptance and the existing cloud authorization.

## 2026-10-05 — M27 riconciliata e pilota PixInsight IA sul PC Owner

L’Owner autorizza documentazione/roadmap/handover cumulativi e poi il pilota locale. Registrata l’ultima M27 elaborata nativamente, esportata e pubblicata al posto della precedente, con 16 associazioni Owner-declared. Le evidenze importate restano PARTIAL/NOT_ESTABLISHED. Selezionato il PC Owner per il primo test personale, un job per volta, copie dei master e nessun nuovo provider a pagamento. BKL-049 archive resta chiusa; BKL-049-EXT-PIAI è un’estensione separata in progress. [Piano](../architecture/assessments/BKL-049-EXT-PIAI-Local-Pilot.md) e [handover](HANDOVER_2026-10-05-BKL049-PIXINSIGHT-AI.md). La licenza installata non attesta diritti commerciali/multiutente; nessun worker remoto o modello API è già implementato. Nessuna authority dispositivi/Safety introdotta.

## 2026-10-05 — PixInsight IA P1 native preflight

Dopo la consegna documentale #478 viene eseguito il preflight locale. Un contenitore multi-image è prima rifiutato e poi selezionato tramite indice esplicito/dimensioni attese. Quattro master invariati e 12 costruttori disponibili; nessuna elaborazione o chiamata provider. P2/P3 restano successivi; licenze/modelli/versioni plugin non sono certificati. [Evidenza minimizzata](evidence/BKL-049-PIAI-P1-2026-10-05.json).

## 2026-10-05 — PixInsight IA P2 controlled local executor

Implemented the authorized local-file processing boundary with a fixed linear recipe, per-root reservation, verified Windows exclusive handle, copied inputs, pinned executor snapshot, private native journal and data-only workflow export. Native completion, pre-cancel and replay refusal passed; originals unchanged. P3 scientific/visual validation and P4–P6 remote integration remain separate. No cloud/model/device/portal authority added. [Plan](../architecture/assessments/BKL-049-EXT-PIAI-Local-Pilot.md) and [evidence](evidence/BKL-049-PIAI-P2-2026-10-05.json); delivery reviews tracked at the exact PR head.

## 2026-10-05 — PixInsight IA P3 nonlinear local trial

Owner requests continuation after P2 delivery. Extend the trusted local boundary with an explicit M27 recipe on copies, actual native plugin processing, separate luminance/colour/stars, recorded masks and bounded streaming pixel verification. Preserve published M27 and available-history classifications. Generic reviewed preset defaults are public code; actual per-run sources, paths, hashes, model files and image products remain private. Scientific/colour acceptance remains Owner review; provider, paid API, remote transport, portal integration and multiuser rights are separate P4–P6 decisions.

P3 native technical/visual trial completed; [minimized evidence](evidence/BKL-049-PIAI-P3-2026-10-05.json): 29 actions, 15 checkpoints, finite normalized final pixels, unchanged originals, native cancel/selection/replay rejection and full-field/100% comparison. Prior published M27 retains stronger internal contrast; Owner acceptance remains required. Available History: 13 views, 47 steps, 82 instances, imported as data without promoting completeness/execution classifications. Exact-head CI/review and post-merge delivery are tracked on the PR; no remote/provider/portal activation.

## 2026-10-05 — P4 session-assisted protocol candidate

Consegna P3 completata: PR #481, head `ce819ea192a30522f2c168631a0c1b05f77adfd9`, merge `342a169dbc87433da971f1660a239e6dc5a6b343`; 17 controlli exact-head e 16 workflow post-merge SUCCESS, ARB/RQ AI-assistite separate e sequenziali senza finding finali, Pages effettive verificate. Supera le indicazioni storiche di consegna P3 ancora pendente; acceptance scientifica Owner aperta.

L’Owner sceglie `SESSION_ASSISTED`: assistente di questa sessione, zero nuove chiamate API IA a pagamento. Implementati coda privata con CAS/backup, identità persistente senza scadenza o riassegnazione offline, autenticazione distinta Google Owner/credenziale worker e adapter PC HTTPS in uscita con allowlist locale. Preparazione una sola volta, retry di messaggi identici, cancellazione P2, raccolta solo dopo conferma di arresto nativo, recupero conservativo. Nessun avvio automatico PixInsight o modello cloud autonomo.

[Pacchetto operativo e proposta concreta](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/main/infrastructure/pixinsight-pilot): servizio Cloud Run separato, identità/registry e due bucket privati per soli stati, min=0/max=1, 1 CPU/512 MiB. Nuova infrastruttura potenzialmente a pagamento e credenziale dedicata richiedono approvazione prima di creazione/attivazione. Nessuna risorsa o credenziale creata, nessun OAT cloud/Google/TLS nativo dichiarato. Test persistenti sintetici e HTTP loopback reali restano distinti da runtime operativo. P4 resta aperta per attivazione; P5/P6 e acceptance Owner restano successivi. Archivio/M27 pubblicata e autorità dispositivi/Safety invariati.

## Snapshot precedente — P4 Owner approval and bounded cloud activation

L’Owner ha approvato le risorse e la credenziale dedicate il 5 ottobre. PR #482 consegnata: head `875cc375a130268b4be98b28ad11a7c8c11e4552`, merge `e000a3b96c980c22d47967e26fb5e79633c3d249`; 16 CI exact-head e 16 workflow post-merge SUCCESS, ARB/RQ AI-assistite separate e sequenziali senza finding finali, Pages effettive verificate.

Il nuovo servizio Cloud Run è attivo su immagine verificata per digest, con identità/registry e due bucket privati versionati separati. Credenziale PC generata e protetta con Windows User DPAPI, solo digest al server. Collegamento PC HTTPS reale e dieci controlli HTTP PASS; nessuna nuova API IA, porta PC in ingresso, esecuzione nativa automatica o pubblicazione. La [ricevuta di attivazione](evidence/BKL-049-PIAI-P4-ACTIVATION-2026-10-05.json) e il [runbook](PIAI-P4-CLOUD-ACTIVATION-2026-10-05.md) distinguono prove reali e gate ancora aperti.

Autenticazione Google Owner e prova nativa tramite trasporto non ancora eseguite. Pagina diagnostica P4 separata dalla navigazione principale: prova sintetica crea/legge/annulla, credenziale solo in memoria, destinazione approvata fissata per digest. Non abilita P5 né comandi scientifici dal portale. P4 OAT/P5/P6 e acceptance Owner restano aperti. M27 pubblicata e autorità dispositivi/Safety invariate.

## 2026-10-05 — P4 Owner access and bounded native transport OAT

Autenticazione Google Owner reale PASS sulla pagina diagnostica: creazione sintetica, ripetizione idempotente, annullamento e lettura CANCELLED/NONE. Google valido non-Owner negato e stale-create CAS reale negato senza mutazione. Riavvio del servizio sullo stesso digest e perdita deliberata dell’ack PREPARING dopo commit remoto: stessa richiesta recuperata, una preparazione; ciclo ripetuto con otto file identici.

Trasporto nativo sul PC verificato con due fixture amministrative isolate: pre-cancel con zero processi/output; M27 non lineare COMPLETED con 29 azioni, 15 checkpoint e 29 istanze workflow, originali invariati, finale Float32 RGB 4634×2808 e tutti i pixel finiti in [0,1]. Clipping misurato, non certificato assente. Raccolta dopo arresto PixInsight, prenotazioni chiuse e report remoto verificato. Questa prova usa Broker/BackedUpStore tramite CLI Owner amministrativa: non attesta ancora la creazione di un job scientifico dal comando HTTP/UI Owner. La prova HTTP Owner separata è sintetica; executionEvidence resta WORKER_REPORTED_NOT_ATTESTED, publication=NONE.

P4 ha ora una prova tecnica nativa circoscritta; CAS GCS concorrente reale PASS tramite CLI Owner amministrativa: due scritture degli stessi bytes di coda terminale, una accettata e una rifiutata per generazione obsoleta, backup verificato e stato logico invariato. Concorrenza sulle route Owner HTTP soltanto sintetica; acceptance operativa più ampia resta aperta. P5 comando scientifico/sessioni/preview/provenance, P6 e acceptance scientifica Owner sono successivi. SESSION_ASSISTED, zero nuove chiamate API IA; M27 pubblicata e autorità dispositivi/Safety invariate. Evidenza privata conservata; ricevuta pubblica minimizzata e runbook collegati sopra. CI/review/merge e Pages di questa riconciliazione sono da verificare sulla PR di consegna.

Osservazione reale dopo oltre 120 secondi senza contatto: OFFLINE diagnostico, stesso job/root ancora RUNNING, nessuna scadenza o riassegnazione osservata. Non è una prova di crash recovery del desktop.

Derivati locali TIFF RGB16/JPEG sRGB verificati; soluzione astrometrica conservata e checkpoint invariato dopo export. History disponibile: 13 viste, 47 passi, 82 istanze, 429679 byte; importer 1.2 PARSED_SUBSET. La History conservata non prova completezza a monte: executionEvidence=NOT_ESTABLISHED e workflowCompleteness=UNAVAILABLE del file importato restano invariati. Journal e correlazioni runtime delle 29 azioni conservati separatamente. Campo intero/dettaglio coerenti con la ricetta P3; nessuna superiorità scientifica o sostituzione pubblica dichiarata.


## Decisione Owner: implementazione P5 — portale scientifico privato (2026-10-05)

Implementato il candidato P5: pagina Owner, selezione di master M27 registrati, sessioni/catalogo e versione di riferimento esatti; job con contesto immutabile e verifica sul PC prima delle copie; stato/cancel espliciti, preview privata, workflow delle 29 azioni, correlazioni runtime e revisione Owner vincolata alla ricevuta. Originale e journal completo restano sul PC. Le identità IMG/VER/WF del pilota sono private e distinte dall’archivio di pubblicazione; nessun caricamento o pubblicazione automatica. SESSION_ASSISTED senza nuove API IA; classificazioni WORKER_REPORTED_NOT_ATTESTED, OWNER_DECLARED e History a monte NOT_ESTABLISHED preservate. Deployment/release e prova scientifica reale HTTP/UI → PixInsight → consegna/revisione sono ancora gate P5 aperti, non simulati dai test. P6 e acceptance scientifica Owner restano successivi. [Procedura P5](PIAI-P5-PORTAL-2026-10-05.md).

## Rilascio P5 del 5 ottobre — prova scientifica Owner ancora aperta

PR #485 integrata nel commit `f1a4650dfb8da54c498b763752fd4d5d2b8877ad`: 20/20 check sullo head revisionato, ARB e RQ AI-assistite sequenziali PASS con zero finding residui; 22/22 check post-merge e deployment Pages effettivo SUCCESS. Cloud Build del codice revisionato PASS con 77 test; digest `sha256:b6d14fa1934076f16f0c44721fdc2852dd5e49f68bd21bf3cae0cf54b38e1ee0`, revisione `dsg-pixinsight-pilot-p5-science-01`, traffico 100%. Nessuna nuova risorsa, credenziale o estensione IAM. Registrazione reale di un gruppo M27 dopo verifica dei quattro master e ripetizione idempotente PASS.

La pagina scientifica è pubblicata e aperta; il completamento tecnico P5 richiede ancora accesso Owner sulla nuova pagina, creazione scientifica HTTP/UI, nuova esecuzione nativa e consegna/revisione privata con sessioni esatte. Non sostituire questa prova con fixture amministrative, prove P4 o accettazione scientifica simulata. Le dipendenze dei master nelle correlazioni cloud usano i ruoli, mentre il grafo originale e gli hash individuali restano sul PC. P6 e accettazione scientifica Owner rimangono aperti. La M27 pubblicata non è stata modificata. Questa riconciliazione documentale richiede i propri gate di consegna.


## Decisione ed evidenza P5 — prova tecnica completa del 5 ottobre 2026

P5 è tecnicamente completata nel perimetro M27 del pilota: richiesta reale dalla pagina autenticata Owner, un gruppo di master registrato, tutte le 16 sessioni M27 e l'esatta versione pubblicata di riferimento; preparazione con verifica del contesto prima delle copie, nuova esecuzione supervisionata in PixInsight sul PC Owner, raccolta verificata e consegna privata. Sono state eseguite 29 operazioni, prodotti 15 checkpoint e verificati tutti i pixel finali del risultato RGB Float32 non lineare 4634×2808. I quattro master sono rimasti invariati. Anteprima privata e 29 passi del workflow sono stati consultati nell'interfaccia Owner. Workflow, correlazioni e ricevuta conservati dal servizio sono stati letti con la CLI amministrativa già autorizzata e confrontati con le impronte e i derivati locali: PASS. Questa lettura è distinta dal salvataggio sul PC tramite i pulsanti del browser. La M27 pubblicata conserva la stessa versione e lo stesso workflow.

La correzione dei soli alias `M27` e `M 27` è consegnata con PR #487: head revisionato `912d433345db0dc053f9e70466c1f2a340b23032`, 9/9 check exact-head, ARB e RQ AI-assistite separate e sequenziali senza finding; merge `85fea6c2955471427a50d93adf01aef2b4808350`, 10/10 check post-merge inclusa Pages effettiva SUCCESS. Cloud Build `60d5ab2b-a855-4da0-ac29-bb2e73d00835` SUCCESS con 80 test; revisione `dsg-pixinsight-pilot-p5-target-01`, digest `sha256:c6a4c7ead3035d896afda66b3f3580473418cb19f9ec92478f7cfb2ecbe9f993`, traffico 100%. Fonte e identità scientifiche originali conservate; nessuna nuova risorsa, credenziale o estensione IAM.

L'Owner ha accettato il risultato privato: `ACCEPT_PRIVATE` osservato nella pagina autenticata dopo la conferma umana del 5 ottobre. Nessun pulsante di accettazione/rifiuto è stato premuto dall'assistente e nessuna pubblicazione è avvenuta. Le sessioni restano `OWNER_DECLARED`, l'evidenza di esecuzione `WORKER_REPORTED_NOT_ATTESTED`, il workflow `RUNTIME_RECIPE_ONLY` e la History a monte `NOT_ESTABLISHED`. L'Owner conferma che entrambi i pulsanti workflow e collegamenti/ricevuta funzionano e salvano i file nella cartella Download (`PASS_OWNER_REPORTED_DOWNLOADS_FOLDER`). È una conferma umana del trasferimento browser → file locale, distinta dalla precedente verifica amministrativa degli asset e senza confronto indipendente degli hash dei file scaricati. La catena tecnica P5 richiesta → nativo → consegna privata → anteprima/workflow è provata. Dopo il ricaricamento della pagina, riaprire «Apri anteprima e workflow» nella sezione Stato delle elaborazioni per riabilitare i download. P6 deve completare acceptance operativa, casi errore/annullamento/offline/crash recovery e rollback secondo il piano, senza confondere i test sintetici con prove reali. SESSION_ASSISTED, zero nuove chiamate API IA; originali e journal completo sul PC. Le precedenti sezioni P5 pending sono snapshot storici superati da questo aggiornamento. La presente riconciliazione documentale conserva i propri gate CI → ARB → RQ → merge → Pages, registrati nella PR di consegna. [Procedura P5](PIAI-P5-PORTAL-2026-10-05.md), [evidenza minimizzata](evidence/BKL-049-PIAI-P5-2026-10-05.json).


## 2026-10-05 — P5b cartella/prompt e piano confermato

Owner approva percorso dei master e prompt prima di P6, estendendo il requisito ad altri oggetti importati, LRGB, banda stretta, OSC e mosaici da pannelli. La richiesta di pianificazione resta separata dalla coda: verifica locale esplicita, proposta immutabile e conferma dell'esatta impronta del piano. Prompt come dati; nessun esecutore generico remoto, daemon, chiamata IA a pagamento o espansione IAM. Copie originali e M27 pubblicata preservate. [Stato dei profili e collaudi residui](PIAI-P5B-SOURCE-PROFILES-2026-10-05.md). Gate CI/ARB/RQ/deployment/OAT del nuovo candidato obbligatori.

## 2026-10-06 — Riconciliazione rilasci M31 e ingresso fotografico storico

La verifica Owner richiesta evidenzia entrypoint/handover ancora fermi a candidati
P5b/P6, consegna M31 pendente e assenza del rilascio #492. Nuovi handover e baseline
del 6 ottobre prevalgono; vecchi documenti e ricevuta candidate rimangono snapshot.
PR #491 ha consegna privata M31 accettata dall'Owner e download PASS_OWNER_REPORTED;
PR #492 rende disponibile il caricamento foto storico ma non pubblica M31.
P6/acceptance operativa resta aperta; master reali per richiesta e collegamento
unico C → F attendono gli input/conferma previsti. Review AI separate distinte
dall'Owner; evidenza pubblica minimizzata, ricevute scientifiche conservate private.
Riconciliazione secondo DSG-AEM-001/W-DSG-AEM-RULESET-001, con propri gate.
[Stato corrente](HANDOVER_2026-10-06-BKL049-M31.md),
[evidenza](evidence/BKL-049-WORK-RECONCILIATION-2026-10-06.json).


## 2026-10-07 — approvazione del collaudo P6 isolato

Owner approva servizio, due bucket privati, identità e credenziale di prova dedicate. Ambiente cloud isolato attivo sul digest già rilasciato; concorrenza Owner e recupero nativo cloud reali ancora da eseguire. CFA/SHO reali e download CFA riconciliati con limiti espliciti. P6 resta aperta; accettazione operativa finale pendente. Nessuna mutazione del pilota operativo, gallery, dispositivi o Safety. BKL-051 Planned dopo chiusura P6. Piano corrente: [PIAI-P6-ISOLATED-OAT-2026-10-07.md](PIAI-P6-ISOLATED-OAT-2026-10-07.md)

## P6 — collaudo completo, accettazione operativa pendente

Concorrenza Owner HTTPS reale, interruzione nativa isolata e nuovo worker, offline oltre 120 s, restart/rollback/forward del servizio di prova: PASS nei limiti documentati. Ambiente sospeso, archivi e prenotazioni conservati; stato della coda operativa byte-identico al baseline. HOO nativo sui master reali Drizzle2 ora PASS tecnico: 26 processi, 14 checkpoint, 26 coppie History, originali invariati; non accettazione estetica. P6 resta aperta per accettazione operativa; CFA è fixture tecnica da singola esposizione con decisione scientifica pendente. BKL-051 Planned dopo chiusura P6; F4/F5 e BKL-050 invariati. [Dossier finale e limiti](PIAI-P6-OPERATIONAL-ACCEPTANCE-2026-10-07.md). Questa nota supera soltanto i residui tecnici provati, conserva snapshot e gate di consegna.

## P6 — accettazione operativa Owner

L’Owner conferma «Accetto operativamente P6 con i limiti del dossier». Nessuna esclusione HOO: collaudo nativo completato. Accettazione distinta da valutazione estetica e pubblicazione; CFA resta prova tecnica su singola esposizione, History a monte non attestata e recupero soltanto conservativo. [Chiusura](BKL-049-EXT-PIAI-P6-CLOSURE-2026-10-07.md), [handover](HANDOVER_2026-10-07-P6-CLOSURE.md). Gate di consegna exact-head e post-merge nella PR #499; nessun PASS anticipato.


## BKL-051 S1 — preparazione autonoma del 7 ottobre

P6 delivery verificata sulla PR #499 e sul merge `0bd6e20df0b449cd163543ed30bd69d9264862b0`: 16/16 workflow post-merge SUCCESS incluse Pages e proiezioni pubbliche conformi. [Handover corrente](HANDOVER_2026-10-07-BKL051-S1.md), [fattibilità e contratto proposto](BKL-051-S1-FEASIBILITY-AND-CONTRACT-2026-10-07.md). Accessi pubblici limitati verificati, tentativi negativi conservati, nove test di intake offline. S1 non accettata: decisioni su architettura/trasporto, query minime su campi Owner e dataset pilota ancora pendenti. Nessuna soglia, analisi Owner, runtime o foto pubblicata. Le sezioni precedenti restano snapshot storici.

## Stato corrente — 8 ottobre 2026

L'Owner ha approvato la proposta PC locale + consultazione privata nel portale, le query minime a ESA Gaia/NASA-IPAC IRSA/MAST e il criterio raccomandato per scegliere il campo pilota. Nessun campo è stato nominato: selezione locale guidata da date reali e stessa banda. [Handover corrente](HANDOVER_2026-10-08-BKL051-S2.md). S1 non è chiusa; S2 avviata come verifica limitata di ingressi/accesso, senza astrometria accettata, classificazioni, soglie operative o runtime del modulo. P6 resta Accepted con limiti. Trasporto privato concreto ancora da revisionare; nessuna nuova risorsa, credenziale o pubblicazione di fotografie. F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; S10/Safety invariati.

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


## 2026-10-09 — cronologia privata delle revisioni

Snapshot e catena di eventi locali con digest indipendenti, revoca append-only e nessuna authority. PR539 conclusa con verifiche post-merge. Nessuna nuova architettura, dipendenza o policy.


## 2026-10-09 — gate PR540 non conforme

PR540 è MERGED sul commit `93be5531da5243c79c3f3f03f9762095700a6f45`, ma il gate pre-merge behind-main è fallito dopo avanzamento PR541 e il comando di merge è stato eseguito erroneamente. Questa non conformità storica non è sanata retroattivamente. Il rilascio del registro resta INCOMPLETE in attesa del presente incremento correttivo, CI esatta, nuove ARB poi RQ sull’albero corrente e gate pre/post-merge validi. Il delta concorrente di sei file Allsky/SEO/nav/template è stato letto integralmente: nessuna sovrapposizione con i sorgenti del registro, preservati senza modifica. BKL-051 OPEN / NOT_VALIDATED; nessuna accettazione scientifica o authority. Tutti i residui scientifici, servizio/Owner/reporting/S4/S5 e i limiti precedenti restano interi; nessuna nuova sessione cloud, credenziale, soglia, fotografia o prova nativa. P6 Accepted nei limiti, F4 lifecycle pending, F5 dopo F4, BKL-050 conclusiva; Safety e C→F invariati.


## BKL-051 — profilo capacità candidato, 2026-10-15

[Capacità esplicita del registro candidato](BKL-051-S1-CAMPAIGN-CAPACITY-2026-10-15.md): implementazione offline 512 binding/job e 8 MiB con profilo trusted e registro isolato; default backend 32/1 MiB conservato. Browser: lettura massima 512/8 MiB. Prove sintetiche e verifica visiva locale, gate di rilascio ancora separati. Nessuna attivazione cloud; costi futuri da stimare includendo backup progressivi e versioni. BKL-051 OPEN / NOT_VALIDATED, 37% indicativo, zero controlli qualificati; R09 resta aperto per il collaudo operativo completo.


### BKL-051 — preparazione locale dei derivati, 2026-10-15

[Contratto e vista candidati](BKL-051-S1-DERIVED-PREPARATION-VIEW-2026-10-15.md): ricevuta passiva per tre operatori senza job selezionati, con piano/provenienza/head corrispondenti, otto associazioni e quattro blocchi conservati. Produttore locale e lettore in memoria; nessun avvio o nuova autorità. Preparazioni e tentativi restano distinti. R01/R02/R09/R10/R14 parziali; milestone OPEN / NOT_VALIDATED, 37% indicativo, zero controlli qualificati. Nessuna nuova attivazione cloud o spesa; rilascio subordinato ai gate esatti e a verifiche postmerge.

Q4, 17 dicembre. Condividere una sola lettura iniziale no-store per URL fra pagina e navigazione. Rimuovere la voce al consumo, in caso di errore o dopo 12 secondi. Mantenere separati i refresh della home.

Q7, 17 dicembre. Usare descrizioni editoriali per le pagine scientifiche della navigazione principale. Controllare anche la presenza di un solo meta description e il mancato uso della descrizione generica configurata in mkdocs.yml.

Q7, 17 dicembre. Per architettura e progetto, generare durante la build le descrizioni mancanti da un solo H1 e da due o tre H2 visibili. Dare precedenza ai metadati editoriali. Escludere contenuti dei paragrafi, tabelle e dati runtime. Conservare il fallback in assenza di titoli idonei.

Q7, 17 dicembre. Estendere la generazione da H1 e H2 al manuale, ai report, alle guide e alle note di rilascio. Per le pagine generate o ritirate usare testi editoriali per percorso, subordinati al front matter. Nessuna modifica alle regole di indicizzazione dei collaudi.

Q7, 17 dicembre. Usare testi editoriali per i 102 documenti di architettura e progetto privi di sezioni sufficienti o idonee. Il file hooks/archive_descriptions.json conserva le associazioni per percorso fuori dalle fonti storiche. I metadati espliciti del documento restano prioritari.

Q7, 17 dicembre. Aggiungere i metadati della dashboard storica e della mappa LTE solo alle copie in memoria durante la build. Conservare i generatori originali e la pagina S4. Nessuna modifica alle direttive di indicizzazione, agli accessi o ai canonical.

Q5, 17 dicembre. Mantenere i collegamenti di salto di Material e integrare le pagine prive di indice con una destinazione dopo la navigazione di sezione. La disponibilità asincrona dei risultati non deve spostare il focus. Mantenere la scorciatoia della ricerca nativa e il logo mobile.

Q5, 18 dicembre. Usare il solo main del tema. Mantenere i nomi del logo e del pulsante Esplora anche quando il testo visibile viene nascosto. Allineare la visibilità delle aree di navigazione allo stato del menu e dei suoi rami.

Q5, 18 dicembre. Usare campioni dello sfondo renderizzato per selezionare le correzioni. Ripetere le misure dubbie centrando il testo e controllando ogni riga prima di modificare i colori della roadmap.

Q5, 18 dicembre. Rendere opachi il testo del copyright e le didascalie interessate in Stato e roadmap. Usare il compositore del browser per riesaminare le trasparenze e portare nel viewport i collegamenti esclusi dalla cattura integrale.

Q5, 18 dicembre. Riservare spazio alla barra fissa con scroll-margin. Il solo CSS lascia 38 passaggi parzialmente coperti. Dopo Tab o Maiusc+Tab, correggere lo scorrimento solo se il controllo nel contenuto non entra nella zona visibile, senza trasferire il focus. Escludere finestre di dialogo e controlli più alti dello spazio disponibile.

Q5, 18 dicembre. Mantenere le coordinate scientifiche e i collegamenti del grafico SQM. Offrire lo stesso dettaglio da ogni riga della tabella con destinazione condivisa. Ampliare i link di accesso rapido senza cambiare navigazione o proiezioni.

Q5, 18 dicembre. Dividere le aree di puntamento sovrapposte del grafico SQM lungo gli assi dei segmenti che uniscono i centri. Mantenere invariati valori, posizione, scala e collegamenti. Per punti coincidenti usare i collegamenti distinti nella tabella.

Q5, 18 dicembre. Offrire la pausa solo per la pagina corrente di Confronto sessioni. Riprendere con una verifica immediata, senza sovrapporre richieste. Se il collegamento attivo esiste ancora, individuarlo per tipo e destinazione, indipendentemente dalla posizione nella serie. Lasciare il focus esterno al confronto dove si trova.

Q5, 18 dicembre. Nel catalogo conservare le schede e le opzioni quando il contenuto è invariato. Ritrovare il focus per destinazione se cambia la griglia. Annunciare il conteggio e lo stato della verifica, evitando di rileggere tutte le schede. Durante una richiesta il pulsante manuale resta raggiungibile, con aria-disabled e blocco delle richieste ripetute.

Q5, 18 dicembre. Per Qualità scientifica conservare le preferenze della vista locale durante un aggiornamento valido. Identificare le serie per configurazione e le schede per sessione. Confrontare i digest solo dopo la verifica della proiezione e della validazione F5. Lasciare inalterati i criteri di valutazione e i limiti di autorità.

Q5, 18 dicembre. Nel Planner leggere i filtri al momento della sostituzione del contenuto. Sospendere solo le nuove richieste, mantenendo la rimozione dei dati scaduti e i controlli di validità. Autorità e soglie invariate.

Q5, 18 dicembre. Dashboard esecutiva. Sospendere la richiesta in corso alla pausa, conservare lo snapshot datato se la risposta è incompleta o non disponibile e riapplicare la ricerca alle nuove righe. Nessuna modifica ai dati generati.

Q5, 18 dicembre. Nel dettaglio sessione la pausa blocca gli avvii automatici da timer e ritorno alla pagina. Lasciare concludere le letture in corso e mantenere il comando manuale. Nessuna modifica alle fonti o alle regole di pubblicazione.

Q5, 18 dicembre. Mission Control conserva il focus durante la verifica sul gruppo Sessioni recenti e lo riporta al collegamento della stessa sessione solo se disponibile e se la persona è rimasta nel gruppo sul contenitore. La pausa riguarda i nuovi controlli automatici. Invariati i limiti di autorità.

Q5, 18 dicembre. La home usa due pulsanti sincronizzati per sospendere i controlli automatici di riepilogo e vista astronomica. Le verifiche manuali restano indipendenti. La pausa vale per la pagina corrente. Nessuna modifica alle fonti o alle verifiche di coerenza.

Q3 e Q5, 18 dicembre. Usare una sola lettura EAGLE per dettagli e punteggio. Il browser applica le scadenze della proiezione e dei singoli segnali indipendentemente dal controllo periodico. Conservare il punteggio del produttore solo se coerente con BKL-036 F5. Archivio F3 distinto. Nessun cambiamento a produttori, interlock, soglie o autorità.

Q3, 18 dicembre. Controllare i valori prima delle conversioni numeriche, incluse percentuali e durate. Accettare numeri finiti e stringhe numeriche non vuote. Per i frame completati richiedere interi non negativi rappresentabili esattamente. Nessuna modifica alle fonti, soglie o autorità.

Q3, 18 dicembre. Nel riepilogo accettare soltanto coordinate numeriche J2000 negli intervalli della vista astronomica. Non presumere l’epoca. Usare il catalogo della stessa sessione solo per metriche assenti. Distinguere somme non determinabili e zeri reali per ciascuna misura.

Q3 e Q8, 18 dicembre. Proiettare null per conteggi e misure mancanti o invalidi. Conservare zero se esplicito. Controllare le viste dopo ogni rilascio Pages riuscito su main con un workflow separato in sola lettura. Nessun permesso di rilascio o modifica del repository.

Q4, 18 dicembre. Compattare solo gli spazi di rientro fra tag della navigazione primaria di Material. Lasciare un separatore e conservare il blocco se i confini sono assenti o compaiono contenuti sensibili alla spaziatura. Nessuna riscrittura del corpo delle pagine.

Q4-LH-01, 18 dicembre. Usare la configurazione desktop esplicita di Lighthouse e verificare nel report il profilo applicato. Conservare i JSON storici escludendo dal confronto desktop le otto misure erroneamente etichettate.

Q4-HOME-01, 18 dicembre. Non distribuire defer generalizzato sulla home. Il vantaggio sul tempo di blocco non si traduce in una riduzione stabile di LCP. Conservare il test di inizializzazione anche sulla versione ordinaria.

Q4-HOME-02, 18 dicembre. Derivare il riepilogo della home dal catalogo pubblicato durante la build MkDocs, senza una seconda fonte da mantenere. Verificare tutte le righe dopo il deploy.

Q3-LATEST-01, 18 dicembre. Applicare nei tre componenti il contratto 1.2 di update_latest_observation.py con identificativo testuale nel formato di sessione previsto. Lo stato meteo rimane indipendente dai dati scientifici.

Q5-PDF-02, 18 dicembre. Controllare metodo, estremi temporali, note e conteggi rispetto ai dati normalizzati e verificare separatamente il manifest. Distinguere la dichiarazione di conservazione dalla verifica dei byte RAW. Preservare i report originali.

Q5-REPORT-01, 18 dicembre. Identificare le tabelle per sessione e rendere raggiungibile con Tab il contenitore dell’indice solo se richiede scorrimento. Conservare il comportamento nativo delle frecce.

Q6-SEARCH-01, 18 dicembre. Notificare la ricerca Material sul campo interessato anche quando cambia il testo senza rilascio di tasti, attendendo la fine della composizione. Riservare lo spazio della testata mobile nel CSS già caricato. Nessuna soppressione degli errori WebKit.

Q6-WK-01, 18 dicembre. Generare il percorso prima del titolo solo sui report di sessione in overrides/main.html. Riutilizzare il controllo di presenza dello script esistente. Nessun filtro sugli errori del browser. Ripristino tramite revert e verifica roadmap.

Q5-TRAIL-01, 18 dicembre. Estrarre il titolo da una copia priva dei link di sezione e inserirlo come testo. Preservare titolo, ancore e percorsi statici dei report. Rollback tramite revert e verifica roadmap.

Q5-LTE-01, 18 dicembre. Generare le tabelle nel hook on_post_page dal JSON archiviato, dopo l’indicizzazione per evitare di includere migliaia di numeri nella ricerca. Nessun ricalcolo radio o modifica degli originali. Rollback tramite revert e controllo roadmap.

Q5-LTE-02, 18 dicembre. Separare le tre trascrizioni storiche dallo studio aggiornato. Indicare versione e data, escluderle dalla ricerca interna e collegarle dalla pagina LTE e dalla navigazione. PDF invariati. Rollback tramite revert e controllo roadmap.

Q5-LTE-03, 18 dicembre. Prototipi isolati da HTML con Chrome, dati dei profili ripartiti in blocchi da 27 righe su A3 orizzontale. Aggiungere descrizioni solo se ordine e destinazioni coincidono con i link visibili. Nessuna sostituzione delle fonti. Rollback tramite revert e verifica roadmap.

Q5-PDF-02, 18 dicembre. Generare i segnalibri dai titoli HTML nelle due stampe locali e confrontarli con gerarchia e coordinate del testo nel PDF. Nessuna modifica alle fonti storiche. Rollback tramite revert e verifica roadmap.

Q5-TABLE-01, 18 dicembre. Estendere alle tabelle Material lo scorrimento già previsto per i report. Gruppi nominati e focus solo durante lo scorrimento orizzontale disponibile. Preservare regioni dedicate, attributi preesistenti e indice dei report. Rollback tramite revert e controllo roadmap.

Q5-TABLE-02, 18 dicembre. Associare i nomi delle tabelle alla pagina e alla prima intestazione in fase di build. Usare l’azione proposta come intestazione di riga quando la priorità è ripetuta. Nessuna modifica alle fonti operative. Rollback con revert e controllo roadmap.

Q3-SKY-01, 18 dicembre. Usare lo stesso campo visivo validato per pannello e visualizzatore. Invalidare la chiave della vista prima di cambiare il campo, mantenendo lo spostamento manuale quando la vista è invariata. Nessun aggiornamento scientifico. Rollback tramite revert e verifica roadmap.

Q5-SKY-01, 18 dicembre. Adattare solo il menu visibile aperto dal pulsante di proiezione, mantenendo la selezione nativa. Rollback tramite revert e controllo roadmap.

Q2-SKY-01, 18 dicembre. Impostare log a false alla creazione del visore Aladin. Il logger invia URL e parametri di avvio senza necessità per la visualizzazione. Rollback tramite revert e controllo roadmap.

Q4-SKY-01, 18 dicembre. Riservare il download del campo statico ai guasti o agli avvii oltre quattro secondi. Soglia scelta per offrire un’anteprima prima del timeout di 15 secondi. Rimuovere il campo al recupero del visore. Rollback tramite revert e controllo roadmap.

Q4-SEARCH-01, 18 dicembre. Scartato il rinvio integrale del download fino alla prima ricerca. Nelle due prove con rinvio il primo risultato è comparso dopo circa 35 secondi. Nessun cambiamento al codice di produzione.

Q3-SEARCH-01, 18 dicembre. Normalizzare la barra iniziale solo per la classificazione dei documenti. Mantenere precedenze e URL originali. Sezione e priorità possono cambiare il ranking documentale. Rollback tramite revert e controllo roadmap.

Q5-SEARCH-02, 18 dicembre. Paginare dopo ordinamento, mantenere search e aggiungere searchPage. Link con dsg_q e page per separare la ricerca da Material. Migrare q quando il frammento identifica il Search Center. Export della pagina mostrata. Rollback tramite revert e controllo roadmap.

Q3-SEARCH-03, 18 dicembre. Associare i risultati alla pagina e ai filtri confermati. Disattivare export e condivisione dal primo evento di modifica alla visualizzazione della risposta corrente. Ignorare risposte superate. Rollback tramite revert e controllo roadmap.

Q7-FRAG-01, 18 dicembre. Controllare in Immersive portal validation i riferimenti a sezioni HTML con lo stesso parser usato per i link locali. Un riferimento mancante o ambiguo in una pagina HTML inventariata fa fallire la verifica. Rollback tramite revert e controllo roadmap.

Q3-INDOOR-01, 19 dicembre. Sincronizzare il test con le scritture del pannello e verificare una richiesta per fase. Non cambiano timeout, logica runtime o dati del sensore.

Q2-HTTP-01, 19 dicembre. Estendere la verifica successiva alla pubblicazione con quattro GET sul solo progetto Pages, senza seguire redirect. Modalità strict con salvataggio dei campioni prima di segnalare anomalie. Rollback tramite revert e controllo roadmap.

Q5-REPORT-03, 19 dicembre. Estendere il confronto dei KPI ai blocchi di testo ordinati, verificare gli abbinamenti LTE nella stessa riga e seguire gli identificatori dei figli nell’albero di accessibilità Chrome. Nessuna modifica alle fonti storiche. Rollback tramite revert e controllo roadmap.

Q5-KEY-01, 19 dicembre. Conservare le scorciatoie predefinite e consentire di disabilitarle prima che Material gestisca gli eventi su window. Il controllo usa localStorage e segnala eventuali errori di scrittura. Rollback tramite revert e controllo roadmap.

Q5-KEY-02, 19 dicembre. Sincronizzare il controllo e il comportamento rileggendo lo stato corrente su storage e pageshow. Preservare la scelta locale in caso di scrittura negata. Rollback tramite revert e controllo roadmap.

Q5-KEY-03, 19 dicembre. Contare come ripristino da cache solo pageshow.persisted vero. Prova separata sul portale pubblico per evitare dipendenze dalla rete nella CI delle PR. Rollback tramite revert e controllo roadmap.

Q3-QUALITY-01, 19 dicembre. Ammettere solo CURRENT e DEGRADED entro scadenza per la proiezione aggregata, mantenendo il requisito CURRENT dei singoli segnali. Nessun cambiamento a relay, raccolta o Safety Authority. Rollback tramite revert e controllo roadmap.

Q3-ORDER-01, 19 dicembre. Numerare le richieste per canale e conservare l’ultimo numero pubblicato anche dopo un errore definitivo. Ammettere il completamento di un ciclo lento finché un ciclo successivo non ha prodotto un esito. Validare calendario e fuso prima del confronto temporale. Nessuna modifica al relay o alla Safety Authority. Rollback tramite revert e controllo roadmap.

Q3-ORDER-02, 19 dicembre. Conservare separatamente il massimo orario aggregato accettato in ciascun canale per la durata della pagina. Ammettere istanti uguali, escludere quelli futuri secondo l’orologio locale senza memorizzarli. Conservare il nome del trasporto per non attivare il punteggio storico. Nessuna modifica al relay o alla Safety Authority. Rollback tramite revert e controllo roadmap.

Q3-ORDER-03, 19 dicembre. Conservare per canale e segnale l’ultimo orario corrente accettato nella pagina solo dopo la validazione della proiezione. Sostituire il singolo campione temporalmente invalido con stato e qualità UNKNOWN prima del calcolo del punteggio e della visualizzazione. Nessuna modifica al relay o alla Safety Authority. Rollback tramite revert e controllo roadmap.

Q3-EAGLE-01, 19 dicembre. Validare le misure pubbliche prima di presentare il punteggio BKL-036 F5. Controllare i volumi C e D e la soglia immediata del 20%. Lasciare alla fonte la valutazione delle finestre CPU e memoria. Nessuna modifica alla policy, al relay o alla Safety Authority. Rollback tramite revert e controllo roadmap.

Q3-EAGLE-02, 19 dicembre. Preservare gli orari ISO dalla lettura del JSON, respingere percentuali fuori 0–100 e duplicati dei volumi obbligatori. Soglie e finestre BKL-036 F5 invariate. Solo repository e prove offline. Rollback tramite revert e controllo roadmap.

Q3-EAGLE-03, 19 dicembre. Conservare fino a cinque coppie CPU e memoria negli ultimi 300 secondi a distanza minima di 60 secondi, con orari Unix in millisecondi. Ripartire da zero se la serie è priva di tempi individuali o se una lettura è incompleta. Solo fast e all aggiornano la finestra. Campi storici vuoti per il ritorno alla versione precedente. Rollback tramite revert e controllo roadmap.

Q3-EAGLE-04, 19 dicembre. In caso di errore di una sonda obbligatoria conservare la provenienza e gli altri segnali validi. Produrre una nuova proiezione con motivo pubblico generico, dati assenti per la sonda e punteggio nullo. Nessuna modifica alle soglie o al relay. Rollback tramite revert e controllo roadmap.

Q3-EAGLE-05, 19 dicembre. Conservare il fuso durante la lettura del JSON e confrontare gli istanti in UTC nel programma di pubblicazione. Ammettere UNAVAILABLE con orari validi. Prove con ValidateOnly, host sintetico, token vuoto e destinazione .invalid. Rollback tramite revert e controllo roadmap.

Q3-RETRY-01, 19 dicembre. MaxRetries conta i tentativi aggiuntivi. Verificare nuovamente la proiezione prima di ripetere la richiesta, conservando corpo e chiave di idempotenza. Gestire i timeout senza risposta HTTP e interpretare gli orari con fuso esplicito. Nessuna modifica al relay o alla Safety Authority. Rollback tramite revert e controllo roadmap.

Q3-RECEIPT-01, 19 dicembre. Confermare solo HTTP 202 con accepted, canale e identificativo corrispondenti al contratto del relay. Conservare la compatibilità del canale omesso per Observatory Status solo su loopback. Non ripetere una richiesta con ricevuta ambigua. Rollback tramite revert e controllo roadmap.

Q3-RECEIPT-02, 19 dicembre. Validare UTF-8 in lettura, rimuovere il solo BOM iniziale e trasmettere gli stessi byte a ogni tentativo. Prova di rilettura con il gestore HTTP del repository su 127.0.0.1 e archivi temporanei. Rollback tramite revert e controllo roadmap.

Q3-RECEIPT-03, 19 dicembre. Serializzare per canale la validazione e la sostituzione nel processo del relay. Se il campione è antecedente all’ultimo osservato, rispondere 409 senza sostituzione. Rollback tramite revert e controllo roadmap.

Q3-RECEIPT-04, 19 dicembre. Conservare il primo campione accettato a parità di istante. Reinvio identico in byte con ricevuta 202 senza riscrittura. Nuove osservazioni richiedono un istante successivo e una nuova chiave. Rollback tramite revert e controllo roadmap.

Q4-CSS-01, 19 dicembre. Conservare il caricamento esistente. Il preload anticipa la richiesta del CSS ma il vantaggio LCP varia e resta uno spostamento da chiarire. Rollback tramite revert e controllo roadmap.

Q4-LAYOUT-02, 19 dicembre. Esporre nella head la scena già definita dal template per riservare la larghezza finale prima che il parser raggiunga il contenuto. Conservare il selettore precedente per i documenti senza metadato. Rollback tramite revert e controllo roadmap.

Q4-LAYOUT-03, 19 dicembre. Allineare il DOM della home alla sequenza mobile e applicare la griglia già prima della scena. Fino alla sua comparsa il titolo resta allineato in alto. Rollback tramite revert e controllo roadmap.

Q5-ALLSKY-01, 19 dicembre. Caricare il nuovo fotogramma fuori dal documento e inserirlo solo se la richiesta è ancora valida. In pausa conservare il fotogramma precedente con ora di ricezione nel testo alternativo. Rollback tramite revert e controllo roadmap.

Q5-KEY-04, 19 dicembre. Esplicitare l’ordine naturale dei sei link introduttivi della home e del link condiviso Allsky tramite tabindex zero. Scorrimento immediato quando il contenuto ha focus visibile per evitare che un’animazione precedente trascini il controllo fuori vista. Nessun indice positivo o gestore di Tab. Rollback tramite revert e controllo roadmap.

Q3-ROADMAP-02, 19 dicembre. Verificare nel core che gli identificativi siano univoci, il pacchetto esista e la percentuale sia numerica fra 0 e 100. Condividere anche la prima lettura di Architettura. Solo la richiesta più recente può aggiornare la testata. Rollback tramite revert e controllo roadmap.

Q3-ROADMAP-03, 19 dicembre. Applicare nel browser la formula del generatore per totale, completati, attivi, pianificati e percentuale arrotondata. In caso di discordanza nascondere la misura e mostrare indisponibilità. Rollback tramite revert e controllo roadmap.

Q5-PDF-03, 19 dicembre. Isolare la scala di stampa di Chrome prima di aggiungere il numero di pagina come artefatto. Richiedere confronto visivo oltre al controllo PDF/UA-1. Rollback tramite revert e controllo roadmap.

Q5-PDF-04, 19 dicembre. Separare i numeri di pagina dalla lettura logica del corpo. Controllare ogni artefatto e confrontare il testo ordinato con quello estratto dalle fonti HTML. Rollback con revert e verifica roadmap.

Q5-PDF-05, 19 dicembre. Conservare il percorso HTML per la lettura delle tabelle. Verificare anche la struttura esposta dal visualizzatore prima di proporre la sostituzione dei PDF. Rollback con revert e controllo roadmap.

Q5-PDF-06, 19 dicembre. Conservare i tag di riga nei prototipi e privilegiare HTML per la lettura delle tabelle. Verificare separatamente struttura, ruoli e annunci vocali. Rollback con revert e controllo roadmap.

Q5-PDF-07, 19 dicembre. Distinguere il percorso da tastiera dal focus programmatico e confrontare il comportamento a fine documento con una pagina HTML minima. Rollback con revert e controllo roadmap.

Q5-PDF-08, 19 dicembre. Separare le prove automatiche nel contenuto dalla navigazione fra contenuto e interfaccia del browser. Conservare il percorso HTML verificato. Rollback con revert e controllo roadmap.

Q4-FONT-01, 19 dicembre. Disabilitare la richiesta Google Fonts nel tema Material. Preferire Roboto e Roboto Mono locali con la catena di riserva del tema. Anticipare le regole del titolo mobile nel CSS iniziale versionato. Rollback tramite revert, build Pages e verifica roadmap.

Q4-NAV-02, 19 dicembre. Eliminare i separatori interni solo nelle voci semplici e inattive del menu Material. Conservare attributi, testo e separatori tra voci. Rollback con revert, build Pages e verifica roadmap.


Q5, 19 dicembre. Dopo #822–824 la verifica CI ha rilevato due tabelle TerB senza nome e intestazioni di riga. Aggiunte le associazioni per cronologia SMS e consumi SIM2 senza cambiare i valori. Su otto pagine LTE, 40 tabelle controllate per motore in Chrome, Firefox e WebKit. TerB ha quattro tabelle, otto intestazioni di colonna e sedici di riga. Dopo #825 è stata aggiunta la quinta tabella TerB sui cicli SIM. Il generatore riconosce le colonne anche quando cambia l’orario del backup. Controllate ora 41 tabelle per motore, 12 intestazioni di colonna e 18 di riga su TerB. Ripetere test-bkl050-table-scroll.cjs sulla build Pages. Q10 aperta.


Q5-LTE-96, 19 dicembre. Generare la navigazione LTE e la preferenza nel piè di pagina durante la build. Attivare il controllo solo dopo il collegamento al gestore. Usare l’azione proposta come intestazione di riga nella trascrizione. Rollback con revert, build Pages e verifica roadmap.


Q5-97, 19 dicembre. Applicare le intestazioni in build. Usare il target come chiave al posto del rango, conservare le celle vuote estese. Rollback con revert, build Pages e verifica roadmap.


Q3-98, 19 dicembre. Verificare prima della sostituzione schema KPI, tabelle, grafico o messaggio di assenza dati, controlli, versione e footer. Conservare il contenuto precedente in caso di errore. Rollback con revert, build Pages e verifica roadmap.


Q3-99, 19 dicembre. Separare integrazione delle sessioni e catalogo delle immagini salvate entro finestra. Mantenere i valori originali e verificare lo scarto documentato nel log. Riesaminare nuovi scarti prima del rilascio. Rollback con revert e controllo roadmap.


Q3-100, 19 dicembre. Esporre i denominatori calcolati dal generatore con la stessa regola di inclusione delle medie e spiegare la finestra del catalogo accanto alle schede. Rollback con revert, rigenerazione della vista e controllo roadmap.


Q5-101, 19 dicembre. Rendere disponibili in testo le ore delle barre e i conteggi nelle schede nominate per mese. Conservare il valore numerico del misuratore e mostrare la stessa percentuale arrotondata anche alle tecnologie assistive. Rollback con revert, rigenerazione e verifica roadmap.


Q9-102, 19 dicembre. Sul push ordinario lasciare la pubblicazione al workflow Pages. Richiedere un ulteriore deploy solo dopo un push riuscito delle viste aggiornate o su avvio manuale di Analytics Center Sync. Permessi e workflow di deploy invariati. Rollback con revert e controllo roadmap.


Q3-103, 19 dicembre. Conservare il confronto esatto senza eccezioni. Affiancare in CI un confronto separato che richiede la conservazione dei 207 RAW storici e corrispondenza esatta per le aggiunte. Ogni variazione storica richiede riesame. Rollback con revert e controllo roadmap.


Q3-104, 19 dicembre. Separare il riscontro dei byte su disco dalla provenienza degli originali e dal confronto su HEAD. Nessun ripristino implicito o modifica della baseline. Rollback del verificatore tramite revert e controllo roadmap.


Q3-105, 19 dicembre. Separare la prova reversibile dalla modifica dei RAW immutabili. Nessun aggiornamento della baseline. Una rettifica effettiva richiede decisione Owner, riesame delle impronte, PR separata e verifica esatta. Rollback del verificatore tramite revert e controllo roadmap.


Q5-106, 19 dicembre. Nei report futuri generare segnalibri dalle intestazioni effettive e ripetere le intestazioni di tabella sulle continuazioni. Preservare i PDF storici e le formule. Rollback con revert, test Developer Foundation e controllo roadmap.


Q5-107, 20 dicembre. Confrontare separatamente il testo di riferimento delle tre note PDF e dei sette punti Markdown. Riesaminare intenzionalmente eventuali variazioni. Riconoscere le intestazioni ripetute solo al cambio pagina. Rollback con revert, Developer Foundation e controllo roadmap.


Q4-108, 20 dicembre. Escludere dalla sola home il gruppo completo degli strumenti scientifici non presenti nella pagina. Mantenere i riferimenti con navigazione istantanea, marcatori di strumenti o sequenza inattesa. Rollback con revert, build Pages e verifica roadmap.


Q4-109, 20 dicembre. Sulla home statica omettere i quattro CSS di sezione solo in assenza dei rispettivi marcatori. Conservare il caricamento originale con navigazione istantanea o sequenza script inattesa. Rollback con revert, build Pages e verifica roadmap.


Q5-110, 20 dicembre. Rendere esplicito tabindex zero sui soli link del modello di sezione. Lasciare ordine, apertura e chiusura ai controlli HTML nativi. Revert e nuova verifica roadmap e Pages per rollback.


Q5-111, 20 dicembre. Tabindex zero sui collegamenti della tabella dei report e sulla nota precedente. Quando il focus da tastiera arriva su un collegamento tagliato, correggere lo scorrimento orizzontale del solo contenitore. Rollback con revert, verifica roadmap e Pages.


Q5-112, 20 dicembre. Tabindex zero sui soli collegamenti della tabella Documento e File nello studio LTE. Verificare le singole righe dei link su più righe. Rollback con revert, verifica roadmap e Pages.


Q5-113, 20 dicembre. Tabindex zero sui collegamenti di contenuto nelle quattro alternative HTML LTE. Nessuna riscrittura dei documenti storici. Rollback con revert, verifica roadmap e Pages.


Q7-114, 20 dicembre. Confrontare nella CI del portale le due sitemap con gli URL canonical attesi dai percorsi di build. Nessuna modifica alle politiche di indicizzazione. Rollback con revert e nuova verifica roadmap/Pages.


Q7-115, 20 dicembre. Omettere lastmod fino alla disponibilità di date verificabili per pagina. Conservare indirizzi canonici e ordine. Rollback con revert congiunto del modello e del controllo CI, verifica roadmap e Pages.


Q7-116, 20 dicembre. Confrontare in CI la ricerca Material con le pagine canoniche e le destinazioni dei frammenti. Conservare le tre esclusioni LTE esplicite. Rollback con revert e nuova verifica roadmap/Pages.


Q7-117, 20 dicembre. Aggiungere parole chiave editoriali nei metadati dei capitoli 16 e 18, Status, Planner e Galleria. Lasciare invariati titoli e contenuti. Rollback con revert e nuova verifica roadmap/Pages.


Q7-118, 20 dicembre. Descrivere nei titoli i segnali di Status e conservare gli ID originali. Scartati i tag generici che penalizzavano la ricerca tecnica. Rollback con revert e nuova verifica roadmap/Pages.


Q4-119, 20 dicembre. Sulla sola home statica escludere sette script di Status e Roadmap in assenza dei relativi componenti. Conservare il caricamento con navigazione istantanea, marcatori presenti o gruppo script inatteso. Rollback con revert e nuova verifica roadmap/Pages.


Q6-120, 20 dicembre. Rimuovere la sfocatura della testata solo con ricerca aperta fino a 62 rem. Dopo cinque secondi offrire la mappa senza cancellare la query. Conservare il caricamento iniziale Material. Rollback con revert e nuova verifica roadmap/Pages.


Q6-121, 20 dicembre. Usare un pulsante nativo per la ricerca mobile e mantenere il collegamento al toggle Material. Escludere i risultati chiusi con inert. Rollback con revert e verifica roadmap e Pages.


Q6-122, 20 dicembre. Scorrere soltanto il contenitore dei risultati quando il focus resta sulla voce. Allineare in alto le voci troppo lunghe. Revert e verifica della roadmap e di Pages in caso di regressione.


Q2-123, 20 dicembre. Richiedere un solo H1 chiuso con testo atteso per percorso. Normalizzare spazi, interruzioni e simbolo finale del permalink. Rollback con revert e nuova verifica roadmap e Pages.


Q7-124, 20 dicembre. Per le citazioni GitHub verificare anche il frammento dei commenti tramite html_url. Per file e cartelle registrare il commit del ramo e il tipo Git. Conservare i riferimenti storici invariati.


Q7-125, 20 dicembre. Classificare separatamente gli esiti di trasporto, i frammenti e le esclusioni. Nessuna sostituzione di fonti storiche sulla base di un singolo stato HTTP. Conservare impronte degli indirizzi senza query in chiaro.


Q7-126, 20 dicembre. Usare il permalink GitHub generato per il titolo completo del Mask Editor alla versione citata. Conservare il dossier storico BKL-049 e indicare la rettifica in Q7. Revert e controllo roadmap e Pages in caso di regressione.


Q3-127, 20 dicembre. Aggiungere una nota HTML dopo il titolo nelle sole tre sessioni interessate. Conservare gli originali e distinguere la conservazione dei file dalla corrispondenza delle impronte. Rollback con revert e nuova verifica roadmap/Pages.


Q5-128, 20 dicembre. Racchiudere le tabelle di indice e studio LTE in contenitori nominati e raggiungibili da tastiera. Quando Material crea il proprio scorrimento, rimuovere ruolo e fermata di Tab del contenitore statico. Revert e nuova verifica roadmap e Pages in caso di regressione.


Q5-129, 20 dicembre. Applicare ai capitoli il contenitore statico di scorrimento solo dalla quarta colonna. Rimuovere il padding laterale del codice in linea su schermi piccoli per evitare eccedenze di pochi pixel. Revert e nuova verifica roadmap e Pages in caso di regressione.


Q5-130, 20 dicembre. Applicare il contenitore statico alle tabelle Markdown dopo gli hook specializzati. Nella dashboard Analytics autonoma limitare le colonne della griglia e rendere raggiungibili i quattro contenitori di scorrimento. Conservare i dati pubblicati. Rollback con revert e nuova verifica roadmap e Pages.


Q3-131, 20 dicembre. Conservare i dati della dashboard v3.0, dichiarare subito la data di generazione e indirizzare alla vista consolidata v3.1. Rollback con revert e nuova verifica roadmap/Pages.


## BKL-050 Q3, 20 dicembre 2026, incremento 132

Conserviamo il denominatore storico di 39 ore per luglio. La dashboard esplicita il ruolo distinto delle finestre di acquisizione. Il confronto delle revisioni non modifica indicatori, manifest o ricevute.


## BKL-050 Q3, 20 dicembre 2026, incremento 133

La durata totale indica la somma degli intervalli storici. Eliminiamo il riferimento al tempo effettivo di osservazione. Conserviamo il calcolo e i dati originali.


## BKL-050 Q3 e Q5, 20 dicembre 2026, incremento 134

Prima di sostituire i dati visibili verifichiamo la coerenza della percentuale mensile tra indicatore, testo e alternativa accessibile. In caso di discrepanza conserviamo la versione precedente.


## BKL-050 Q5, 20 dicembre 2026, incremento 135

Separiamo le immagini periodiche Allsky dal flusso MJPEG interno. La pipeline richiede un riesame quando cambia il perimetro dei media riconosciuti. Manteniamo aperta la verifica di applicabilità in esercizio.


## BKL-050 Q5, 20 dicembre 2026, incremento 136

Verifichiamo la gestione dei valori audio non validi con risposte simulate, senza accedere alle telecamere. Manteniamo distinti i risultati browser e il collaudo del servizio reale.


## BKL-050 Q5, 20 dicembre 2026, incremento 137

Consentiamo alle etichette laterali di andare a capo anche nelle parole lunghe. Le intestazioni mobili mantengono l'altezza minima e possono espandersi.


## BKL-050 Q5, 20 dicembre 2026, incremento 138

Misuriamo separatamente lo zoom nativo e la crescita effettiva stimata dei caratteri. Con layout adattivo il fattore selezionato sul browser da solo non prova il raddoppio di ogni testo.


## BKL-050 Q5, 20 dicembre 2026, incremento 139

La testata mobile adatta la propria altezza al nome del portale. Il controllo sulle dimensioni della pagina viene affiancato da una verifica dei singoli elementi della testata.


## BKL-050 Q5, 20 dicembre 2026, incremento 140

Mostriamo il titolo completo su richiesta solo se il testo viene abbreviato. Questo mantiene costante lo spazio occupato dalla barra durante lo scorrimento.


## BKL-050 Q3 e Q5, 20 dicembre 2026, incremento 141

La chat blocca gli invii concorrenti senza bloccare la modifica della domanda. La ricezione della credenziale nel browser non prova che il gateway abbia convalidato l'identità. Il messaggio distingue i due passaggi.


## BKL-050 Q5, 20 dicembre 2026, incremento 142

Separiamo i controlli locali su dimensione ed estensione dei tre file dal calcolo delle impronte. I controlli del servizio, i limiti e le regole di ripresa restano invariati.


## BKL-050 Q5, 20 dicembre 2026, incremento 143

I controlli sul modulo fotografico anticipano gli errori di provenienza e titolo previsti dal servizio. Le richieste conservate per la ripresa usano i metadati congelati. Invariati i controlli del servizio.


## BKL-050 Q3 e Q5, 20 dicembre 2026, incremento 144

La conferma dei diritti riguarda i campi selezionati. Qualsiasi modifica richiede di riesaminarli prima della pubblicazione. Separiamo apertura dei dettagli, selezione del processo e conferma. Nessuna modifica alle autorizzazioni del servizio.


## Conflitto di revisione fotografica

BKL-050, incremento 145 del 20 dicembre 2026. Il client distingue i codici di conflitto dai guasti transitori. Dopo il conflitto occorre ricaricare dal servizio la revisione corrente. Nessuna variazione alle autorizzazioni. [Prove sintetiche](evidence/BKL-050-PHOTO-CONFLICT-2026-12-20.json).


## Accesso negato al modulo fotografico

BKL-050, incremento 146 del 20 dicembre 2026. Alla risposta 403 il client invalida la sessione e azzera il modulo. Conserva in sessionStorage il riferimento alla ripresa. Per recuperare i dati occorre una nuova richiesta autorizzata. Le modifiche locali non trasmesse vanno reinserite. [Prove sintetiche](evidence/BKL-050-PHOTO-SESSION-2026-12-20.json).


## Scadenza della sessione fotografica

BKL-050, incremento 147 del 20 dicembre 2026. La scadenza exp leggibile nella credenziale limita la vista locale. Solo il servizio autentica e autorizza. Nessun rinnovo automatico. Senza una scadenza interpretabile rimane il controllo del servizio. Il timer usa l’orologio del dispositivo e viene ricontrollato prima e dopo le richieste private. [Prove sintetiche](evidence/BKL-050-PHOTO-EXPIRY-2026-12-20.json).


## Rinnovo durante il trasferimento

BKL-050, incremento 148 del 20 dicembre 2026. Conserviamo in memoria solo il nuovo accesso esplicito più recente fino alla fine della richiesta. Nessuna ripetizione automatica di invii o pubblicazioni. Il servizio continua a verificare la credenziale. [Prove sintetiche](evidence/BKL-050-PHOTO-TRANSFER-2026-12-20.json).


## BKL-050 Q3 e Q8, 21 dicembre 2026, incremento 152

La disponibilità della roadmap nel riepilogo della home dipende dalla sua validazione. Riepilogo delle sessioni e ultima osservazione restano abbinati per verificare la stessa identità. La vista completa richiede entrambi i gruppi. Nessun recupero automatico dal catalogo completo.


## BKL-050 Q3 e Q8, 21 dicembre 2026, incremento 153

Il validatore comune controlla gli estremi di calendario senza imporre una durata fissa alle sessioni. La validità delle date non certifica la provenienza delle misure. Archivi e dati originali restano invariati.


## BKL-050 Q3-WX-01, 21 dicembre 2026

Il catalogo derivato AllSky mantiene lo schema v1 con estremi numerici obbligatori. Escludere con avviso un aggregato con temperatura 999 senza CSV utilizzabile. Riammettere la notte alla rigenerazione con fonte valida. I CSV archiviati prevalgono sugli aggregati. Nessuna sostituzione con zero.


## BKL-050 Q3-WX-02, 21 dicembre 2026

Applicare la finestra locale del publisher anche alle sessioni CloudWatcher archiviate. Calcolare tutte le statistiche dopo il filtro temporale. Non estendere i campioni ai bordi e non assumere un offset UTC assente dal CSV. [Confronto](evidence/BKL-050-NIGHT-WINDOW-2026-12-21.json).
