# Current Technical Baseline — 2026-10-07

## N.I.N.A. — autofocus e ASTAP/D80, 8 dicembre 2026

Analisi storica di 163 report e configurazione salvata nei profili C8 e Skywatcher Copy: modelli iperbolici pesati distinti, tempi AF per filtro e gain/offset espliciti ai valori camera esistenti. Lo storico Quattro è del TEST, non del Copy; collaudo autofocus sul cielo non eseguito. ASTAP 2026.11.29/D80 già collegato a C8/Copy/TEST, prove standalone su copie riuscite. Nessun azionamento o modifica alle sequenze; elaborazioni sospese e H/K esclusi. [Dossier, metodo, parametri e rollback](../operations/nina-autofocus-platesolver-2026-12-08.md). Rilascio documentale e gate attestati nella PR applicabile.


## BKL-051 — accesso e prova diagnostica, 15 ottobre 2026

PR596 rilasciata e prova autorizzata interrotta dopo una esecuzione diagnostica collegata al piano: seconda richiesta non confermata per rifiuto di accesso, nessun reinvio, ripristino completo di traffico/configurazione/IAM. Candidato frontend previene richieste con accesso scaduto o prossimo alla scadenza; 49 test locali PASS, gate exact-head e rilascio del successore ancora necessari. [Stato, limiti e residui](BKL-051-OWNER-SESSION-EXPIRY-2026-10-15.md). Copertura 1/3, zero controlli qualificati; milestone OPEN / NOT_VALIDATED, 37% indicativo. Snapshot successivi storici.

## Aggiornamento del portale — 14 ottobre 2026

PR587, PR588 e PR589 integrate e verificate fino a Pages; ultimo merge `9ea5f2ca377eca2e48af1c081fc64c4e7bb5b582`. Catena sessione e Mission Control rileggono fonti correnti ogni minuto visibile e manualmente; asset/versioni sono associati con ID esatto, Transfer verifica il pacchetto documentale EAGLE, logo/header/favicon usano il PNG Owner comune. AP-013 espone il limite documentato 30 file/run e discovery/scheduler storici, senza attestazioni sui dispositivi attuali. Consultare [riferimento tecnico](../developer/session-lineage-and-mission-control.md) e [ricevute di rilascio](../releases/2026-10-14-session-lineage-and-brand.md).

Questo aggiornamento è limitato al portale; non sostituisce gli snapshot e le authority dei package scientifici sotto riportati e non chiude BKL-050 o i residui RAW/provenance/runtime.

## PixInsight — integrazione statistica candidata

Incremento autorizzato del ciclo adattivo: consenso separato per statistiche dei pixel, analisi locale dei master selezionati, evidence validata/binding immutabile e payload OpenAI senza hash o percorsi. PR #560 integrata, 14 workflow post-merge PASS, backend/worker aggiornati e flag abilitato; quota0 e gpt-6-luna conservati. Accesso browser non completato: nuova opzione autenticata e richiesta statistica reale non collaudate; nessuna chiamata API aggiuntiva o avvio nativo nel rilascio. Il planner conserva la ricetta V1: catalogo, analisi PSF/background, segmentazione e decisioni checkpoint multiple restano aperti. Quota0 attiva e P6/BKL-051 invariati. [Contratto e rollback](PIAI-ADAPTIVE-WORKFLOW-2026-10-11.md#collegamento-delle-misure-al-pianificatore).


## PixInsight — analisi adattiva in sviluppo, quota giornaliera rimossa

Owner approva l’11 ottobre analisi immagini/checkpoint e scelta workflow IA dal tipo LRGB/SHO/HOO/OSC indicato nel portale. PR558 rilasciata; quota0 attiva, revisione `dsg-pixinsight-pilot-quota0-20261011` al 100%, nessuna quota giornaliera. Il piano V1 conserva singolo invio/capacità16. Primo modulo diagnostico locale candidato: nove test e tre checkpoint M27 privati verificati read-only; non ancora collegato a planner/portale/esecutore. Catalogo, analisi scientifica/native export, segmentazione, decisioni multiple, accounting/recovery e OAT restano requisiti aperti. [Direzione, stato e acceptance](PIAI-ADAPTIVE-WORKFLOW-2026-10-11.md). Non promuove acceptance P6/BKL-051 o pubblicazione immagini.


## Incremento autorizzato — pianificazione OpenAI, 10 ottobre 2026

Owner approva il 10 ottobre l’integrazione API OpenAI e l’aggiornamento tecnico. Candidato di pianificazione implementato: opt-in dalla pagina, worker locale con radici/preset verificati, Responses strutturata, prenotazione CAS di un solo invio, limite giornaliero e provenienza nel piano confermato. Chiave solo backend, master locali, nessun avvio nativo automatico. Attivazione protetta, provider/OAT reale e gate di rilascio restano pendenti; P6 Accepted e BKL-051 invariati. [Contratto e runbook](PIAI-OPENAI-PLANNING-2026-10-10.md).

## Aggiornamento corrente — leggibilità dossier preliminare

Dossier preliminare privato con note e percorsi lunghi a capo, viewport e struttura main; due regressioni permanenti. Candidato byte-identico verificato manualmente su schermate Owner, con viewport/zoom non attestati e senza audit completo di accessibilità. Gate del rilascio esatto nella PR e ricevute. BKL-051 OPEN / NOT_VALIDATED, residui S1–S5 interi; nessun nuovo nativo/cloud/invio/spesa. Rapporti storici immutabili; P6/F4/F5/BKL-050/Safety/C→F invariati. [Dossier](BKL-051-S4-DRAFT-READABILITY-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-DRAFT-READABILITY.md).

## Snapshot precedente — prima della leggibilità del dossier

## Aggiornamento corrente — accessibilità rapporto locale

Correzione candidata del renderer del rapporto locale: regioni scorrevoli nominate e raggiungibili da tastiera, caption/focus e identificativi lunghi a capo. Quattro test aggiuntivi; gate exact-head, ARB poi RQ e post-merge nelle ricevute del presente incremento. Il candidato privato precedente aveva 12 test PASS e verifica browser circoscritta, non acceptance S5. JSON, sigillo, unità, coda e authority invariati; rapporti storici conservati. BKL-051 OPEN / NOT_VALIDATED, tutti i residui S1–S5 e reporting interi; cloud isolato concluso/spento, nessun nuovo nativo/cloud/invio/fotografia. P6/F4/F5/BKL-050/Safety/C→F invariati. [Dossier](BKL-051-S4-LOCAL-REPORT-ACCESSIBILITY-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-LOCAL-REPORT-ACCESSIBILITY.md).

## Snapshot precedente — prima della correzione del rapporto

## Aggiornamento corrente — collaudo cloud isolato S4

Collaudo cloud isolato S4 della coppia concorrente completato tecnicamente, servizio arrestato e assenza osservata. Una build e un deploy del candidato PR546 fissato al merge c3942103366b0bccb20eb7a534877d96f2e2b4cf; manifest/config/layer dell’immagine verificati per digest, dipendenze reali 2.61.0/3.17.0 e 168 file tools/sorgente corrispondenti al pacchetto pubblico approvato. Accesso Google e coppia eseguiti personalmente dall’Owner. Due esecutori nello stesso container, non due repliche: due binding, due job QUEUED, quattro commit e sei backup, comprese due candidate respinte. Contatore runtime: due upload412, 100/200 invii provider e 24/80 richieste HTTP; non audit indipendente del provider. Letture GCS dirette dopo lo stop confermano quattro generazioni, testa finale e SHA256 di tutti i sei backup. Nuova fase CLI26/40; nessuna riattivazione o seconda scrittura dopo l’errore di lettura conservato. Processo di arresto separato sullo stesso PC, non protezione indipendente dal suo guasto. Preventivo complessivo prudenziale5EUR e limite Owner10EUR; fattura e pulizia futura non osservate. Policy7giorni sui soli nuovi dati sintetici, versioning/soft-delete e conservazione potenzialmente più lunga; archivio privato102elementi CRC e ogni SHA256 PASS, profilo e payload/token runtime esclusi. Il risultato completa soltanto la coppia isolata: S4 complessiva incompleta, S5 non accettata e BKL-051 OPEN / NOT_VALIDATED. S1/S2 aperte e S3 parziale; P6 Accepted nei limiti, F4 lifecycle pending, F5 dopo F4/BKL-050 finale, Safety/S10/Scheduler/C→F invariati. Nessuna elaborazione PixInsight, fotografia pubblicata o invio astronomico. Nessun nuovo avvio autorizzato dall’esito. [Dossier corrente](BKL-051-S4-ISOLATED-CLOUD-OAT-EVIDENCE-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-ISOLATED-CLOUD-OAT.md).

## Snapshot precedente — prima del collaudo cloud isolato

## Aggiornamento corrente — covarianze formali Gaia

Preparazione separata delle covarianze formali Gaia: cinque errori e dieci correlazioni, unità/TCB/cosδ verificati nella documentazione DR3; 32 vicini diagnostici distinti, 27 matrici5D complete e 5 incomplete mantenute indisponibili senza zeri inventati. Modello lineare condizionale a piano tangente fissato: 124 proiezioni su 144 coppie posizione/vicino e 51 blocchi fra epoche per lo stesso riferimento, senza presumere indipendenza. Otto test PASS e confronto NumPy indipendente sulle matrici/proiezioni/blocchi reali; sorgente pubblico byte-identico al prototipo verificato. Non è propagazione6D/observer, covarianza delle immagini, match o astrometria accettata; qualità Gaia, sistematiche, centroidi/covarianze native, frame/timing e policy restano gate. Nessuna nuova query, dipendenza, misura nativa o integrazione automatica nelle decisioni. PR547 catalogo rilasciata sul merge8fba0c9833dff2d3f13d5e39db8a2bd15aa3317c, CI14/14 e ARB poi RQ zero finding, gate validi, 14 workflow postmerge e 10 risorse PASS; archivio55elementi verificato. Catalogo80.328, subset585 e TOP100 preservati; 28 vicini cambiati su72posizioni conservate a stesso modello6D condizionale, 144 confronti sferici indipendenti PASS. PR546 candidata S4 completata e piano privato della prossima sola lettura fissato al suo mergec3942103366b0bccb20eb7a534877d96f2e2b4cf, non aggiornato implicitamente alla main. Budget futuro totale10EUR e Owner nel solo piano privato; nuovo login isolato/sola lettura, poi distinta build/retention e dopo digest attivazione/OAT/verifica GCS/arresto restano decisioni future. BKL-051 OPEN / NOT_VALIDATED; S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata. IRSA metadata invariati nella ricerca conservata, nessuna nuova risposta tecnica attestata, corpo consultato o invio. P6 Accepted nei limiti; F4 lifecycle pending, F5 dopo F4/BKL-050 finale, S10/Safety/Scheduler e C→F invariati. Nessuna nuova credenziale/sessione cloud, fotografia, soglia, invio astronomico o elaborazione nativa. [Dossier corrente](BKL-051-S2-GAIA-FORMAL-COVARIANCE-PREPARATION-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-GAIA-COVARIANCE.md).

## Snapshot precedente — prima delle covarianze formali

## Aggiornamento corrente — catalogo Gaia e rilascio candidato S4

Catalogo pubblico Gaia DR3 del campo Atami già conservato: quattro query TAP HTTP200, 80.328 righe del cono senza TOP o filtri e 585 nella selezione RV/parallasse positiva/PM; conteggi e ID verificati. Moti propri disponibili per 57.215 righe e mancanti per 23.113, senza zeri inventati. TOP100, subset585 e 72 posizioni native preservati; cambia il vicino più prossimo in 28 posizioni passando da 100 a 585 con identico modello6D condizionale. Formula sferica indipendente verifica 144 identità/distanze; FITS originali invariati. Completezza della restituzione query soltanto: epoca, frame, osservatore, covarianze e associazioni restano NOT_VALIDATED; il catalogo completo statico non prova astrometria alla stessa epoca. IRSA metadata invariati nella nuova ricerca limitata, nessuna nuova risposta tecnica attestata, corpo consultato o invio. PR546 candidata S4 completata sul merge c3942103366b0bccb20eb7a534877d96f2e2b4cf: CI23/17, ARB poi RQ zero finding, gate validi, 17 workflow postmerge e 10 risorse PASS; pacchetto229elementi verificato. Budget futuro totale 10 EUR e Owner nel solo piano privato; prossimo passo distinto login fresco isolato di sola lettura, poi build/retention e dopo digest effettivo attivazione/OAT/verifica GCS/arresto. BKL-051 OPEN / NOT_VALIDATED; S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata. P6 Accepted nei limiti, F4 lifecycle pending, F5 dopo F4/BKL-050 finale; S10/Safety/Scheduler e C→F invariati. Nessuna nuova credenziale/sessione cloud, fotografia, soglia, invio astronomico o misura nativa. [Dossier corrente](BKL-051-S2-GAIA-CATALOG-COMPLETENESS-2026-10-10.md). [Handover corrente](HANDOVER_2026-10-10-BKL051-GAIA-CATALOG.md).

## Snapshot precedente — prima del catalogo Gaia completo

## Aggiornamento corrente — candidato lab S4

Preparazione autorizzata del candidato lab S4: gateway concorrente con due esecutori HTTP indipendenti, runtime/Docker separato, quattro client GCS con contatore dei retry e Google Owner con trasporto iniettato. Pagina Owner con descrittore fissato, token solo in memoria e coppia senza replay; controller worker, staging pubblico da Git, wrapper CLI bounded con profilo fresco/ledger/preflight/context fissato e piani build/deploy/arresto. Sedici test gateway/runtime, sei staging/piano/stop, cinque browser protocol e quattro SDK e dieci CLI offline PASS; 53 regressioni Python e browser desktop/mobile sintetico verificati, nessun Google/cloud reale. SDK 3.17.0/2.61.0 fissati, fetch metadata bucket asincroni disabilitati; fallimenti del prototipo conservati e corretti. Tetto futuro totale Owner 10 EUR, identità Google nel solo piano privato; prezzi EUR, configurazione privata e armamento watchdog, conservazione pagata finita e fresh build/digest/login/OAT/verifica GCS/arresto restano gate prima del live. PR544 completata sul merge 75a164f66b7f95d78cf9209b70ba02aac7cebbd7, 15 workflow post-merge e sette risorse PASS. Qualificazione repository del nuovo candidato nelle ricevute exact-head e post-merge, nessuna attivazione autorizzata dalla preparazione o dall’assenza Owner. PR540 storicamente non conforme, PR542 correttiva completata senza sanatoria. BKL-051 OPEN / NOT_VALIDATED; S1/S2 aperte, S3 parziale, S4 incompleta, S5 non accettata. IRSA21929/21930: sola presa in carico nella nuova ricerca metadata limitata, nessuna risposta tecnica attestata o reinvio. Restano calibrazione/rumore/covarianze, astrometria/timing, pipeline e rapporto completi, prove cieche/falsi positivi, moving objects/tracklet, integrazione autenticata dei canali/formati provider/trasporto/esiti e policy quantitativa Owner. P6 Accepted nei limiti; F4 lifecycle pending, F5 dopo F4, BKL-050 finale. Nessuna nuova credenziale/sessione cloud, fotografia, soglia scientifica, invio astronomico o prova nativa; Safety e C→F invariati. [Dossier corrente](BKL-051-S4-LAB-CLOUD-CANDIDATE-2026-10-09.md). [Handover corrente](HANDOVER_2026-10-09-BKL051-LAB-CANDIDATE.md).

## Snapshot precedente — prima del candidato lab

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

| Campo | Valore |
|---|---|
| Identificativo | DSG-BASELINE-20261007 |
| Versione | 1.1 |
| Stato | P6 Accepted operativamente con limiti; PR #499 delivery gate; BKL-051 S1 preparazione |
| Handover | [7 ottobre](HANDOVER_2026-10-07-P6-CLOSURE.md) |

Questa baseline aggiorna sequencing ed evidenza locale, senza ricertificare deployment o runtime. La [baseline del 6 ottobre](CURRENT_TECHNICAL_BASELINE_2026-10-06.md) resta valida per le identità dei servizi e i limiti dei rilasci descritti.

| Area | Stato corrente |
|---|---|
| BKL-049 archivio | Closed nel perimetro accettato, non riaperta |
| BKL-049-EXT-PIAI/P6 | Accepted operativamente 07/10 con limiti del dossier, inclusi HOO tecnico e CFA singola esposizione; gate di consegna PR #499 |
| BKL-051 | In Progress — preparazione S1; sviluppo dopo delivery P6 verificata, nessun modulo/servizio/scansione implementati |
| BKL-043 F4/F5 | F4 lifecycle reale e accettazione finale pendenti; F5 solo dopo piena accettazione F4 |
| BKL-050 | Planned, ultima dopo BKL-051 e tutte le altre dipendenze approvate |
| S10 e Safety | S10 UNAVAILABLE; interlock locali e authority dei dispositivi invariati |

L'accettazione privata SHO riguarda il prodotto e non prova una nuova catena Owner HTTP → nativo → download né chiude i residui P6. History e classificazioni restano limitate alle evidenze effettive; nessuna pubblicazione gallery è implicita. Nessun dato scientifico privato è incluso nella presente baseline.

[Piano BKL-051](BKL-051-SCIENTIFIC-TRANSIENT-CANDIDATES-2026-10-07.md), [dossier P6](PIAI-P6-CANDIDATE-2026-10-06.md), [evidenza minimizzata](evidence/BKL-051-OWNER-PLAN-2026-10-07.json).


## Incremento P6 isolato

Owner approva servizio, due bucket privati, identità e credenziale di prova dedicate. Ambiente cloud isolato attivo sul digest già rilasciato; concorrenza Owner e recupero nativo cloud reali ancora da eseguire. CFA/SHO reali e download CFA riconciliati con limiti espliciti. P6 resta aperta; accettazione operativa finale pendente. Nessuna mutazione del pilota operativo, gallery, dispositivi o Safety. BKL-051 Planned dopo chiusura P6. Piano corrente: [PIAI-P6-ISOLATED-OAT-2026-10-07.md](PIAI-P6-ISOLATED-OAT-2026-10-07.md)

## P6 — collaudo completo, accettazione operativa pendente

Concorrenza Owner HTTPS reale, interruzione nativa isolata e nuovo worker, offline oltre 120 s, restart/rollback/forward del servizio di prova: PASS nei limiti documentati. Ambiente sospeso, archivi e prenotazioni conservati; stato della coda operativa byte-identico al baseline. HOO nativo sui master reali Drizzle2 ora PASS tecnico: 26 processi, 14 checkpoint, 26 coppie History, originali invariati; non accettazione estetica. P6 resta aperta per accettazione operativa; CFA è fixture tecnica da singola esposizione con decisione scientifica pendente. BKL-051 Planned dopo chiusura P6; F4/F5 e BKL-050 invariati. [Dossier finale e limiti](PIAI-P6-OPERATIONAL-ACCEPTANCE-2026-10-07.md). Questa nota supera soltanto i residui tecnici provati, conserva snapshot e gate di consegna.

## P6 — accettazione operativa Owner

L’Owner conferma «Accetto operativamente P6 con i limiti del dossier». Nessuna esclusione HOO: collaudo nativo completato. Accettazione distinta da valutazione estetica e pubblicazione; CFA resta prova tecnica su singola esposizione, History a monte non attestata e recupero soltanto conservativo. [Chiusura](BKL-049-EXT-PIAI-P6-CLOSURE-2026-10-07.md), [handover](HANDOVER_2026-10-07-P6-CLOSURE.md). Gate di consegna exact-head e post-merge nella PR #499; nessun PASS anticipato.


## BKL-051 S1 — preparazione autonoma del 7 ottobre

P6 delivery verificata sulla PR #499 e sul merge `0bd6e20df0b449cd163543ed30bd69d9264862b0`: 16/16 workflow post-merge SUCCESS incluse Pages e proiezioni pubbliche conformi. [Handover corrente](HANDOVER_2026-10-07-BKL051-S1.md), [fattibilità e contratto proposto](BKL-051-S1-FEASIBILITY-AND-CONTRACT-2026-10-07.md). Accessi pubblici limitati verificati, tentativi negativi conservati, nove test di intake offline. S1 non accettata: decisioni su architettura/trasporto, query minime su campi Owner e dataset pilota ancora pendenti. Nessuna soglia, analisi Owner, runtime o foto pubblicata. Le sezioni precedenti restano snapshot storici.
