# BKL-050 Q4 - performance e Core Web Vitals

Baseline locale Pages del secondo incremento BKL-050, Lighthouse 13.9.0 eseguito con Chrome headless, throttling simulato predefinito per mobile/desktop. Server loopback, provider HTTPS bloccati, proxy non raggiungibile per traffico remoto. Una misura per combinazione, non un percentile. Durante alcune misure era in esecuzione anche axe; possibile interferenza CPU e variabilita da verificare con misure seriali ripetute. Nessun RUM disponibile in questa prova.

| Pagina | Profilo | Score | LCP (s) | CLS | TBT (ms) |
|---|---|---:|---:|---:|---:|
| Home | mobile | 0.53 | 4.55 | 0.000 | 833 |
| Home | desktop | 0.43 | 12.03 | 0.000 | 1066 |
| status/ | mobile | 0.39 | 11.13 | 0.000 | 1940 |
| status/ | desktop | 0.61 | 3.76 | 0.000 | 785 |
| roadmap/ | mobile | 0.43 | 10.68 | 0.000 | 1164 |
| roadmap/ | desktop | 0.65 | 3.61 | 0.000 | 713 |
| analytics/ | mobile | 0.57 | 3.76 | 0.000 | 1074 |
| analytics/ | desktop | 0.65 | 3.61 | 0.000 | 688 |

[Evidenza baseline](evidence/BKL-050-LIGHTHOUSE-BASELINE-2026-12-17.json). Full JSON Lighthouse conservati nel work isolato. Riferimenti: [Chrome Lighthouse](https://developer.chrome.com/docs/lighthouse/overview), [Web Vitals](https://web.dev/articles/vitals). Obiettivi di riferimento LCP 2,5 s, CLS 0,1, INP 200 ms al 75esimo percentile reale; TBT misura sintetica e INP resta da misurare con interazioni. Nessuna attestazione CWV globale.

## Triage e intervento

Home mobile: 13.429 KiB trasferiti, indice di ricerca 8.484.504 byte, logo 1.148.145 byte (due richieste osservate con MIME diversi), catalogo scientifico 1.035.660 byte, hero 682.696 byte. Il server locale non usa compressione HTTP; i valori non equivalgono ai byte trasferiti in produzione. Il logo originale 1254x1254 RGBA viene conservato; derivato web 192x192 RGBA da 48.732 byte, riduzione 95,8%, referenziato da Material e dalla navigazione. Verificare che aspetto, navigazione e favicon siano corretti, ripetere Lighthouse e confrontare byte; la latenza e il TBT richiedono misure ripetute. Indice ricerca e catalogo: qualificare inizializzazione e compatibilita dei flussi prima di cambiare il caricamento.

Riproduzione: installare Lighthouse 13.9.0 in un ambiente Node isolato, impostare `DSG_LIGHTHOUSE_NODE_MODULES` alla relativa directory `node_modules`, eseguire `node .github/scripts/audit-bkl050-lighthouse.mjs <site> <output>`. Il percorso output deve essere esterno al repository per i report completi.

Confronto home mobile: totale rete 13.751.205 -> 11.555.492 byte (-15,97%) e due richieste logo da 1.148.467 -> 48.901 byte ciascuna. LCP 4,55 -> 4,57 s e score 0,53 in entrambi i campioni: nessun miglioramento temporale dimostrato dalla prova. Il plugin Material distribuisce l'indice di ricerca al browser all'apertura della pagina ([documentazione](https://squidfunk.github.io/mkdocs-material/plugins/search/)). Prima di cambiare copertura o navigazione, misurare e confrontare strategie compatibili con ricerca nativa, Search Center e documentazione governata.

## Retest derivato web

| Pagina | Profilo | Score prima -> dopo | LCP (s) prima -> dopo | TBT (ms) prima -> dopo |
|---|---|---:|---:|---:|
| Home | mobile | 0.53 -> 0.53 | 4.55 -> 4.57 | 833 -> 829 |
| Home | desktop | 0.43 -> 0.49 | 12.03 -> 7.52 | 1066 -> 728 |
| status/ | mobile | 0.39 -> 0.58 | 11.13 -> 3.76 | 1940 -> 1036 |
| status/ | desktop | 0.61 -> 0.45 | 3.76 -> 6.47 | 785 -> 1182 |
| roadmap/ | mobile | 0.43 -> 0.48 | 10.68 -> 5.75 | 1164 -> 1034 |
| roadmap/ | desktop | 0.65 -> 0.55 | 3.61 -> 4.25 | 713 -> 860 |
| analytics/ | mobile | 0.57 -> 0.61 | 3.76 -> 3.61 | 1074 -> 962 |
| analytics/ | desktop | 0.65 -> 0.45 | 3.61 -> 6.68 | 688 -> 1137 |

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
