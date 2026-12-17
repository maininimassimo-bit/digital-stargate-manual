# BKL-050 Q3 — integrità e qualità dei dati dinamici

Verifica preparatoria in isolamento, 17 dicembre 2026, baseline PR #675 candidata. I test sintetici usano sorgenti versionate, fixture e server loopback; non attestano persistenza runtime o continuità del relay reale. Le authority dei consumer restano read-only.

| Consumer | Sorgente | Fallback/identità | Evidenza reperibile |
|---|---|---|---|
| Status | relay v1/observatory-status; snapshot `data/realtime/observatory-status.json` | relay poi fallback, errore esplicito | test-eagle-health-portal-failure-injection, controllo Status browser |
| EAGLE | relay v1/eagle-health; snapshot `data/realtime/eagle-health.json` | fallback distinguibile e UNKNOWN su errore | test-eagle-health-portal-failure-injection |
| Home | roadmap.json, scientific-session-catalog.json, realtime/latest-observation.json | identità sessione, date separate, aggregati validi, indisponibilità e recupero | test-home-snapshot.cjs PASS |
| Latest observation | realtime/latest-observation.json | coordinate, epoch, zero, dati mancanti/invalidi; refresh | test-latest-observation.cjs PASS |
| Catalogo/Mission Control/Gallery | catalogo sessioni, proiezioni di immagini e transfer | identità sessione e asset, ritiro, errori indipendenti, refresh | test-scientific-session-publication.mjs PASS |
| Dettaglio sessione | catalogo versionato e sessionId | selezione esplicita, determinismo, catalogo vuoto fail-closed | test-scientific-session-detail-routing.mjs PASS |
| Confronto | session-comparison-projection.json | confrontabilità, unità, evidenza e authority | test-session-comparison-read-model.mjs PASS |
| Qualità scientifica | scientific-data-quality-projection.json, scientific-session-catalog.json, scientific-data-quality-f5-validation.json | identità proiezione, stale, evidenza mutata, zero vs indisponibile | test-scientific-data-quality-consumer.mjs PASS |
| Observation Planner | observation-planner-f9-current-night.json | incertezza, dry baseline, policy legacy, authority | test-observation-planner-f9-consumer.mjs PASS |
| Enterprise Search | search/search_index.json, scientific-observation-index.json | contratto pubblico, contenuti escape, path e stato | test-search-center.mjs PASS, controllo statico del contratto |

Esecuzione locale: `node --test .github/scripts/test-search-center.mjs .github/scripts/test-observation-planner-f9-consumer.mjs .github/scripts/test-scientific-data-quality-consumer.mjs .github/scripts/test-scientific-session-detail-routing.mjs .github/scripts/test-session-comparison-read-model.mjs .github/scripts/test-scientific-session-publication.mjs` -> 43/43 PASS. Con Playwright 1.62.1 e Chrome, `node .github/scripts/test-home-snapshot.cjs` e `node .github/scripts/test-latest-observation.cjs` -> PASS. Le prove precedenti sono nel [registro iniziale](BKL-050-AUDIT-BASELINE-2026-12-17.md). Nessuna nuova prova PixInsight, invocazione scientifica, modifica a pipeline o dati sorgente.

Residui Q3: inventario completo di ulteriori servizi e proiezioni, integrità su baseline finale, evidenze autorizzate di persistenza/restart e continuità reale dove applicabili. La verifica del contratto statico Search non equivale a prova end-to-end del ranking o dell'indicizzazione. Ripetere tutti i gate dopo le altre milestone.
