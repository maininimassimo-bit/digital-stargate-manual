# BKL-043 F5 — preparazione architetturale e piano operativo

Stato: proposta documentale, 2026-12-17. Baseline `041d76258229246e9335812bfd45d0dbebc90a30`.

## Dipendenze e fonti

| Dipendenza | Evidenza | Esito |
|---|---|---|
| BKL-030 | `docs/architecture/telemetry/BKL-030-Closure-2026-09-04.md` | Accettata con condizioni; riusare separazione e modalità read-only |
| BKL-036 F5 | `docs/project/BKL-036-F5-CLOSURE-2026-09-23.md` | Accettata; score EAGLE autonomo, cinque segnali obbligatori, UNAVAILABLE senza parziali |
| RC2 | `docs/project/RC2-CLOSURE-2026-09-23.md` | Baseline accettata; riusare tema, lifecycle e componenti |
| BKL-043 F4 | `docs/project/BKL-043-F4-STATUS-2026-10-01.md` | OPEN; lifecycle e acceptance finale mancanti |
| BKL-050 | `docs/project/BKL-050-FINAL-PORTAL-QUALITY-MILESTONE-2026-09-23.md` | Successiva alla chiusura F5 |

Autorità: `docs/project/FUNCTIONAL_ROADMAP_EXPANSION_2026-08-30.md`, sezione 16; `.github/roadmap/roadmap-source.json`; mandato DSG-AEM-001. Le soglie 29/12/2026 22:38:18 e 30/12/2026 10:28:49 Europe/Rome sono maturazione minima, non prova del lifecycle. Richiesti azione causale per generation, soft-delete, rimozione definitiva dopo sette giorni effettivi e latenza, riesame e accettazione Owner.

## Architettura e requisiti

Riutilizzare il disegno F2 in `docs/architecture/validation/BKL-043-F2-SYSTEM-DETECTION-ARCHITECTURE-2026-09-24.md` e l'envelope `contracts/telemetry/bkl-043-reliability-observation-v1.schema.json`. Il piano locale e il testimone indipendente hanno failure domain distinti. Le ricevute restano nel perimetro privato. Una proiezione minimizzata e separata è destinata al consumer Observatory Status (`docs/status/index.md`, `docs/javascripts/observatory-status.js`). Conservare il consumer EAGLE Health e il suo score. L'attuale relay latest-value non prova la durabilità storica; scelta del trasporto/proiezione e budget da approvare dopo F4. Nessun nuovo probe, accesso cloud o collector durante la preparazione.

| ID | Requisito | Verifica prevista |
|---|---|---|
| R01 | Stato ultimo task osservato, conclusione esatta e timestamp | T01, T07 |
| R02 | Heartbeat e freshness distinti dalla salute host | T02, T03, T04 |
| R03 | Tempo osservazione, ricezione e pubblicazione separati | T01, T05, T09 |
| R04 | Gap espliciti, copertura e limiti | T06, T10 |
| R05 | Idempotenza e consegne tardive senza regressione dello stato | T07, T08 |
| R06 | Minimizzazione e validazione del contratto | T11, T12 |
| R07 | Authority NONE; nessuna remediation o comando | T12, T13 |
| R08 | Accessibilità, tema, responsive e lifecycle RC2 | T14 |
| R09 | Misure di affidabilità solo con denominatori e popolazione qualificata | T10, T15 |
| R10 | Continuità EAGLE Health e fallback esistente | T13 |

Il reporter GitHub F4 osserva le conclusioni completed dei due workflow autorizzati. `success`, `failure`, `cancelled`, `skipped` e altre conclusioni restano distinte; un workflow event-driven senza eventi non è un guasto. Il reporter non ha outbox né retry POST automatico; errore di reporting resta separato dall'esito upstream. Riferimento: `docs/project/BKL-043-F4-GITHUB-REPORTER-ACTIVATION-2026-09-29.md`. La prova gap F4 è CONTROLLED_GAP_WITH_SAMPLED_SUPPORT; non costituisce copertura continua.

## Piano e criteri di passaggio

| WP | Requisiti | Deliverable | Criterio | Stato |
|---|---|---|---|---|
| F5.1 | R01-R10 | Questo assessment e dipendenze | Mapping e confini verificati | Candidato |
| F5.2 | R01-R07,R09 | Proposta contratto | Semantica, minimizzazione, freshness, accesso e costi riesaminati | Candidato |
| F5.3 | R01-R04,R08-R10 | Wireframe | Stati distinti, responsive e accessibilità | Candidato |
| F5.4 | R01-R10 | Catalogo scenari e fixture | Casi positivi/negativi riproducibili | Candidato |
| F5.5 | R01-R10 | Proiezione e consumer in branch | F4 accettata, scelte approvate, test CI | Attesa F4 |
| F5.6 | R01-R10 | Dossier OAT | Percorso reale autorizzato e corrispondenza valori | Attesa F4/F5.5 |
| F5.7 | R01-R10 | ARB poi RQ | Review separate sul candidato; finding risolti | Da eseguire |
| F5.8 | R01-R10 | PR, rilascio, handover | Acceptance Owner, CI, merge, Pages e rollback verificati | Attesa F5.6/F5.7 |

Gate di rilascio: head immutabile e allineato a main; CI applicabile; ARB poi RQ AI-assistite process-separated; nessun blocker/major aperto; rollback; autorizzazione di pubblicazione; verifica sul merge SHA e Pages. Nessun uso anticipato della deroga W-DSG-AEM-RULESET-001. Rollback documentale tramite revert del commit pertinente; futuro rollback consumer tramite revert della PR, mantenendo ricevute private e consumer preesistenti. Revisione autonoma delle modifiche documentali separata dall'accettazione formale.

## Registro decisioni e rischi

- D01: estensione affiancata alla pagina Status per riuso RC2, da approvare nel disegno UX.
- D02: contratto pubblico separato dall'envelope privato; nessun identificatore runtime, payload digest o raw log esposto.
- D03: rappresentare ignoto e copertura parziale esplicitamente; escludere metriche aggregate in assenza delle condizioni R09.
- Rischio A: ritardo lifecycle; nessuna data garantita, mantenere preparazione offline.
- Rischio B: confusione fra stato di raccolta e stato host; due indicatori e test negativi.
- Rischio C: duplicati/consegne tardive e clock incerto; identità, ordine e quality espliciti.
- Rischio D: pubblicazione dati privati; allowlist, validazione, review privacy e fixture interamente sintetiche.
- Rischio E: estensione del relay o costo; decisione Owner dopo F4, stima sulla frequenza e sul volume effettivi.
