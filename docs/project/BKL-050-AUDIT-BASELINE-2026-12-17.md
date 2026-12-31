# BKL-050 — registro iniziale audit e difetti

Baseline 041d76258229246e9335812bfd45d0dbebc90a30. Evidenza sintetica pubblicabile: [JSON](evidence/BKL-050-BASELINE-2026-12-17.json). Inventario completo e misure grezze nel work BKL-050 (pages-baseline-audit.json, baseline-http-audit.json). Riproduzione: `python -m mkdocs build --strict --config-file mkdocs.pages.yml --site-dir <directory-esterna>` e `python .github/scripts/audit-bkl050-static.py --site <directory-esterna> --output <report.json>`.

## Registro difetti e disposizione

| ID | Evidenza | Severità proposta | Azione / stato |
|---|---|---|---|
| Q2-01 | Quattro risposte HTML pubbliche senza CSP, XFO, nosniff, Referrer-Policy; HSTS presente | Media, da contestualizzare per hosting | Valutare policy e supporto hosting; nessuna modifica infrastrutturale implicita |
| Q7-01 | GET robots.txt di progetto 404 | Informativa/da qualificare | robots.txt per origin; verificare effettivo controllo root, non assumere che file nel sottopercorso governi crawler |
| Q7-02 | 1018 HTML con meta description duplicate | Media SEO | Correzione candidata su Status, Analytics, Roadmap. Prima/dopo HTML verificato: tre descrizioni generiche sostituite con descrizioni specifiche; altre pagine residue. |
| Q7-03 | 583 titoli >60 caratteri | Indicatore, non errore assoluto | Revisionare pagine prioritarie e qualità semantica |
| Q7-04 | Tre HTML senza canonical (404.html, analytics/dashboard.html, scientific-transients-lab/index.html) | Da qualificare | Controllare scopo, sitemap e indicizzazione dei tre artefatti; 1032 URL univoci per 1035 HTML |
| Q5-01 | Nessun img senza alt; lang presente in tutti HTML | Evidenza parziale | Verificare qualità delle alternative, nomi accessibili, contrasto, tastiera e documenti; non prova WCAG |

## Flussi dati e regressioni iniziali

| Consumer | Sorgenti e fallback | Evidenza |
|---|---|---|
| Status/EAGLE | relay HTTPS v1/observatory-status e v1/eagle-health, snapshot statici docs/data/realtime | test-eagle-health-portal-failure-injection.mjs: hosted/fallback, stale, malformed e confini read-only |
| Latest observation | docs/data/realtime/latest-observation.json, survey con provider bloccati nella prova | test-latest-observation.cjs: coordinate, refresh, recovery, errori; PASS con Chrome e Playwright 1.62.1 |
| Catalogo/Mission Control/Gallery | proiezioni di sessione, versioni immagini, transfer e metriche | test-scientific-session-publication.mjs: identità, ritiro, errori, refresh, associazioni |
| Observation Planner | forecast e policy F9 | test-observation-planner-f9-consumer.mjs: uncertainty, baseline dry, legacy policy |
| Analytics | data-quality e session-comparison | test-scientific-data-quality-projection.mjs, test-session-comparison-projection.mjs |
| Workflow archivio | projection PixInsight read-only | test-pixinsight-processing-projection.mjs, nessuna elaborazione nativa |

23 test EAGLE/pubblicazione PASS, 19 sulla suite proiezioni PASS, test browser inizialmente MODULE_NOT_FOUND (dipendenza Playwright), ripetuto con versione del workflow scaricata e SHA512 verificato, PASS. Nessun provider live invocato nei test. Ulteriori flussi, OAT, persistenza dopo restart e copertura browser restano da qualificare.

## Performance e accessibilità

HTTP campionato 182–510 ms elapsed per quattro GET dalla postazione; include rete e download, non TTFB, LCP, INP, CLS o uptime. Misurazioni browser dedicate da eseguire. Audit HTML 1035 pagine, no immagini senza alt e no lang mancanti; non verifica contenuto alternativo o criteri A/AA. Resta audit automatico e manuale su temi, focus, tastiera, screen reader, zoom, contrasto e PDF; valutazione EAA separata. Device reali non ancora verificati.

## Q4/Q5/Q6 — misure browser pre-correzione accessibilità

[Evidenze per caso](evidence/BKL-050-BROWSER-BASELINE-2026-12-17.json). Playwright 1.62.1, Chrome ed Edge installati, 48 combinazioni di quattro pagine, tre viewport (390/768/1440), due temi. Tutti i casi hanno zero overflow di pagina e zero eccezioni JS osservate, temi default/slate confermati. Misure locali navigation responseStart 8,7–134,5 ms; LCP osservato 380–4968 ms, CLS cumulato nella finestra osservata 0–0,3057; campione 1,2 s dopo DOMContentLoaded, nessun throttling o RUM. LCP/CLS sono indicatori esplorativi, non CWV definitivi; INP e Lighthouse non misurati. Q4 rimane incompleto; nessuna soglia di accettazione dedotta.

Axe-core 4.14.1 con regole WCAG A/AA selezionate: 16 combinazioni di quattro pagine × due viewport × due temi. Due tipologie di violazione: color-contrast e label-content-name-mismatch, ciascuna presente in otto casi. Difetti seri su AllSky, strumenti di stato, control latest observation, badge planned e pulsante primario; pulsante Tema con aria-label che omette testo visibile. Correzioni candidate CSS localizzate e nome accessibile coerente con stato e azione successiva. Ripetizione della matrice necessaria. Non misurati screen reader, tastiera completa, zoom, dispositivi reali o documenti scaricabili; no dichiarazione di conformità.

## Retest Q5 — correzione contrasto e label

Prima scansione 12/16 casi con violazioni. Primo retest 4/16; residui AllSky colore link e strumenti light. Secondo retest 0/16, 38 risultati incomplete da verificare manualmente. [Report dettagliato](evidence/BKL-050-AXE-RETEST-2026-12-17.json). Regole CSS localizzate senza modifica di dati o authority; nome del tema contiene il testo visibile e l'azione successiva. Il secondo retest ha usato il precedente artefatto Pages con i due CSS finali sovrascritti nel solo artefatto locale; CI deve ripetere su build completa. Eseguito anche controllo delle quattro descrizioni prioritarie e inseriti gate permanenti in CI per metadata e campione axe. Nessuna attestazione WCAG generale. I report contengono soltanto dati del portale pubblico/HTML sintetico con provider bloccati.

## Q5/Q6 — reflow e tastiera

Il test iniziale a 320 CSS px su Roadmap osservava scrollWidth 372; l'header Material non lasciava restringere il titolo. Correzione CSS mirata a viewport <=24rem; su artefatto locale con CSS aggiornato, scrollWidth 320. Estensione Chrome 8 casi (4 pagine × 2 temi) a 320px: 0 overflow e 0 errori JS. Il primo tentativo di Enter con 300 ms non osservava il cambio; ripetizione con 1500 ms verifica System → Light → Dark → System, focus visibile preservato e nome accessibile coerente. Non è confermato un difetto funzionale del cambio tema. Test permanente usa attesa della condizione, non timeout fisso. Restano percorsi completi da tastiera, screen reader e reflow di tutte le pagine.


## Riesame del 22 dicembre

Q5-PDF-01 resta Major. Il campione iniziale di 31 PDF comprendeva 27 report di sessione e quattro documenti LTE. I due documenti UPS portano il totale a 33. Tutti i 33 originali pubblicati sono privi di struttura logica. [Verifica delle copie](BKL-050-PDF-ASSESSMENT-2026-12-17.md#confronto-dei-33-originali-pubblicati).

Q2 resta in osservazione dopo un 503 sulla roadmap. [Campione e limiti](BKL-050-SECURITY-ASSESSMENT-2026-12-17.md#campione-del-22-dicembre-fino-alle-1137-utc).


## Inventario Pages del 31 dicembre 2026

[Misure e percorsi esclusi](evidence/BKL-050-INVENTORY-2026-12-31.json) dal [deploy della PR #1349](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/52919929336). Verificata l'impronta SHA-256 dello ZIP prima della lettura. Il confronto con la build locale del 17 dicembre misura anche la crescita del sito.

| Indicatore | 17 dicembre | 31 dicembre |
|---|---:|---:|
| HTML | 1035 | 1117 |
| URL unici in sitemap | 1032 | 1112 |
| Pagine con descrizione duplicata | 1018 | 0 |
| Descrizioni assenti | 2 | 1 |
| Titoli oltre 60 caratteri | 583 | 638 |

Tutti i 1117 titoli sono distinti. La lunghezza resta un indicatore editoriale. La sola descrizione assente riguarda il laboratorio S4 isolato. Restano fuori sitemap e senza canonical anche la pagina 404, la dashboard Analytics e le due pagine LTE autonome. Nessuna modifica al laboratorio o alle scelte di indicizzazione.

Per ripetere il confronto eseguire lo stesso audit statico indicato in apertura sulla radice del pacchetto Pages. Confrontare ciascun loc della sitemap con la base del progetto seguita dal percorso HTML relativo, togliendo il suffisso index.html. Verificare che ogni pagina in sitemap dichiari lo stesso URL canonical. Nessuna discrepanza nel campione completo del pacchetto. Il conteggio per estensione include 33 PDF, 777 JSON, 116 JS, 12 MJS e 39 CSS. Questi conteggi non provano il caricamento dei servizi a runtime o l'indicizzazione effettiva. Ripetere inventario e verifica dei flussi sul candidato finale.
