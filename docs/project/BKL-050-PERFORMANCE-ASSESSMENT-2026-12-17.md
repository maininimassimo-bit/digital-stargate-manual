# BKL-050 Q4 - performance e Core Web Vitals

> Rettifica Q4-LH-01 del 18 dicembre 2026. Nei 16 report originali di baseline e retest, configSettings registra sempre mobile, 412 × 823 e CPU ×4. Le otto righe indicate come mobile B erano etichettate desktop nei JSON storici conservati. Il parametro preset passato alla funzione JavaScript non applicava la configurazione desktop. Usare la nuova serie in fondo alla pagina per confrontare i profili.

Baseline locale Pages del secondo incremento BKL-050, Lighthouse 13.9.0 eseguito con Chrome headless, throttling simulato mobile. Server loopback, provider HTTPS bloccati, proxy non raggiungibile per traffico remoto. Una misura per combinazione, non un percentile. Durante alcune misure era in esecuzione anche axe; possibile interferenza CPU e variabilita da verificare con misure seriali ripetute. Nessun RUM disponibile in questa prova.

| Pagina | Profilo | Score | LCP (s) | CLS | TBT (ms) |
|---|---|---:|---:|---:|---:|
| Home | mobile | 0.53 | 4.55 | 0.000 | 833 |
| Home | mobile B | 0.43 | 12.03 | 0.000 | 1066 |
| status/ | mobile | 0.39 | 11.13 | 0.000 | 1940 |
| status/ | mobile B | 0.61 | 3.76 | 0.000 | 785 |
| roadmap/ | mobile | 0.43 | 10.68 | 0.000 | 1164 |
| roadmap/ | mobile B | 0.65 | 3.61 | 0.000 | 713 |
| analytics/ | mobile | 0.57 | 3.76 | 0.000 | 1074 |
| analytics/ | mobile B | 0.65 | 3.61 | 0.000 | 688 |

[Evidenza baseline](evidence/BKL-050-LIGHTHOUSE-BASELINE-2026-12-17.json). Full JSON Lighthouse conservati nel work isolato. Riferimenti: [Chrome Lighthouse](https://developer.chrome.com/docs/lighthouse/overview), [Web Vitals](https://web.dev/articles/vitals). Obiettivi di riferimento LCP 2,5 s, CLS 0,1, INP 200 ms al 75esimo percentile reale; TBT misura sintetica e INP resta da misurare con interazioni. Nessuna attestazione CWV globale.

## Triage e intervento

Home mobile: 13.429 KiB trasferiti, indice di ricerca 8.484.504 byte, logo 1.148.145 byte (due richieste osservate con MIME diversi), catalogo scientifico 1.035.660 byte, hero 682.696 byte. Il server locale non usa compressione HTTP; i valori non equivalgono ai byte trasferiti in produzione. Il logo originale 1254x1254 RGBA viene conservato; derivato web 192x192 RGBA da 48.732 byte, riduzione 95,8%, referenziato da Material e dalla navigazione. Verificare che aspetto, navigazione e favicon siano corretti, ripetere Lighthouse e confrontare byte; la latenza e il TBT richiedono misure ripetute. Indice ricerca e catalogo: qualificare inizializzazione e compatibilita dei flussi prima di cambiare il caricamento.

Riproduzione: installare Lighthouse 13.9.0 in un ambiente Node isolato, impostare `DSG_LIGHTHOUSE_NODE_MODULES` alla relativa directory `node_modules`, eseguire `node .github/scripts/audit-bkl050-lighthouse.mjs <site> <output>`. Il percorso output deve essere esterno al repository per i report completi.

Confronto home mobile: totale rete 13.751.205 -> 11.555.492 byte (-15,97%) e due richieste logo da 1.148.467 -> 48.901 byte ciascuna. LCP 4,55 -> 4,57 s e score 0,53 in entrambi i campioni: nessun miglioramento temporale dimostrato dalla prova. Il plugin Material distribuisce l'indice di ricerca al browser all'apertura della pagina ([documentazione](https://squidfunk.github.io/mkdocs-material/plugins/search/)). Prima di cambiare copertura o navigazione, misurare e confrontare strategie compatibili con ricerca nativa, Search Center e documentazione governata.

## Retest derivato web

| Pagina | Profilo | Score prima -> dopo | LCP (s) prima -> dopo | TBT (ms) prima -> dopo |
|---|---|---:|---:|---:|
| Home | mobile | 0.53 -> 0.53 | 4.55 -> 4.57 | 833 -> 829 |
| Home | mobile B | 0.43 -> 0.49 | 12.03 -> 7.52 | 1066 -> 728 |
| status/ | mobile | 0.39 -> 0.58 | 11.13 -> 3.76 | 1940 -> 1036 |
| status/ | mobile B | 0.61 -> 0.45 | 3.76 -> 6.47 | 785 -> 1182 |
| roadmap/ | mobile | 0.43 -> 0.48 | 10.68 -> 5.75 | 1164 -> 1034 |
| roadmap/ | mobile B | 0.65 -> 0.55 | 3.61 -> 4.25 | 713 -> 860 |
| analytics/ | mobile | 0.57 -> 0.61 | 3.76 -> 3.61 | 1074 -> 962 |
| analytics/ | mobile B | 0.65 -> 0.45 | 3.61 -> 6.68 | 688 -> 1137 |

[Evidenza retest](evidence/BKL-050-LIGHTHOUSE-RETEST-2026-12-17.json). CLS 0 in tutti i casi; nessun errore runtime Lighthouse. Alcuni tempi migliorano e altri peggiorano; singole prove con variabilita non permettono di attribuire le variazioni di latenza al logo. Risparmio byte verificato; ripetere misure seriali e ottimizzare lavoro main thread prima di acceptance Q4.

## Verifica delle risorse pubblicate dopo PR #675

GET in sola lettura con richiesta gzip: search index 2.276.991 byte compressi, catalogo sessioni 121.535 byte compressi, home 33.817 byte compressi, logo web 48.732 byte PNG. Tutte le risposte HTTP 200, cache-control max-age=600 ed ETag presente. [Evidenza](evidence/BKL-050-PRODUCTION-TRANSFER-2026-12-17.json). Il server Lighthouse locale non applicava gzip, quindi i byte della singola prova sintetica non rappresentano il traffico effettivo in produzione. L'indice rimane la risorsa dominante nel campione pubblico; valutare ottimizzazione compatibile con copertura ricerca prima di intervenire sul tema o sulla pipeline dell'indice.

## Reattività locale delle interazioni

Chrome 159.0.8154.58, build locale di PR #679 con mkdocs.yml, rete esterna bloccata e nessun rallentamento artificiale. Per ogni pagina sessione nuova, preferenza iniziale chiara e pausa di un secondo dopo il caricamento. A 390 px apertura del menu Material. A 1440 px cambio tema e digitazione di roadmap con 100 ms tra i tasti nel campo di ricerca aperto. Tutte le 12 verifiche funzionali superate (apertura, tema scuro, presenza di risultati con query compilata).

| Massimo Event Timing osservato, ms | Menu | Tema | Digitazione |
| --- | ---: | ---: | ---: |
| Home | 24 | 48 | 192 |
| Roadmap | 40 | 112 | 64 |
| Stato | 48 | 72 | 56 |
| Analytics | 32 | 48 | 24 |

[Evidenza](evidence/BKL-050-INTERACTIONS-2026-12-17.json). Eseguire `node .github/scripts/audit-bkl050-interactions.cjs site risultati.json` con Playwright e DSG_BROWSER_CHANNEL=chrome. Finestra di osservazione fino a 800 ms dopo la verifica, eventi con interactionId e soglia richiesta di 16 ms. Il massimo per azione non misura il tempo fino al completamento della ricerca. Nessun percentile di campo, prova fisica o giudizio finale INP. Ripetere sulla build integrata.

[Retest sulla build strict con mkdocs.pages.yml](evidence/BKL-050-INTERACTIONS-PAGES-2026-12-17.json). Altre 12 verifiche funzionali superate. Massimi osservati di 24 ms per il menu, 152 ms per il tema e 216 ms per la digitazione. In entrambe le sessioni la ricerca in home ha registrato il massimo. Ripetere su più sessioni isolando caricamento indice e lavoro sul thread principale prima di attribuire cause o considerare regressioni.

## Q4 — ricerca federata nella pagina Documentazione

Nella build locale della PR #686 l'indice MkDocs di 8.611.686 byte non compressi veniva richiesto sia dalla ricerca nativa Material sia dal servizio federato. Sulle pagine home, stato, roadmap e analytics è presente anche senza interazione un primo caricamento Material. La correzione riguarda il secondo accesso e la normalizzazione ripetuta nel servizio federato.

### Misure locali di servizio

Chrome desktop 1440 × 900. Sei contesti nuovi sulla stessa origine locale con versione iniziale A e candidata B in sequenza ABBAAB. Ogni prova usa gli stessi 11.189 elementi documentali e 27 sessioni scientifiche. Il cronometro misura la risposta di search dopo il caricamento del servizio, escludendo hash e rendering. Le 13 chiamate per prova includono testo libero, accenti, filtri, query vuota e assenza di risultati. Le impronte SHA-256 dei risultati JSON completi restituiti con limite 50, incluso ordine e punteggi, e quelle dei filtri disponibili coincidono tra le sei prove. [Evidenza](evidence/BKL-050-SEARCH-PERFORMANCE-2026-12-17.json).

| Mediana su tre esecuzioni per versione | Iniziale | Candidata |
| --- | ---: | ---: |
| Query vuota | 72 ms | 27 ms |
| Prima ricerca roadmap | 922 ms | 225 ms |
| Seconda ricerca roadmap | 784 ms | 36 ms |
| Ultima ricerca roadmap | 816 ms | 39 ms |
| Heap JS prima delle query, dopo raccolta memoria | 63,7 MB | 41,3 MB |
| Heap JS alla fine, dopo raccolta memoria | 53,5 MB | 51,5 MB |

La prima variante sperimentale manteneva sia gli array documentali sia le stringhe normalizzate e arrivava a circa 84 MB finali. La versione selezionata conserva i token documentali in una stringa compatta. L'heap è una misura del contesto JavaScript, non della memoria complessiva del browser. I tempi dipendono da macchina e carico. Non costituiscono misure INP, LCP o prestazioni della ricerca nativa.

### Rete e regressioni

Prova separata con la pagina completa su server locale con gzip, ETag e cache di 600 secondi. Il primo trasferimento dell'indice ha registrato transferSize di 2.272.829 byte. Il secondo passa da 2.272.829 a 300 byte nella prova con rivalidazione e risposta server 304. Su server senza compressione Chrome ha richiesto il corpo completo anche nella seconda lettura. Su Pages, una richiesta gzip con risposta 200 da 2.318.157 byte e una richiesta successiva con If-None-Match hanno confermato il supporto 304 senza corpo. Il risparmio effettivo dipende da browser, cache e versione dell'indice.

La CI esegue test-bkl050-search-cache.cjs su un indice sintetico con ETag, includendo aggiornamento a parità di URL, caricamento forzato, richieste scientifiche, punteggi e isolamento dei risultati. Per ripetere il confronto completo, servire una build Pages su loopback, impostare DSG_TEST_BASE_URL con indirizzo 127.0.0.1, porta e barra finale, quindi eseguire `node .github/scripts/audit-bkl050-search-performance.cjs risultati.json` con Playwright e la revisione 4d3999c10 disponibile in Git. Le impronte includono URL assoluti e sono confrontabili all'interno della stessa esecuzione. Il corpus varia con le pubblicazioni.

## Q4 — Letture iniziali della roadmap

PR #688 integrata e verificata (14/14 workflow push). Q4, lettura iniziale della roadmap condivisa fra pagina e navigazione. In Chrome locale le richieste iniziali scendono da due a una su home, centro documentazione e roadmap. Il backlog resta a una. Refresh manuale con dati nuovi verificato. Q10 aperto.

Minor per traffico ridondante. Confronto sulla build locale con gli script precedenti e con i cinque script candidati, senza cambiare HTML o dati. Su quattro aperture distinte, 7 richieste iniziali contro 4. Il numero di richieste non misura la latenza sul campo. Nessuna modifica ai dati scientifici.

Servire il sito su loopback, impostare DSG_TEST_BASE_URL con barra finale ed eseguire `node .github/scripts/test-bkl050-roadmap-reads.cjs` con Playwright. Usare DSG_ROADMAP_BASELINE=1 solo per il sito precedente. Il test intercetta la risposta al refresh, verifica il package mostrato, la modalità no-store e, sul candidato, il recupero da errore e la separazione fra URL e consumatori ripetuti. Restano da misurare gli effetti sui dispositivi reali.

## Q4-NAV-01 — 18 dicembre 2026

Due build locali con mkdocs.pages.yml, medesimi contenuti del commit 9447d6f5f prima degli aggiornamenti documentali. Nella seconda build applicare solo le modifiche a hooks/portal_navigation.py e overrides/main.html. Confrontare con python .github/scripts/audit-bkl050-navigation-size.py DIRECTORY_PRIMA DIRECTORY_DOPO. Il confronto richiede gli stessi percorsi e l’identità dei byte fuori dalla navigazione primaria. Nel menu ammette solo differenze di spaziatura tra tag.

Su 1.054 file HTML, 1.051 più piccoli e tre identici. Totale non compresso da 292.130.222 a 217.541.358 byte (−25,53%). Home da 297.014 a 226.422 byte. Con gzip livello 6 la home passa da 33.538 a 32.070 byte (−4,38%). La compressione locale non misura il trasferimento effettivo su Pages e non dimostra un miglioramento dei tempi di caricamento.

La prova test-bkl050-nav-compact.py con percorso sito distingue la build precedente da quella candidata su quattro rotte e verifica i casi di esclusione. test-bkl050-skip.cjs superato in Chrome, Firefox e WebKit su sei rotte a 390 e 1440 px, 36 combinazioni.

[Misure e campioni](evidence/BKL-050-NAVIGATION-SIZE-2026-12-18.json)

## Q4-LH-01 — nuova serie del 18 dicembre 2026

Build Pages strict di 24ebab28f. Eseguire il comando Lighthouse sopra indicato con il runner corretto tre volte in sequenza su questa build, con tre directory di output distinte. Usare poi `node .github/scripts/summarize-bkl050-lighthouse.mjs DIR1 DIR2 DIR3`. Ogni ciclo avvia Chrome headless, con rete esterna bloccata. Mobile 412 × 823 CPU ×4 e desktop 1350 × 940 CPU ×1. Mediane per metrica su tre campioni, con rete simulata. LCP mobile richiede ulteriori interventi. Non dedurre INP, percentili reali o effetti causali della compressione HTML.

| Pagina | Profilo | Score | LCP (s) | TBT (ms) | CLS |
|---|---|---:|---:|---:|---:|
| Home | mobile | 0.44 | 7.08 | 637 | 0.00000 |
| Home | desktop | 0.99 | 0.86 | 0 | 0.00005 |
| status/ | mobile | 0.57 | 4.10 | 847 | 0.00000 |
| status/ | desktop | 0.99 | 0.80 | 0 | 0.00000 |
| roadmap/ | mobile | 0.63 | 4.09 | 550 | 0.00000 |
| roadmap/ | desktop | 0.99 | 0.80 | 1 | 0.00000 |
| analytics/ | mobile | 0.56 | 3.94 | 998 | 0.00000 |
| analytics/ | desktop | 0.99 | 0.80 | 2 | 0.00000 |

[Campioni e configurazioni](evidence/BKL-050-LIGHTHOUSE-SERIAL-2026-12-18.json)

### Esperimento preliminare sulla home mobile

Sulla stessa build, altre sei esecuzioni separate di Lighthouse sulla sola home mobile in sequenza ABBAAB. A serve la pagina originale, B aggiunge in memoria l’attributo defer ai 38 script con src che inizia per javascripts/, lasciando invariato il bundle Material. Nessuna modifica distribuita al portale.

| Variante | LCP (ms) | TBT (ms) | Risorse bloccanti |
|---|---:|---:|---:|
| A | 7121 | 599 | 52 |
| B | 4598 | 699 | 14 |
| B | 4708 | 857 | 14 |
| A | 6950 | 719 | 52 |
| A | 55858 | 856 | 23 |
| B | 4599 | 679 | 14 |

Tutte le esecuzioni hanno registrato 74 richieste e il titolo dsg-home-title come elemento LCP. LCP mediano da 7121 a 4599 ms. Il valore anomalo di 55858 ms è incluso. Prima di applicare la modifica occorre verificare ripetibilità, ordine di inizializzazione, ricerca e aggiornamenti dinamici.

## Q4-HOME-01 — confronto del caricamento mobile, 18 dicembre 2026

Build strict mkdocs.pages.yml da 17dde70c2. A originale. B nella sola index.html sostituisce ogni `<script src="javascripts/` con `<script defer src="javascripts/`. Verificati 38 attributi e 1.055 altre pagine identiche byte per byte. C aggiunge a B, prima di chiudere head, `<link rel="stylesheet" data-dsg-enterprise-navigation="true" href="styles/enterprise-navigation.css">`. C è un esperimento separato sul server locale.

Lighthouse 13.9.0, Chrome headless, profilo mobile 412 × 823 CPU ×4. Eseguire audit-bkl050-lighthouse.mjs con directory sito e output distinto per prova, seguiti da `--home-mobile simulate` oppure `--home-mobile devtools --gzip`. Alternare ABBAABBABAAB per la simulazione e ABBAAB per DevTools con gzip, poi CCC. La compressione locale e le limitazioni di rete non riproducono necessariamente Pages.

- Simulazione senza compressione, mediane LCP A 6933 ms e B 31396 ms. Traccia locale osservata A 1062 ms e B 844 ms. Conservati anche i valori simulati oltre 50 s. Il risultato preliminare non è confermato.
- Ulteriori 12 prove DevTools senza compressione in sequenza ABBAABBABAAB con limite di carico 45 s, tutte con avviso di caricamento incompleto. Escluse dalla decisione. Il nuovo runner usa 120 s per DevTools.
- DevTools con gzip e 120 s, nessun avviso nelle nove prove. Mediane per variante.

| Variante | LCP (ms) | TBT (ms) | CLS |
|---|---:|---:|---:|
| A | 4180 | 4953 | 0 |
| B | 4259 | 3294 | 0,09453 |
| C | 4466 | 3085 | 0 |

Il contenitore md-container si sposta con B. Il caricamento anticipato dello stile elimina lo spostamento nei tre campioni C. Nessuna variante distribuita. Le prove non dimostrano un miglioramento LCP ripetibile e non misurano INP sul campo.

Test test-bkl050-home-defer.cjs con il primo script locale ritardato di 300 ms, dati iniziali e ricerca PixInsight su A e B a 390 e 1440 px in Chrome, Firefox e WebKit. Impostare DSG_EXPECT_HOME_DEFER=1 per B. Su B superati anche test-immersive-home-refresh.cjs e test-bkl050-skip.cjs nei tre browser.

[Campioni completi e avvisi](evidence/BKL-050-HOME-LOADING-2026-12-18.json)

## Q4-HOME-02 — riepilogo del catalogo, 18 dicembre 2026

Il riepilogo della home veniva aggiornato senza cache a ogni ciclo di un minuto con un download del catalogo completo. A parità di 27 sessioni la build strict mkdocs.pages.yml produce un file di 4.324 byte invece di 1.035.349 (−99,58%). Con gzip locale livello 6 si passa da 118.388 a 629 byte. Confronto sui singoli file, esclusi header HTTP. Nessuna stima dei tempi sul campo.

Eseguire test-immersive-home-refresh.cjs e test-immersive-latest-consistency.cjs sul sito generato. In Chrome, Firefox e WebKit nessuna richiesta del catalogo completo dalla home durante avvio, ciclo, pausa, aggiornamento manuale e ripresa. Confrontati tutti i campi estratti con il catalogo originale. Ricerca e inizializzazione verificate anche a 390 e 1440 px. Restano aperti il costo iniziale della ricerca e il caricamento mobile.

[Dimensioni e impronte locali](evidence/BKL-050-HOME-SUMMARY-2026-12-18.json)

## Q4-HOME-02 — tempi del riepilogo, 18 dicembre 2026

Eseguire `node .github/scripts/audit-bkl050-home-timing.cjs SITE` con Chrome e Playwright sulla build strict mkdocs.pages.yml di 7013d39cc. Server locale gzip, HTTPS bloccato, viewport 412 × 823, rete CDP con latenza 100 ms e 500.000 byte/s in download. Otto contesti nuovi in ordine ABBABAAB. A sostituisce in memoria il solo URL con quello del catalogo completo. B mantiene il riepilogo pubblicato. Dopo il primo caricamento il test sospende gli aggiornamenti automatici e richiede un aggiornamento manuale a rete inattiva. Tutti i dieci campi testuali sono identici nelle 16 letture.

| Mediane su quattro aperture per variante | Catalogo completo | Riepilogo |
|---|---:|---:|
| Navigazione fino al riepilogo pronto | 4629,6 ms | 4147,4 ms |
| Inizio richiesta catalogo fino al riepilogo pronto | 711,1 ms | 251,0 ms |
| Aggiornamento manuale | 411,5 ms | 167,1 ms |

La fine della misura è la mutazione del DOM con stato ready. Il risparmio mediano all’avvio è 482 ms e quello sull’aggiornamento circa 244 ms. Il test non misura la visualizzazione del pixel, i Core Web Vitals o l’esperienza reale degli utenti.

[Tempi e richieste dei singoli campioni](evidence/BKL-050-HOME-TIMING-2026-12-18.json)

## Q6-WK-01 — geometria della testata mobile, 18 dicembre 2026

Sei prove Lighthouse 13.9.0 con --home-mobile devtools --gzip e ordine ABBAAB. A è la build ce9e695b4. B riserva lo spazio della testata nel CSS esistente e corregge la ricerca. Mediane LCP 3880 e 3621 ms, TBT 3440 e 3465 ms. CLS zero e nessun avviso nei sei campioni. In una serie esplorativa separata, anticipare il foglio di navigazione completo aveva portato LCP da 4268 a 4427 ms. Variante scartata. Campioni locali limitati, senza conclusioni sul campo. [Misure](evidence/BKL-050-WEBKIT-SEARCH-2026-12-18.json).

## Q4-SKY-01, 18 dicembre 2026

Chrome, home pubblica a 1440 × 900, rete limitata ai GET del portale e dei fornitori selezionati. Un confronto con il solo script candidato sostituito. A parità di otto JPEG ricevuti per la mappa, il corpo della risposta STScI passa da 8.608.269 byte a zero richieste. Con Aladin escluso il campo di archivio resta disponibile a 3564 × 3571, FOV 1°. Chrome, Firefox e WebKit isolati verificano avvio rapido, errore, stallo e recupero dopo anteprima. Il risultato riguarda il traffico di riserva in questo scenario. Nessuna stima di LCP o risparmio medio. [Evidenza](evidence/BKL-050-SKY-TRANSFER-2026-12-18.json).

## Q4-SEARCH-01, 18 dicembre 2026

Chrome mobile emulato, 390 × 844, DPR 2, rallentamento CPU 4×, latenza 120 ms, 200.000 B/s in ricezione e 90.000 B/s in invio. Quattro contesti nuovi sulla home pubblicata, GET limitati. Ordine ABBA. In B Playwright trattiene la sola richiesta dell’indice Material fino all’apertura simulata della ricerca dopo 24 secondi. Query Manciano.

| Misura in secondi | A, attuale | B, rinvio simulato |
|---|---|---|
| Ultimo candidato LCP prima della ricerca | 2,792 e 2,844 | 3,104 e 2,884 |
| Riepilogo pronto nel DOM | 9,307 e 9,327 | 10,127 e 13,150 |
| Dall’apertura al primo link visibile | 4,976 e 3,262 | 34,924 e 35,179 |

In tutti i campioni il candidato LCP è il sottotitolo della home. L’indice ha trasferito 2.418.590 byte per apertura con ricerca. Nessun beneficio osservato sul riepilogo. Rinviare tutta la richiesta penalizza la prima ricerca in questa simulazione. La sospensione della richiesta può influire sulla simulazione di rete. Campione esplorativo, senza conclusioni sui Core Web Vitals reali o sulla qualità della graduatoria. [Campioni](evidence/BKL-050-MOBILE-SEARCH-2026-12-18.json).

## Q4-CSS-01, 19 dicembre 2026

La home richiama enterprise-home.css nel corpo del documento, dopo la navigazione. Chrome 159, mobile emulato 390 × 844, DPR 2, CPU 4×, latenza 120 ms, 200.000 B/s in ricezione e 90.000 B/s in invio. Build MkDocs locale con gzip, provider esterni bloccati, contesti nuovi, 12 secondi per visita. Ogni serie segue ABBA BAAB. A mantiene il richiamo originale. B anticipa il foglio oppure aggiunge un preload lasciando invariata la cascata. Mediane in millisecondi, quattro visite per variante.

| Serie | Fine download CSS A / B | FCP A / B | LCP A / B |
|---|---:|---:|---:|
| Foglio spostato nella head | 1447 / 808 | 872 / 904 | 2042 / 2054 |
| Preload simulato | 1443 / 826 | 862 / 852 | 2020 / 1920 |
| Ripetizione simulata | 1430 / 819 | 858 / 836 | 2050 / 1982 |
| Preload nel template | 1434 / 830 | 862 / 764 | 2116 / 2152 |
| Template in isolamento | 1432 / 820 | 866 / 836 | 2048 / 1974 |

In tutte le visite il candidato LCP è il sottotitolo, con una richiesta CSS e larghezza 390. Nella quarta serie, parzialmente sovrapposta alla scansione locale dei 1067 HTML, una visita B registra 0,358 come somma degli spostamenti senza input. Nelle prime quattro serie questa somma non applicava finestre temporali e non dimostra il valore CLS. La quinta usa finestre CLS, raccoglie gli elementi coinvolti e non rileva spostamenti. La scansione trova il riferimento versionato solo nella home. Nessuna attribuzione causale. Il download anticipato è ripetibile, il beneficio LCP varia. Conserviamo il template originale in attesa di chiarire la stabilità del layout.

Eseguire `python -m mkdocs build --strict -d ../site-css` e, con Playwright e Chrome disponibili, `node .github/scripts/audit-bkl050-home-css.cjs ../site-css head` oppure `node .github/scripts/audit-bkl050-home-css.cjs ../site-css preload`. Lo script simula le varianti in memoria. Per riprodurre le ultime due serie inserire nella sola build di prova il link preload as=style con lo stesso href del foglio della home subito prima del meta google-site-verification in overrides/main.html e ricostruire il sito. Il confronto rimuove il preload per A. [Campioni](evidence/BKL-050-HOME-CSS-2026-12-19.json). Nessuna conclusione sui Core Web Vitals reali.

## Q4-LAYOUT-02, 19 dicembre 2026

PR #801 integrata e verificata su Pages. Q4 e Q8. Su desktop la colonna principale delle pagine immersive riserva la larghezza finale prima del caricamento della scena. Q10 aperta. In Chrome a 1440 × 900 con ritardo artificiale del CSS di navigazione, la colonna md-content è passata da x=242 a x=0. Per isolare la causa abbiamo interrotto la consegna HTML subito prima della scena, consentendo solo documenti e CSS locali. Senza il metadato anticipato, al completamento della home il contenuto passa da 1198 a 1440 px e la barra laterale scompare in Chrome, Firefox e WebKit. Il template ora comunica la scena nella head usando la stessa mappa delle 19 pagine.

Verificati 19 abbinamenti fra metadato e scena. In 24 prove su home, status, analytics e progetto a 1440 e 390 px, posizione orizzontale, larghezza e visibilità CSS della barra primaria restano invariate fra le letture. La pagina progetto conserva la barra su desktop. Questa misura geometrica non determina il CLS reale né spiega lo spostamento mobile Q4-CSS-01.

Eseguire `node .github/scripts/test-bkl050-scene-layout.cjs site --all` dopo la build con i tre browser Playwright installati. In locale DSG_BROWSER_CHANNEL=chrome per Chrome. In CI solo Chromium. [Campioni](evidence/BKL-050-SCENE-LAYOUT-2026-12-19.json).

## Q4-LAYOUT-03, 19 dicembre 2026

PR #802 integrata e verificata su Pages. Q4 e Q8. La home ora presenta il testo prima di Allsky per evitare il salto della scena durante il caricamento. Q10 aperta. Prova su loopback con soli documenti e CSS. Interruzione prima del sottotitolo e ripresa dopo il rendering del titolo. A 390 × 900 in Chrome la scena passava da y 753,59 a 1414,73 px. Ora arriva dopo il testo. La prima variante spostava il titolo di circa 37 px. La correzione di allineamento lo mantiene stabile.

Confronto fra build precedente e candidata a 320, 390, 412, 768, 1024 e 1440 px, altezza 900. Le geometrie finali di titolo, testo, scena e garanzie coincidono in 18 confronti su Chrome, Firefox e WebKit. Nella prova Chrome con pausa di 200 ms e osservazione per 300 ms dopo la ripresa, a 390 px il singolo spostamento da 0,106 non si ripresenta. Nessun evento nelle sei larghezze dopo la correzione. Il dato riguarda questa fase sintetica. Non identifica la causa della somma di 0,358 osservata in Q4-CSS-01. Preload invariato e Core Web Vitals sul campo aperti.

Eseguire `node .github/scripts/test-bkl050-scene-layout.cjs site --all` dopo la build. La regressione controlla geometrie e, in Chromium, eventi di spostamento durante la ripresa nei frame immediati. [Campioni](evidence/BKL-050-HOME-SCENE-2026-12-19.json).

## Q4-FONT-01, 19 dicembre 2026

PR #819 integrata e verificata su Pages. Q4, Q5 e Q8. Il tema usa i caratteri locali e il titolo mobile si adatta anche prima degli script. Q10 aperta. Nella build precedente il foglio remoto dei caratteri era bloccante. Disabilitato il download automatico nel tema. Restano i nomi delle famiglie locali. Se assenti, il browser usa i caratteri di riserva. La resa può quindi differire da quella precedente con il servizio disponibile. In 1.067 HTML della build candidata nessun riferimento a fonts.googleapis.com nella head.

Comando `node .github/scripts/test-bkl050-font-loading.cjs PRIMA DOPO` su due build Pages strict, base 4fd2cd3d6 e candidata. Playwright serve documenti e CSS locali, esclude gli script e simula un foglio vuoto al posto del servizio. Geometria del titolo o articolo e famiglia CSS identiche nei 24 confronti fra home, status, analytics e roadmap a 390 e 1440 px, altezza 844, in Chrome, Firefox e WebKit. Nella home il titolo della barra causava uno scorrimento di 13 px prima degli script. Spostate le regole da enterprise-navigation.css a extra.css. A 390 px la larghezza passa da 403 a 390 sui tre motori.

Serie ABBA BAAB in Chrome a 390 px con ritardo artificiale del foglio remoto di 2500 ms. FCP mediano da 2622 a 136 ms. È una prova di dipendenza da un servizio lento, senza misure della latenza reale, LCP o vantaggio tipico. Ripetuto `node .github/scripts/test-bkl050-scene-layout.cjs DOPO --all` con DSG_BROWSER_CHANNEL=chrome, 18 prove home da 320 a 1440 px senza scorrimento orizzontale. [Evidenza](evidence/BKL-050-FONT-LOADING-2026-12-19.json).

## Q4-NAV-02, 19 dicembre 2026

PR #820 integrata e verificata su Pages. Q4 e Q8. La home genera 1.976 nodi di soli spazi in meno nel menu primario. Q10 aperta. Due build Pages strict da 459801d4b, applicando alla seconda solo la modifica a hooks/portal_navigation.py. Eseguire `python .github/scripts/audit-bkl050-navigation-size.py PRIMA DOPO --leaves` e `python .github/scripts/test-bkl050-nav-compact.py DOPO`. Su 1.067 HTML verificati 1.063 cambiano soltanto per gli spazi previsti in 531.159 voci. Quattro invariati. Totale da 224.195.081 a 209.837.384 byte. Il confronto respinge alterazioni di testo, URL e classe della home.

Con `node .github/scripts/test-bkl050-nav-leaves.cjs PRIMA DOPO` nel menu nativo della home, senza script, Chrome, Firefox e WebKit a 320 e 390 px restituiscono 496 collegamenti con testi, URL e dimensioni invariati e la stessa istantanea ARIA della sezione aperta. Nodi di testo vuoti o di soli spazi da 2.983 a 1.007. HTML da 230.675 a 217.337 byte e gzip livello 6 da 32.564 a 32.214.

Eseguire `node .github/scripts/audit-bkl050-home-css.cjs PRIMA navigation DOPO`. Profilo Chrome Q4-CSS-01, otto visite ABBA BAAB, head=false per A e true per B. Cambia solo il documento iniziale. LCP mediano da 2.894 a 2.576 ms. Intervalli sovrapposti, 2.340–3.544 e 2.268–3.724 ms. CLS massimo 0,03541 e 0,00066 circa. Nessuna conclusione causale sui tempi o sulle misure degli utenti. [Evidenza](evidence/BKL-050-NAV-LEAVES-2026-12-19.json).


## Q4-108, 20 dicembre 2026

PR #841 integrata e verificata su Pages. Q4 e Q8. Sulla sola home le richieste di script locali passano da 38 a 15. DOMContentLoaded anticipato in laboratorio, nessun miglioramento dimostrato per LCP. Q10 aperta.

Build strict Pages dalla revisione 06f3f2bd5 e seconda build con la sola modifica al filtro di pagina. Eseguire `python .github/scripts/test-bkl050-home-scripts.py DOPO PRIMA`. Le altre 1.067 pagine HTML sono identiche byte per byte. Le pagine della galleria, del pilot e dei transienti mantengono le 23 dipendenze in ordine. La home evita 245.877 byte di script, 84.844 con gzip livello 6 su ciascun file. La misura esclude intestazioni di rete e cache.

Eseguire `node .github/scripts/audit-bkl050-home-css.cjs PRIMA navigation DOPO`. Due serie ABBA BAAB in Chrome, 390 per 844 pixel, CPU rallentata quattro volte, latenza 120 ms e download 200.000 byte/s. La prima serie registra mediane LCP di 2.404 ms e 2.430 ms. La seconda aggiunge il nome del nodo, le richieste e il termine di DOMContentLoaded. LCP del titolo in tutte le otto visite, mediane 2.436 e 2.444 ms. DOMContentLoaded mediano 11.479 e 7.057 ms. CLS pari a zero nelle due serie. DOMContentLoaded non misura il tempo di risposta alle interazioni.

Su Chrome, Firefox e WebKit eseguiti test-bkl050-home-defer, test-bkl050-home-keyboard e test-immersive-home-refresh con server locale. Verificati ricerca, dati iniziali, tastiera, ritorno dalla pagina di stato, pausa e aggiornamento. [Evidenza](evidence/BKL-050-HOME-SCRIPTS-2026-12-20.json).


## Q4 e Q8, 20 dicembre 2026, incremento 109

La home passa da 11 a 7 riferimenti CSS in styles/. Analytics, roadmap, galleria e strumenti conservano i fogli dedicati. Risparmio di 20 605 byte, 5 610 con gzip livello 6.

Confronto con #842 su build Pages strict. Eseguire python .github/scripts/test-bkl050-home-scripts.py DOPO e node .github/scripts/test-bkl050-home-styles.cjs PRIMA DOPO. HTML home identico salvo i quattro link. Prima degli script, 770 elementi per confronto, 320/390/768/1440 px, due temi e tre motori. Superati 24 confronti di geometria e stile con apertura diretta. Durante ridimensionamenti consecutivi Firefox ha mostrato una variazione nel menu riprodotta anche tra due copie della base. Il test a larghezza fissa non copre le transizioni. Con JavaScript attivo superate le prove di ricerca, tastiera, pausa e aggiornamento su Chrome, Firefox e WebKit.

Ripetere node .github/scripts/audit-bkl050-home-css.cjs PRIMA navigation DOPO. Chrome mobile simulato, 390 x 844, CPU rallentata 4 volte, latenza 120 ms, 200 000 B/s in download. Mediane in ms su quattro visite per variante e serie. LCP da 2328 a 2156 e da 2594 a 2372. FCP da 848 a 776 e da 878 a 774. CLS nullo. Spostare enterprise-home.css in head sulla base ha invece portato LCP da 2274 a 2388 e FCP da 882 a 948. Opzione scartata. Nessuna conclusione sui dati reali o sull'accettazione finale.

[Misure di laboratorio](evidence/BKL-050-HOME-STYLES-2026-12-20.json)


## Q4 e Q8, incremento 119 del 20 dicembre 2026

Sulla home la build omette sette script di Status e Roadmap, 60639 byte e 19792 byte con gzip livello 6. Il nucleo condiviso resta disponibile per la roadmap della home. Le due build Pages strict prima degli aggiornamenti documentali differiscono solo per sette tag nella home. Altri 1067 HTML identici byte per byte. Eseguire python .github/scripts/test-bkl050-home-scripts.py DOPO PRIMA prima di variare i documenti.

Con DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox e webkit eseguire i test Node test-bkl050-home-defer, test-bkl050-home-keyboard, test-immersive-home-refresh e test-bkl050-roadmap-reads nella cartella .github/scripts, estensione cjs. Usare DSG_BROWSER_CHANNEL chrome per Chromium. Tutti superati. Il server locale ha registrato connessioni interrotte durante la navigazione WebKit senza fallimenti delle asserzioni.

Due serie con node .github/scripts/audit-bkl050-home-css.cjs PRIMA navigation DOPO nelle condizioni Q4-109. Quattro visite per variante e serie. Script locali da 15 a 8. Mediane DOMContentLoaded in ms da 6679,5 a 5405 e da 6823,4 a 5346. FCP da 840 a 808 e da 838 a 808. LCP da 2208 a 2208 e da 2274 a 2206. CLS nullo. Nessun beneficio stabile dimostrato per LCP. Le misure sintetiche non rappresentano il traffico reale.

[Misure di laboratorio](evidence/BKL-050-HOME-SECTION-SCRIPTS-2026-12-20.json)


## Q4, incremento 120 del 20 dicembre 2026

Su Pages 8c17e0e64 in Chrome a 390 e 1440 px, la risorsa search/search_index.json viene richiesta durante il caricamento. Resource Timing indica 2492216 byte codificati e 9238724 byte decodificati. Nella simulazione con Playwright si trattiene la sola richiesta, si apre la ricerca, si digita emergenze e si rilascia la richiesta dopo un secondo. La query rimane disponibile in sei casi su sei. Dal rilascio al primo risultato nel DOM trascorrono da 3346 a 5087 ms. La misura include rete ed elaborazione e non misura la visibilità effettiva del risultato. Il rinvio non viene adottato. Vedere Q6-120 per il problema distinto del pannello mobile.


## Avvio della ricerca Material

Dopo i timeout intermittenti osservati durante la PR #934, due serie di 12 aperture della home con contesti nuovi, 390 e 1440 pixel. Indice locale completo di 9.503.470 byte e 12.221 voci. In tutti i casi la risposta era terminata prima di inserire emergenze. Oltre il 97,7% del tempo tra input e primo risultato raggiungibile precede il segnale di disponibilità del worker. Il dato include preparazione e attese di esecuzione. Non identifica la causa dei timeout oltre 20 secondi, mai riprodotti in queste 24 prove.

| Browser | Mediana input al risultato in ms | Mediana dal segnale al risultato in ms |
| --- | ---: | ---: |
| Chrome | 2958,2 | 48,7 |
| Firefox | 5432,5 | 21 |
| WebKit | 4418 | 46,5 |

Mediane della seconda serie, quattro misure per browser. La prima serie si sovrappone inizialmente a un altro test. [Tempi grezzi e memoria disponibile](evidence/BKL-050-SEARCH-STARTUP-2026-12-21.json). Verificati URL del capitolo e punto centrale del primo collegamento. Nessuna stima di INP o delle prestazioni su rete pubblica.

Eseguire node .github/scripts/audit-bkl050-search-startup.cjs sulla build Pages strict con DSG_TEST_BASE_URL alla radice http di 127.0.0.1 con porta e barra finale. DSG_ENGINE vale chromium, firefox o webkit. Usare DSG_BROWSER_CHANNEL=chrome per Chrome. La sonda registra i tempi dei messaggi Material prima dei gestori applicativi. Un primo prototipo registrava la risposta dopo la modifica del DOM e non viene utilizzato. Ripetere dopo aggiornamenti del protocollo worker.

Priorità per la prossima prova di ottimizzazione alla preparazione dell'indice nel browser, mantenendo copertura, ordine dei risultati e accesso alternativo alla mappa. Restano aperti il rilievo intermittente e le prove su dispositivi fisici.


## Preparazione del motore Material

Durante la costruzione dell'indice Lunr converte più volte lo stesso termine in chiave testuale. La variante usa una conversione per occorrenza e conserva le posizioni originali. Il nuovo hook search_worker.py genera una risorsa separata solo quando nome e SHA-256 del file Material corrispondono alla versione verificata. Conserva il file originale e le attribuzioni, omette il riferimento alla mappa sorgente non più applicabile. Una versione sconosciuta usa il motore originale. Riesaminare il confronto a ogni aggiornamento del tema.

[Misure e impronte](evidence/BKL-050-WORKER-TRIAL-2026-12-21.json). Build Pages strict locale, 12.228 voci. Mediane in millisecondi da invio dati a disponibilità del worker. Tre avvii per variante, alternanza ABBAAB. Esclusi trasferimento HTTP, prove con impronte e visualizzazione dei risultati.

| Browser | Originale | Variante | Riduzione locale |
| --- | ---: | ---: | ---: |
| Chrome | 3795 | 3060 | 19,4% |
| Firefox | 6119 | 4020 | 34,3% |
| WebKit | 5556 | 4976 | 10,4% |

Su ciascun browser coincidono le impronte a blocchi di 256 elementi della rappresentazione serializzata, incluse 65.056 chiavi dell'indice invertito, 36.684 vettori e le mappe di documenti e posizioni. Confrontate le risposte complete di 15 ricerche, inclusi ordine e suggerimenti. Eseguite inoltre 40 interrogazioni di pertinenza e quattro aperture della home per browser. Risultati locali su campione limitato. Il timeout intermittente resta aperto.

Eseguire python .github/scripts/test-bkl050-worker-build.py site dopo la build strict. La verifica locale ha rilevato 1.064 pagine configurate e provato il ritorno al file originale per sorgente mancante o diversa. Con DSG_TEST_BASE_URL alla radice http di 127.0.0.1 con porta e barra finale, eseguire node .github/scripts/audit-bkl050-worker-trial.cjs prima con DSG_PROVE_INDEX=1 per le impronte, poi con DSG_PROVE_INDEX=0 per i tempi. Ripetere per DSG_ENGINE chromium, firefox e webkit. In Chromium impostare DSG_BROWSER_CHANNEL=chrome. Completare con audit-bkl050-search-startup.cjs e test-bkl050-search-relevance.cjs. Per il ripristino rimuovere la registrazione dell'hook e ricostruire il sito.


## Ricerca con Material 9.8.3

La [build della PR #938](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50811599562) ha usato Material 9.8.3 e conservato il worker originale, come previsto per una versione non ancora verificata. Le misure precedenti riguardano la 9.7.7 locale. Il file originale della 9.8.3 installata in ambiente isolato coincide per SHA-256 con quello scaricato da Pages. Le due sorgenti sono ora riconosciute separatamente. Una versione sconosciuta continua a usare il proprio file originale.

[Confronto sulla build 9.8.3](evidence/BKL-050-WORKER-983-2026-12-21.json). Stesso protocollo della sezione precedente. Per la prova con la versione precedente impostare DSG_MATERIAL_VERSION=9.7.7. Verificati 12.233 documenti e sezioni, 65.097 chiavi, 36.699 vettori, 15 risposte complete e 40 interrogazioni di pertinenza per browser. Le due build hanno superato la verifica di 1.064 pagine ciascuna e i casi di ripristino.

| Browser | Originale ms | Variante ms | Riduzione mediana |
| --- | ---: | ---: | ---: |
| Chrome | 3186, 2906, 2882 | 2572, 3070, 2602 | 10,5% |
| Firefox | 6337, 5615, 5720 | 5866, 5129, 4210 | 10,3% |
| WebKit | 4233, 3943, 3852 | 3990, 3511, 3555 | 9,8% |

Sono tempi di preparazione locale del worker. La dispersione interessa anche singole prove in cui la variante ha richiesto più tempo. Il timeout intermittente resta aperto.


## Spazio sopra la navigazione durante il caricamento

Il primo tentativo del run 50932994297 ha registrato uno spostamento del titolo di 20 px verso l'alto a 1440 px. In Chrome 159 il test interrotto prima della scena ha riprodotto una variazione della stessa entità nel padding superiore di .md-content__inner, da 40 a 20 px. Il run originale non misurava il padding, quindi il nesso con quel singolo evento rimane da confermare.

Il marcatore nel documento ora anticipa anche la regola desktop per il padding. La home a 1440 px senza marcatore rimane il controllo negativo. Con il marcatore, le 19 pagine conservano larghezza, posizione orizzontale, visibilità della barra laterale e padding a 390 e 1440 px sui tre motori. La pagina progetto controlla solo le prime tre proprietà. Titolo stabile su sei larghezze per motore. Test locale con soli HTML e CSS, senza misure sul campo. [Risultati](evidence/BKL-050-SCENE-TIMING-2026-12-22.json).


## CSS incorporato nella home

Il 22 dicembre Lighthouse 13.9.0 su loopback con devtools, gzip e profilo mobile ha rilevato sulla build di partenza il titolo come LCP a 4255 ms. La richiesta enterprise-home.css iniziava a 3205 ms e terminava a 3797 ms. La misura Lighthouse serve a individuare la risorsa tardiva. Per il confronto si usano le serie Chrome qui sotto.

Il nuovo hook home_styles inserisce in head solo nella home lo stesso foglio e adatta il percorso relativo della fotografia. La build si ferma se cambiano il punto di inserimento o le dipendenze CSS riconosciute. Una richiesta in meno, HTML gzip livello 6 da 32279 a 35024 byte nelle due build di prova. Il foglio incorporato segue la cache del documento e va considerato in eventuali modifiche della CSP.

Mediane in millisecondi, quattro visite per variante e profilo, ordine ABBA BAAB. A indica il foglio separato, B quello incorporato. Chrome 159, 390 per 844, CPU rallentata quattro volte. CLS nullo in tutte le 24 visite.

| Profilo | LCP A | LCP B | FCP A | FCP B |
| --- | ---: | ---: | ---: | ---: |
| 120 ms, 200000 B/s | 1860 | 1580 | 796 | 770 |
| 562,5 ms, 184320 B/s | 3424 | 2992 | 2104 | 2028 |
| 120 ms, solo CSS in cache | 1784 | 1548 | 762 | 694 |

Una visita A con cache ha come LCP il sottotitolo, inclusa nella mediana. Le altre misurano il titolo. Il profilo con cache usa una pagina preliminare e verifica zero byte trasferiti per il foglio separato. Non simula una sessione interamente in cache. Il campione ridotto non dimostra i tempi reali degli utenti. Anche dopo la modifica il profilo lento supera 2500 ms.

Ripetere con la build precedente 578b5d316 e quella aggiornata tramite node .github/scripts/audit-bkl050-home-css.cjs PRIMA inline DOPO, poi con --slow e con --cached-css separatamente. Il server usa gli asset di PRIMA per entrambe. Il confronto delle home di prova ha verificato che cambia solo l'inserimento del CSS. Eseguire anche node .github/scripts/test-bkl050-scene-layout.cjs DOPO --all per i 45 casi su tre motori. [Misure per visita](evidence/BKL-050-HOME-INLINE-2026-12-22.json).


## Protocollo e fogli di stile della home

Il 22 dicembre Chrome ha indicato h2 per la home pubblicata e i sei CSS osservati sotto styles/. Su loopback il server HTTP/1.1 suggeriva di unire extra.css, portal-shell.css e theme-contrast.css. La variante rispetta ordine e directory degli originali e riduce i tre fogli da 12745 a 11845 byte gzip livello 6 sul checkout di prova. Il CSS incorporato dalla PR #972 resta presente in entrambe le versioni.

Mediane in millisecondi su quattro visite per variante. A conserva i tre fogli, B li raggruppa. Chrome 159, 390 per 844 pixel, CPU rallentata quattro volte, sequenza ABBA BAAB. CLS nullo su 56 visite.

| Serie | LCP A | LCP B | FCP A | FCP B |
| --- | ---: | ---: | ---: | ---: |
| cold | 2856 | 2396 | 2056 | 1618 |
| normal | 1772 | 1514 | 712 | 696 |
| warm | 1570 | 1548 | 666 | 660 |
| h2cold | 2492 | 2516 | 1616 | 1636 |
| h2normal | 1816 | 1724 | 750 | 710 |
| h2warm | 1502 | 1364 | 674 | 600 |
| repeat | 2488 | 2532 | 1648 | 1610 |

Eseguire node .github/scripts/audit-bkl050-home-css.cjs SITE group sulla build con CSS incorporato. Normal usa 120 ms e 200000 B/s, cold aggiunge --slow per 562,5 ms e 184320 B/s, warm usa --cached-css per caricare prima solo i fogli confrontati e controllare il trasferimento nullo. Per le righe h2 aggiungere --h2 con OpenSSL disponibile nel PATH o tramite DSG_OPENSSL. Il certificato temporaneo resta in memoria nel processo locale. Le serie HTTP/1.1 usano il server HTTP originale. Il confronto tra protocolli include anche la differenza di trasporto TLS. Confrontare A e B entro la singola serie.

Repeat ripete h2cold con il raggruppamento generato in memoria dal test. La home e il foglio ottenuti sono identici a quelli della build sperimentale usata nelle prime sei serie. [Misure per visita](evidence/BKL-050-HOME-PROTOCOL-2026-12-22.json).

Si mantengono i fogli separati. La riduzione di 460 ms nella serie lenta HTTP/1.1 non si ripete nelle due serie lente HTTP/2, dove B registra rispettivamente 24 e 44 ms in più. Il campione non dimostra un vantaggio stabile sul protocollo osservato e il raggruppamento introdurrebbe una copia distinta dei CSS condivisi con le altre pagine. Nessuna conclusione sul percentile degli utenti reali.


## Sottomenu mobili della home

Nella home con 499 link nella barra laterale, la sola invisibilità delle sezioni chiuse lasciava lavoro al browser prima del titolo. Il 23 dicembre la prova esplorativa su rete lenta simulata ha ridotto il tempo del titolo da 3196 a 2428 ms rinviando il layout dell'intero menu, ma la prima apertura passava da 149 a 328 ms. Su rete normale passava da 134 a 419 ms. Scartata questa variante.

Si applica content-visibility hidden soltanto ai sottomenu già chiusi sul layout mobile della home. Le regole di visibilità precedenti restano attive. Il primo accesso alla sezione costa di più. La prima apertura del menu principale e la comparsa del titolo migliorano in tutte le serie finali. Mediane in millisecondi, prima e dopo.

| Profilo e sezione | LCP titolo | FCP | Menu principale | Sezione |
| --- | --- | --- | --- | --- |
| Lento, Osservatorio | 3152 / 2492 | 1652 / 1650 | 153 / 39 | 23 / 90 |
| Normale, Osservatorio | 2248 / 1534 | 728 / 732 | 133 / 35 | 23 / 82 |
| Lento, Governance | 3174 / 2384 | 1666 / 1648 | 166 / 36 | 61 / 128 |

Chrome 159 su HTTP/2 locale, 390 per 844 pixel, CPU rallentata quattro volte. Quattro visite per variante in sequenza ABBA BAAB. CLS prima dell'interazione pari a zero. Il tempo dal clic sintetico al secondo fotogramma misura il lavoro iniziale del menu. Non misura INP o la fine dell'animazione. Nessuna inferenza sui percentili reali.

Eseguire node .github/scripts/audit-bkl050-home-css.cjs SITE submenus --h2 con OpenSSL disponibile. Aggiungere --slow per la serie lenta e anche --governance per il ramo con 133 collegamenti. La variante A toglie la sola regola dalla home generata. Per il confronto esplorativo usare drawer al posto di submenus. Le prime due serie esplorative hanno misurato solo il primo livello. Il campo head identifica B quando vero.

Su build strict locale con DSG_TEST_BASE_URL e DSG_ENGINE, node .github/scripts/test-bkl050-home-keyboard.cjs verifica apertura, chiusura, accesso a Mission Control e ritorno al layout desktop in Chrome, Firefox e WebKit con e senza JavaScript. Due larghezze mobili per ciascuna combinazione e dodici prove della tastiera nella home. Il controllo al centro del link evita che un clic di prova in WebKit senza script apra la destinazione prima della verifica. [Misure e risultati](evidence/BKL-050-MOBILE-BRANCHES-2026-12-23.json).


## Sottomenu mobili nelle pagine interne

Il 24 dicembre 2026 la regola `content-visibility: hidden` viene applicata ai sottomenu già chiusi della barra laterale mobile su tre pagine. La sezione attiva resta disponibile. Il confronto rimuove solo questa regola nella variante A. Mediane prima e dopo in millisecondi, salvo CLS.

| Pagina | LCP | FCP | CLS | Menu | Altra sezione |
| --- | --- | --- | --- | --- | --- |
| roadmap | 2300 / 2054 | 1766 / 1664 | 0 / 0 | 81.1 / 39.7 | 9.3 / 12 |
| analytics | 2378 / 2002 | 1798 / 1704 | 0 / 0 | 79.1 / 27 | 11.9 / 13.1 |
| status | 2464 / 2204 | 1758 / 1694 | 0 / 0 | 86.3 / 40.3 | 10.6 / 12 |

Il contenuto principale compare da 246 a 376 ms prima nelle mediane. Il passaggio a un'altra sezione costa da 1,2 a 2,7 ms in più.

Chrome 159 su HTTP/2 locale, rete lenta simulata, CPU rallentata quattro volte e viewport di 390 per 844 pixel. Quattro visite per variante in ordine ABBA BAAB. Il tempo dei menu misura due fotogrammi dopo il clic sintetico. Per aprire una sezione diversa si torna prima al livello principale. Il controllo finale verifica il primo collegamento al centro del suo rettangolo. Queste misure non stimano INP o percentili sul campo.

Eseguire `node .github/scripts/audit-bkl050-home-css.cjs SITE submenus --h2 --slow --route=roadmap` con OpenSSL e ripetere con `analytics` e `status`. Per la tastiera usare `node .github/scripts/test-bkl050-mobile-branches.cjs` con Playwright, Chrome e `DSG_TEST_BASE_URL` che punta alla build locale con barra finale. Nove prove su Chrome, Firefox e WebKit coprono il ritorno dalla sezione attiva, la riapertura, il primo elemento, il ripristino del focus e il passaggio a desktop. Verifica automatica, senza dispositivo fisico o lettore di schermo.

[Evidenze](evidence/BKL-050-MOBILE-BRANCHES-2026-12-24.json)


## Precaricamento degli script di sezione

Il 24 dicembre abbiamo misurato un ritardo tra la comparsa del contenuto e la fine dell'analisi HTML. Nelle tre pagine il browser richiedeva molti script in sequenza. Il nuovo hook anticipa le richieste dei 39 script locali subito prima del primo script del gruppo. Ordine di esecuzione e URL con versione rimangono invariati. Home e pagine secondarie sono escluse.

| Pagina | DOMContentLoaded medio prima e dopo (ms) | LCP medio prima e dopo (ms) | Aumento HTML gzip (byte) |
| --- | --- | --- | --- |
| Stato | 27.028 / 4.647 | 2.354 / 2.220 | 216 |
| Analytics | 26.572 / 4.090 | 2.006 / 2.018 | 223 |
| Roadmap | 26.618 / 3.977 | 2.042 / 2.052 | 221 |

[Dodici visite di laboratorio](evidence/BKL-050-SCRIPT-PRELOAD-2026-12-24.json) in ordine ABBA per pagina, Chrome 159, HTTP/2 locale, gzip, 390 per 844 pixel, latenza simulata 562,5 ms, 184.320 byte/s in download e CPU rallentata quattro volte. CLS zero. Il guadagno riguarda DOMContentLoaded. Le variazioni del LCP non indicano un miglioramento uniforme. Mancano dati sul campo per INP e tempi di utilizzo effettivi.

Dopo la build strict eseguire node .github/scripts/audit-bkl050-script-preload.cjs SITE --h2 con Chrome, Playwright e OpenSSL. La variante di controllo rimuove solo i suggerimenti di precaricamento. Con DSG_TEST_BASE_URL impostato sulla radice servita con barra finale, eseguire node .github/scripts/test-bkl050-script-preload.cjs. Chrome, Firefox e WebKit hanno richiesto una sola volta ciascuno dei 39 script per pagina. Su Analytics, WebKit ha segnalato un evento ResizeObserver in due delle tre visite di controllo e in una delle tre con precaricamento. Avviso intermittente da approfondire. Il test segnala questa singola notifica e fallisce per gli altri errori.


## Controllo LCP dopo la pubblicazione

Prima della modifica alla navigazione di Analytics, 24 visite alternate con HTML e risorse iniziali acquisite da Pages hanno mostrato differenze mediane LCP di -34 ms su Stato, -10 ms su Analytics e +8 ms su Roadmap. CLS zero. Il campione non riproduce il rallentamento generalizzato delle visite separate. [Metodo e risultati](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1118#issuecomment-8029447254). Per la verifica successiva vedere [Navigazione iniziale di Analytics](BKL-050-COMPATIBILITY-ASSESSMENT-2026-12-17.md#navigazione-iniziale-di-analytics).


## AllSky e Pianificatore del 27 dicembre 2026

Il browser scopre insieme i 39 script locali senza cambiare l'ordine di esecuzione. Rimuovendo i suggerimenti dal nuovo HTML delle due pagine si ottengono esattamente i byte della build precedente. I quattro moduli ES dichiarati nel markup del Pianificatore restano separati.

| Pagina | DOMContentLoaded prima e dopo (ms) | LCP prima e dopo (ms) |
| --- | --- | --- |
| AllSky | 27676 / 4668 | 2410 / 2316 |
| Pianificatore | 28615 / 6261 | 3414 / 3334 |

[Misure locali](evidence/BKL-050-MOBILE-SECTIONS-2026-12-27.json) su Chrome 159 con due sequenze ABBA per pagina, quattro visite per variante, mediane arrotondate e CLS zero. Il guadagno principale riguarda la fine dell'analisi HTML. La comparsa del contenuto principale varia di meno di 100 ms nelle mediane. Il Pianificatore resta sopra 3 secondi. Nessuna inferenza su INP o prestazioni reali.

Dopo la build strict eseguire node .github/scripts/audit-bkl050-script-preload.cjs SITE --h2 --sections due volte. Eseguire anche node .github/scripts/test-bkl050-script-preload.cjs con DSG_TEST_BASE_URL alla radice locale. Superati 15 casi su Chrome, Firefox e WebKit, cinque pagine per motore, con verifica delle richieste uniche e del menu. Il test esteso fallisce sulla versione precedente per assenza dei suggerimenti su AllSky.

La prima sequenza sulla Mappa ha mostrato LCP mediano da 2366 a 2456 ms. WebKit ha segnalato ResizeObserver durante la prova con menu. In otto visite aggiuntive si sono verificati due errori su quattro nella variante sperimentale e zero su quattro nella base. Causa aperta. Esclusa la Mappa, il suo HTML coincide byte per byte con la build precedente. Prima di estendere il precaricamento ripetere la prova a 390 per 844 pixel con apertura del menu e chiusura tramite Escape.


## Verifica dei moduli del Pianificatore del 27 dicembre 2026

Rettifica del resoconto della PR #1180. I quattro moduli specifici sono presenti nella risposta HTML iniziale e restano separati dai 39 script classici precaricati. La verifica su Pages conferma questa distinzione. Le misure precedenti restano valide.

Con DSG_TEST_BASE_URL alla radice locale della build strict, node .github/scripts/test-bkl050-script-preload.cjs confronta URL, tipo e ordine degli script esterni nel documento ricevuto e nel DOM al caricamento. Controlla anche le richieste uniche. Superati 15 casi su Chrome, Firefox e WebKit. Come prova negativa, nella sola risposta locale del Pianificatore togliere type="module" dal tag di observation-planner.js lasciando invariato src. Chrome rileva lo script classico inatteso. Nessuna modifica al codice distribuito.


## Mappa del portale del 27 dicembre 2026

La Mappa entra nella lista di precaricamento dopo la correzione della navigazione. Con il solo anticipo JavaScript, Chrome ha registrato CLS 0,020 nelle quattro visite e una traccia aggiuntiva mostra uno spostamento di circa 44 pixel del titolo e del primo paragrafo. Ora il percorso pagina fa parte del documento HTML, disponibile anche senza JavaScript. Le quattro visite finali mostrano CLS zero.

Dopo la build strict eseguire node .github/scripts/audit-bkl050-script-preload.cjs SITE --h2 --map. A navigazione corretta, due visite per variante in ordine ABBA con profilo mobile simulato. Mediana DOMContentLoaded da 29,29 a 7,23 secondi e LCP da 2,89 a 2,70 secondi. Il campione ridotto e gli intervalli LCP sovrapposti richiedono conferma. [Evidenze](evidence/BKL-050-MAP-LAYOUT-2026-12-27.json).


## Foto della vista astronomica, 30 dicembre 2026

Q4-SKY-01, Minor. Su Pages e67e5daf9 la regola di sfondo inserita da latest-observation.js risolveva ../assets/images/osservatorio-hero.jpg rispetto alla pagina. La richiesta finiva fuori dal progetto e restituiva HTTP 404. La risorsa del progetto rispondeva 200 con 682436 byte coincidenti con il JPEG locale. Il difetto riguarda il riquadro dell'ultima osservazione.

Nel campione Chrome mobile simulato a 390 px, latenza 150 ms, 200000 byte/s in ricezione e CPU rallentata quattro volte, il titolo risulta ultimo elemento LCP a 2396 ms. La richiesta errata parte a 4914 ms e termina a 5218 ms con 9115 byte di corpo codificato. La correzione elimina uno scambio inutile. Questa misura non dimostra un miglioramento del LCP.

Confronto sulla home pubblicata con provider esterni bloccati, prima senza sostituzioni e poi sostituendo solo lo script con il candidato locale. A 390 e 1440 px, una risposta 404 per visita prima e zero richieste alla foto dopo. Sessione 2026-10-16_2026-10-17 invariata. Rimane il fondo scuro durante l'attesa. Il percorso di recupero per dati indisponibili continua a risolvere la foto nella directory del progetto.

Eseguire node .github/scripts/test-latest-observation.cjs con Playwright. Il nuovo caso trattiene la risposta JSON su una pagina locale nel sottopercorso del progetto. Verifica lo sfondo iniziale e, dopo una risposta senza coordinate, una sola richiesta alla foto locale con stato 200. Fallisce prima della correzione e passa dopo in Chrome, Edge, Firefox e WebKit. Nessuna modifica alle misure scientifiche o alle immagini.


## Homepage mobile, 30 dicembre 2026

Il generatore anticipa il download dei nove script locali dopo la riduzione del gruppo della home. Mantiene ordine ed esecuzione. Il test confronta risposta HTML, DOM e richieste locali. Durante il blocco dei fornitori WebKit può mostrare temporaneamente il solo tag asincrono di Aladin prima della rimozione per errore. Il controllo lo distingue dagli script iniziali e dai precaricamenti.

Due serie ABBA sullo stesso sito con e senza i nove suggerimenti. [Otto visite e profilo di rete](evidence/BKL-050-HOME-PRELOAD-2026-12-30.json). Mediane di quattro visite per variante.

| Indicatore | Senza | Con |
| --- | ---: | ---: |
| HTML gzip in byte | 35330 | 35394 |
| FCP in ms | 1804 | 1656 |
| LCP del titolo in ms | 2738 | 2530 |
| Fine DOMContentLoaded in ms | 9089 | 4355 |
| Riepilogo pronto in ms | 6776 | 5255 |
| Fine load in ms | 9521 | 4861 |
| CLS | 0 | 0 |

Il riepilogo raggiunge lo stato ready il 22,5% prima. Gli intervalli LCP si sovrappongono e la mediana resta sopra 2,5 s. Campione ridotto in laboratorio con terze parti bloccate. Restano da verificare prestazioni sul campo, INP e servizi esterni.


## Q4-SKY-02, 30 dicembre 2026

Su Pages e249eb9ec il browser continuava a scaricare l'immagine STScI dopo la rimozione dal DOM. Quattro visite Chrome 159.0.8154.113 a cache fredda con fornitori attivi e profilo mobile del test precedente. Tempi in ms, nell'ordine delle visite.

| Misura | Valori |
| --- | --- |
| Riepilogo | 5005, 5221, 5500, 4872 |
| Fine load | 86149, 86550, 86775, 85877 |

Per ripetere il confronto usare contesti nuovi sulla home pubblicata, rete CDP a 562,5 ms e 184320/90000 byte/s, CPU rallentata 4 volte, 390 per 844 DPR 2. Intercettare soltanto latest-observation.js fornendo prima la versione e249eb9ec poi il candidato. Osservare dss_search nel pannello Network e loadEventEnd nella navigazione.

Nella coppia di controllo il trasferimento iniziale di 8 608 609 byte ha impiegato 73,9 s. Il candidato ha interrotto la richiesta (ERR_ABORTED) e la fine di load passa da 86333 a 17336 ms. Riepilogo da 5142 a 4735 ms. Una coppia in emulazione, nessuna stima dei byte effettivamente risparmiati o della latenza sul campo.

Prima di rimuovere il ripiego si scollegano i gestori e si elimina src. test-latest-observation.cjs verifica il nodo rimosso, il ripiego con inizializzazione bloccata e il recupero su Chrome, Edge, Firefox e WebKit. Il trasferimento interrotto in rete è stato osservato su Chrome. Restano le prove fisiche.


## Ricerca durante il caricamento, 31 dicembre 2026

Su Pages a024f68ed con il profilo mobile Q4 del 30 dicembre, terze parti attive, Chrome 159 e contesti nuovi, apertura della ricerca dopo 10 s e inserimento di emergenze. Misura dal campo compilato al primo link selezionabile al centro con elementFromPoint. In ordine ABBA, con A download normale e B invio della richiesta XHR dell'indice rinviato al focus nel solo browser di prova.

| Visita | A1 | B1 | B2 | A2 |
| --- | ---: | ---: | ---: | ---: |
| Attesa in ms | 29536 | 28357 | 28299 | 29230 |

L'indice trasferisce circa 2,9 MB. Rinviarne la richiesta lascia oltre 28 s di attesa in questo campione. Mantenuto il comportamento di Material. Con il solo page-enhancements.js candidato sostituito via Playwright, in due visite il collegamento del menu a Emergenze e recovery era selezionabile dopo 4563 e 4861 ms. Entrambi i clic hanno raggiunto chapters/18-emergenze-recovery/. Il timer parte all'apertura della ricerca, prima della digitazione.

La scorciatoia usa soltanto i titoli del menu principale presenti nella pagina e non richiede una nuova richiesta di rete. La ricerca nel testo completo rimane soggetta ai tempi di indicizzazione. Restano le misure su dispositivi fisici.


## Sezioni indipendenti del riepilogo, 31 dicembre 2026

**Q4-HOME-WAIT, gravità media.** Con roadmap.json trattenuto in Playwright, su Chrome il riepilogo della sessione non compariva entro sei secondi nella versione precedente. L'attesa comune poteva ritardare entrambe le sezioni fino alla scadenza del ciclo. La home ora mostra ciascuna sezione dopo i suoi controlli. Catalogo ridotto e ultima osservazione devono ancora concordare. Il pulsante di aggiornamento e il messaggio conclusivo attendono entrambi gli esiti, con ordine degli errori stabile. Durante un aggiornamento le sezioni possono quindi riferirsi temporaneamente a cicli diversi. Le rispettive date restano visibili.

Campione sulla home Pages 0845c28f2 in Chrome con contesti nuovi 390 per 844, DPR 2, latenza CDP 562,5 ms, 184320/90000 byte al secondo, CPU rallentata quattro volte. Intercettato solo homepage-effects.js nelle due varianti. MutationObserver registra il primo identificativo di sessione e il primo codice BKL dal principio della navigazione.

| Variante | Sessione in ms | Roadmap in ms |
|---|---:|---:|
| Precedente | 6220 | 6220 |
| Candidata | 5848 | 6056 |
| Candidata | 5977 | 6096 |
| Precedente | 7778 | 7779 |

Anticipo interno alle due visite candidate di 208 e 119 ms. La variabilità tra visite impedisce di attribuire un guadagno generale al cambiamento. La misura riguarda la disponibilità dei dati nel DOM. Il titolo era già visibile e non si deduce un miglioramento del LCP.

Con DSG_TEST_BASE_URL alla radice della build strict, test-bkl050-roadmap-reads.cjs trattiene a turno roadmap.json, home-session-summary.json e latest-observation.json. Solo la sezione indipendente viene popolata prima del rilascio, poi entrambe risultano disponibili. test-home-snapshot.cjs verifica anche la ripresa dopo errori. Resta la prova su dispositivi reali.


## Script iniziali della pagina Stato

PR #1391 integrata e verificata su Pages. Q4 e Q8. La pagina Stato passa da 39 a 16 script precaricati. Verifiche su tre motori superate. Misure sul campo e Q10 aperte.

Su Pages, Chrome 159.0.8154.113 a 390 per 844 pixel con cache disattivata tramite routing Playwright. I 39 script precaricati nella pagina Stato hanno trasferito 178.008 byte di corpi codificati. Le 23 risorse degli strumenti scientifici ne rappresentavano 87.378 (49,1%). Il conteggio esclude moduli dinamici, indice di ricerca, header e altri tipi di risorse. Non misura LCP. La home con cache attiva ha richiesto il logo una sola volta. L'indice Material rimane disponibile all'avvio come previsto dopo le precedenti prove di ricerca.

Il filtro della build elimina il blocco solo su status/index.md con navigazione completa, struttura riconosciuta e senza componenti scientifici che lo richiedano. Ordine diverso, dipendenze inattese, navigazione istantanea o componenti scientifici conservano gli script. Restano tutte le funzioni specifiche dello Stato. Nessun cambiamento ai file degli strumenti.

Confronto isolato prima degli aggiornamenti documentali su due build strict mkdocs.pages.yml da 97c49d12f. Le altre 1.116 pagine HTML sono identiche byte per byte. I 23 script rimossi pesano 254.984 byte nella build locale. Su Chrome, Firefox e WebKit verificati ordine, richieste e navigazione su sette pagine per motore. Il confronto dei dati tra home e Stato in Chrome conferma la sessione del 16 ottobre. Ripetere con le due directory di build e DSG_TEST_BASE_URL alla radice del sito candidato.

~~~text
python .github/scripts/test-bkl050-home-scripts.py DOPO --before-status PRIMA
node .github/scripts/test-bkl050-script-preload.cjs
node .github/scripts/test-immersive-latest-consistency.cjs
~~~


## Tempi della pagina Stato dopo la PR #1394

PR #1394 integrata e verificata su Pages. Q4 e Q8. Stato, identificativo della sessione disponibile 704 ms prima in mediana su 16 visite simulate. LCP inconcludente. Misure sul campo e Q10 aperte.

Su Pages dopo il rilascio, i corpi dei 16 script precaricati pesano 90.630 byte codificati contro 178.008 per i precedenti 39. Il risparmio di 87.378 byte riguarda questi script.

[Campioni e impronte HTML](evidence/BKL-050-STATUS-TIMING-2027-01-01.json). Due serie ABBA BAAB, con A precedente e B ottimizzata. Build strict del confronto isolato descritto sopra. Cambia il documento Stato, tutte le risorse provengono dalla stessa build candidata. Chrome 159, contesto nuovo a ogni visita, 390 per 844 pixel, densità 2, HTTP/2 locale con gzip, latenza simulata 562,5 ms, download 184.320 byte/s, CPU rallentata quattro volte.

| Mediana | Prima | Dopo |
|---|---:|---:|
| Identificativo sessione nel DOM | 5.566,6 ms | 4.862,6 ms |
| Evento load | 5.382,05 ms | 4.695 ms |
| FCP | 1.710 ms | 1.662 ms |
| LCP | 2.278 ms | 2.262 ms |
| CLS | 0 | 0 |

Il tempo fino alla presenza della sessione del 16 ottobre nel DOM scende del 12,6% e gli intervalli osservati sono separati (5.461-6.335 contro 4.717-4.931 ms). Identificativo verificato sui dati raccolti per entrambe le serie e anche durante la seconda esecuzione. Il dato non garantisce che l'utente abbia visto il campo. La prima serie mostra LCP peggiore di 104 ms, la seconda migliore di 110 ms. Nessuna conclusione di miglioramento LCP sul campo o INP.

Per ripetere impostare DSG_STATUS_BEFORE alla radice della build precedente e DSG_OPENSSL al percorso di OpenSSL se necessario. Con Chrome e Playwright disponibili eseguire due volte il comando seguente, conservando separatamente i due flussi JSONL.

~~~text
node .github/scripts/audit-bkl050-script-preload.cjs DOPO --h2
~~~


## Script iniziali di cinque sezioni del portale

PR #1399 integrata e verificata su Pages. Q4 e Q8. Analytics, Roadmap, AllSky, Observation Planner e Mappa passano da 39 a 16 script precaricati per pagina. Misure sul campo e Q10 aperte.

Prima della modifica, Chrome 159.0.8154.113 su Pages a 390 per 844 pixel con cache disabilitata tramite routing Playwright ha registrato su ciascuna pagina 178.008 byte codificati per 39 script precaricati. I 23 script degli strumenti scientifici rappresentano 87.378 byte per visita a cache vuota. Il dato non include i moduli dinamici e non va sommato tra pagine visitate con cache condivisa.

Su due build strict della revisione 67ba2e0c5, prima delle modifiche documentali, le cinque pagine differiscono solo per il blocco degli script e i relativi precaricamenti. Le altre 1.112 pagine HTML sono identiche byte per byte. Stato mantiene i suoi 16 script. Il filtro conserva il blocco completo se manca il marcatore della sezione, cambia la struttura prevista, compare uno strumento scientifico o viene attivata la navigazione istantanea.

Con DSG_TEST_BASE_URL alla radice del sito candidato, Chrome, Firefox e WebKit hanno verificato ordine, unicità delle richieste e navigazione su sette percorsi ciascuno. Nessuna conclusione sui tempi percepiti da utenti reali.

~~~text
python .github/scripts/test-bkl050-home-scripts.py DOPO --before-sections PRIMA
node .github/scripts/test-bkl050-script-preload.cjs
node .github/scripts/test-immersive-latest-consistency.cjs
~~~


## Stabilità del titolo Analytics, 1 gennaio 2027

Su c9a068b4f06112579a65a55dfdb5b04b0c29880f il percorso Home / Digital StarGate Analytics veniva inserito dopo la prima visualizzazione del titolo. Il modello ora usa il titolo del primo livello dell'indice, come per la Mappa. Il controllo esistente in page-enhancements.js evita di duplicare il percorso.

Chrome 159.0.8154.113, altezza 844 pixel. Con Playwright sospendere le richieste script fino a 700 ms dopo la visibilità del titolo. Campionare la posizione verticale di article h1 con requestAnimationFrame fino a 500 ms dopo load. Confronto sulla risposta di Pages con e senza il solo percorso statico, verificato anche agli estremi sulla build strict locale.

| Larghezza | Prima, successione delle ordinate in pixel | Dopo |
| --- | --- | --- |
| 390 | 482,91 / 527,39 | 527,39 |
| 1440 | 357,41 / 401,89 / 355,89 | 401,89 / 355,89 |

Scompare lo spostamento verso il basso di 44,48 pixel. A 1440 resta il passaggio dell'intestazione condivisa da 137 a 91 pixel. Verificare separatamente il menu desktop prima del collaudo. Le sequenze dipendono dal caricamento e non rappresentano il CLS degli utenti reali.

Con DSG_TEST_BASE_URL alla radice della build, node .github/scripts/test-bkl050-script-preload.cjs ha superato 21 percorsi in Chrome, Firefox e WebKit. Il test esamina anche il collegamento Home e il nome della pagina corrente nella risposta HTML prima di verificare la navigazione a runtime.


## Stabilità del menu condiviso, 1 gennaio 2027

Q4-NAV-01, Minor. Sulla revisione fa3a8d6e60008b8729c472095e9413a64d1a79f8, sospendendo gli script su Analytics in Chrome, a 993, 1024 e 1216 pixel l'intestazione cresceva da 75 a 91 pixel. A 1220 e 1440 si riduceva da 137 a 91. Il menu nativo ora riserva lo spazio necessario e, quando sono presenti le schede, usa due righe più compatte. Il menu avanzato appare quando il relativo stile è disponibile. L'altezza minima consente alla barra di crescere con i contenuti.

Build strict. Impostare DSG_TEST_BASE_URL alla radice del sito con barra finale. Eseguire node .github/scripts/test-bkl050-header-stability.cjs e confrontare la barra prima degli script, in attesa del foglio di stile della navigazione avanzata e a caricamento concluso.

| Larghezze in pixel | Chrome, Firefox e WebKit nelle tre fasi |
| --- | --- |
| 390 e 992 | 75 pixel |
| 993, 1219, 1220 e 1440 | 91 pixel |

Superate 18 combinazioni. A 1220 e 1440 la prima scheda nativa riceve il focus prima degli script. Nessun overflow orizzontale della pagina nei casi provati. Con DSG_ENGINE impostato a chromium, firefox e webkit e DSG_BROWSER_CHANNEL impostato a chrome solo per Chromium, node .github/scripts/test-bkl050-search-keyboard.cjs raggiunge il capitolo 18 in nove prove. Restano da verificare i dispositivi fisici e i dati sul campo. Le misure riguardano il campione indicato e non certificano la stabilità dell'intero portale.


## Sei percorsi in Lighthouse, 2 gennaio 2027

[Quattro serie e misure per pagina](evidence/BKL-050-SIX-LIGHTHOUSE-2027-01-02.json){tabindex="0"}. Build strict di 1b7967df6, Chrome 159 headless su Windows, Lighthouse 13.9.0. Server locale gzip, fornitori esterni bloccati, rallentamento DevTools. Profilo mobile 412 per 823 pixel con CPU rallentata quattro volte e desktop 1350 per 940 senza rallentamento CPU. Le sei pagine pubbliche hanno risposto 200 con gzip alla richiesta di questa codifica. Le prestazioni in tabella sono locali. Il TBT non misura l'INP degli utenti.

| Pagina | Profilo | LCP mediano (s) | CLS mediano | TBT mediano (ms) |
| --- | --- | ---: | ---: | ---: |
| Home | mobile | 3.34 | 0.0000 | 1707 |
| Home | desktop | 0.33 | 0.0000 | 173 |
| status/ | mobile | 3.16 | 0.0000 | 2592 |
| status/ | desktop | 0.29 | 0.0000 | 130 |
| roadmap/ | mobile | 3.13 | 0.0000 | 2588 |
| roadmap/ | desktop | 0.27 | 0.0051 | 153 |
| analytics/ | mobile | 2.90 | 0.0000 | 1718 |
| analytics/ | desktop | 0.25 | 0.0101 | 125 |
| mission-control/ | mobile | 3.94 | 0.0000 | 7452 |
| mission-control/ | desktop | 0.25 | 0.0000 | 112 |
| observation-planner/ | mobile | 4.62 | 0.0000 | 5088 |
| observation-planner/ | desktop | 0.68 | 0.0000 | 150 |

Q4-MOBILE-01 aperto. Mission Control mostra il TBT mobile maggiore. Nella terza serie la CPU non ha raggiunto il periodo di inattività richiesto da Lighthouse. Mancano TBT e punteggio di quella prova. La quarta serie ripete tutti i percorsi. Mediane su quattro valori per metrica, salvo i due indicatori mancanti calcolati sui tre esiti validi. Nessun valore mancante sostituito con zero. Su Mission Control mobile il lavoro di stile e layout del thread principale varia da 7.668 a 10.356 ms. Sul Planner mobile il paragrafo introduttivo risulta l'elemento LCP in tutte le serie. Verificare separatamente il costo degli aggiornamenti della pagina e il ritardo di visualizzazione del testo prima di attribuire una causa. Restano da concordare gli obiettivi e verificare i dati sul campo.

Impostare DSG_LIGHTHOUSE_NODE_MODULES alla directory node_modules isolata. Eseguire il primo comando quattro volte con destinazioni distinte sulla stessa build, poi il secondo.

~~~
node .github/scripts/audit-bkl050-lighthouse.mjs SITE DIR --priority devtools --gzip
node .github/scripts/summarize-bkl050-lighthouse.mjs --priority DIR1 DIR2 DIR3 DIR4
~~~

Con un errore NO_TTI_CPU_IDLE_PERIOD il riepilogo conserva l'esito e restituisce codice 1. Sotto tre valori validi la mediana resta nulla. Verificati il rifiuto di serie duplicate e di inventari incompleti, il percorso storico a quattro pagine e il calcolo indipendente delle 48 mediane con statistics.median.


## Costo degli stili condivisi, 2 gennaio 2027

Nove selettori CSS verificavano la presenza del contenitore immersivo a ogni rivalutazione degli stili. Ora il generatore marca il body una volta sola. Restano dinamici i selettori legati allo stato della pagina. Il nuovo URL CSS evita il riuso della versione precedente.

[Campioni, profili e impronte visive](evidence/BKL-050-LAYOUT-COST-2027-01-02.json). Due build Pages strict locali dello stesso commit 806dd6323, A originale e B con marcatore, CSS e versione aggiornati. Otto serie sequenziali ABBAABBA con audit-bkl050-lighthouse.mjs e opzioni --priority devtools --gzip. Fornitori esterni bloccati. Mediane in ms verificate con statistics.median. Su Mission Control mobile A3 manca il periodo di inattività richiesto per il TBT. Il riepilogo A segnala correttamente errore, conserva LCP e CLS e usa tre valori validi per TBT e punteggio. B ha 48 esiti completi.

| Percorso | Profilo | TBT A | TBT B | LCP A | LCP B |
| --- | --- | ---: | ---: | ---: | ---: |
| Home | mobile | 1657 | 1490 | 3300 | 3309 |
| Home | desktop | 156 | 166 | 338 | 363 |
| status/ | mobile | 2790 | 2173 | 3095 | 3103 |
| status/ | desktop | 109 | 116 | 276 | 306 |
| roadmap/ | mobile | 2178 | 1827 | 2958 | 2840 |
| roadmap/ | desktop | 144 | 141 | 240 | 259 |
| analytics/ | mobile | 1793 | 1552 | 2855 | 2821 |
| analytics/ | desktop | 100 | 113 | 228 | 259 |
| mission-control/ | mobile | 7480 | 1346 | 3874 | 3612 |
| mission-control/ | desktop | 114 | 128 | 218 | 258 |
| observation-planner/ | mobile | 5557 | 2794 | 4737 | 4222 |
| observation-planner/ | desktop | 129 | 142 | 618 | 664 |

Il TBT mobile mediano cala sui sei percorsi, soprattutto su Mission Control e Planner. Su Status e Home il LCP mobile cresce di meno di 10 ms. Su desktop il LCP aumenta ovunque e il TBT mediano cresce su cinque pagine. Le serie sono limitate e non dimostrano un effetto causale su ogni pagina. Q4-MOBILE-01 resta aperto. Servono verifiche su dispositivi fisici e dati sul campo per INP, LCP e CLS.

Il test test-bkl050-layout-marker.py con directory B e A confronta 1.117 HTML, ammettendo solo attributo e versione CSS. Verificati 1.112 marcatori e cinque esclusioni inclusa la 404. La CI verifica la corrispondenza tra contenitore e marcatore sulla build corrente. Per il confronto visivo servire le due build su porte locali distinte e passare gli URL di loopback con slash finale a compare-bkl050-layout.cjs. Script esterni bloccati, sei percorsi, tre motori, due temi e larghezze 390 e 1440 px. Le prove preliminari hanno dato sei differenze, poi una dopo la decodifica delle immagini. Nella serie finale con attesa aggiuntiva di 300 ms ogni schermata resta identica alla sua replica dopo 200 ms. Tra A e B coincidono 71 coppie su 72. Il controllo esatto termina con codice 1. Sulla pagina Analytics a 1440 px in tema scuro su Chrome, Pillow rileva un solo pixel diverso alle coordinate (215, 558), RGB (148, 16, 29) contro (148, 16, 28). Scarto cromatico minimo senza spostamento visibile. Nessuna tolleranza introdotta nel test.

Rollback con revert congiunto di hook, stili, versione e controlli, rigenerazione della roadmap e nuova build strict.


## Sottomenu mobili del Planner, 2 gennaio 2027

La barra laterale contiene 1.853 dei 2.072 elementi del body prima degli script. Sotto la soglia mobile di Material il browser può evitare il rendering interno dei rami chiusi tramite content-visibility hidden. I collegamenti restano nel documento e il ramo corrente resta aperto. Nessuna modifica alle previsioni.

[Campioni delle due prove](evidence/BKL-050-PLANNER-MENU-2027-01-02.json). B usa la build Pages strict. A ne conserva tutti i file e rimuove soltanto il tag style data-dsg-mobile-branches da observation-planner/index.html.

| Misura mediana in ms | A | B |
| --- | ---: | ---: |
| Lighthouse mobile TBT | 2826 | 1843 |
| Lighthouse mobile LCP | 4591 | 4332 |
| LCP nella prova del menu | 4056 | 3818 |
| Due frame dopo apertura menu | 153 | 46 |
| Due frame dopo apertura ramo | 29 | 20 |

Eseguire audit-bkl050-lighthouse.mjs su A e B con output separati e opzioni --planner-mobile devtools --gzip in sequenza ABBABAAB. Otto misure complete senza avvisi e CLS zero. Per il menu usare audit-bkl050-home-css.cjs sulla build B con submenus --route=observation-planner --slow. Il runner alterna le varianti e verifica il primo collegamento dopo il ritorno dal ramo attivo. I due frame approssimano il costo iniziale e non misurano il completamento della transizione o INP.

Test test-bkl050-priority-scale.cjs su Chrome, Firefox e WebKit con larghezze 320 e 390 e testo al 100% e 200%. Dopo il ripristino al 100% verifica a 390 px la raggiungibilità del collegamento attivo, il ritorno, l'apertura del secondo ramo, il primo link e la richiusura. Restano aperti Q4-MOBILE-01 e le verifiche fisiche. Rollback con revert congiunto della regola nel template e dei controlli, rigenerazione roadmap e build strict.


## Sottomenu mobili di Mission Control, 2 gennaio 2027

La barra laterale contiene 1.853 dei 2.137 elementi del body prima degli script. Sotto la soglia mobile di Material il browser può evitare il rendering interno dei rami chiusi tramite content-visibility hidden. I collegamenti restano nel documento e il ramo corrente resta aperto. Nessuna modifica alle previsioni.

[Campioni delle due prove](evidence/BKL-050-MISSION-MENU-2027-01-02.json). B usa la build Pages strict. A ne conserva tutti i file e rimuove soltanto il tag style data-dsg-mobile-branches da mission-control/index.html.

| Misura mediana in ms | A | B |
| --- | ---: | ---: |
| Lighthouse mobile TBT | 1517 | 588 |
| Lighthouse mobile LCP | 3919 | 3462 |
| LCP nella prova del menu | 3488 | 3260 |
| Due frame dopo apertura menu | 141 | 44 |
| Due frame dopo apertura ramo | 16,6 | 16,85 |

Eseguire audit-bkl050-lighthouse.mjs su A e B con output separati e opzioni --mission-mobile devtools --gzip in sequenza ABBABAAB. Otto misure complete senza avvisi e CLS zero. Per il menu usare audit-bkl050-home-css.cjs sulla build B con submenus --route=mission-control --slow. Il runner alterna le varianti e verifica il primo collegamento dopo il ritorno dal ramo attivo. Il campo domReady vale zero in tutti gli otto campioni del menu e non fornisce una misura utilizzabile. I due frame approssimano il costo iniziale e non misurano il completamento della transizione o INP.

Test test-bkl050-priority-scale.cjs su Chrome, Firefox e WebKit con larghezze 320 e 390 e testo al 100% e 200%. Dopo il ripristino al 100% verifica a 390 px la raggiungibilità del collegamento attivo, il ritorno, l'apertura del terzo ramo, il primo link e la richiusura. Restano aperti Q4-MOBILE-01 e le verifiche fisiche. Rollback con revert congiunto della regola nel template e dei controlli, rigenerazione roadmap e build strict.
