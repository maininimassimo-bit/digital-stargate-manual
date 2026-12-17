# BKL-050 Q5 — protocollo manuale WCAG 2.2 AA

L'audit automatico axe è un campione di regole, non una certificazione. La matrice dei criteri A/AA deve usare la versione WCAG 2.2 e mappare ogni criterio all'interazione/artefatto applicabile. Ogni prova conserva viewport, browser, tema, page URL, data, procedura, esito e motivazione; N/A richiede motivazione specifica. Stati: PASS evidenziato, FAIL confermato, INCOMPLETE da verificare, N/A motivato.

| Criterio / area | Metodo | Stato |
|---|---|---|
| 1.1.1 | Testo alternativo significativo per immagini informative e decorative | Controllo presenza PASS, semantica da verificare |
| 1.3.1/1.3.2 | Struttura, heading, ordine e relazioni tabelle/moduli | Audit parziale, manuale aperto |
| 1.4.3/1.4.11 | Contrasto testo e controlli, entrambi i temi e stati | FAIL iniziale testo, retest candidato; controlli non testuali da verificare |
| 1.4.4/1.4.10/1.4.12 | Zoom 200%, reflow 320 CSS px, spaziatura | Da verificare; campione 390–1440 senza overflow non equivale a 320 |
| 1.4.13 | Contenuto al focus/hover, chiudibile e persistente | Da verificare |
| 2.1.1/2.1.2/2.4.3/2.4.7/2.4.11 | Navigazione tastiera, focus, assenza trap/occlusione | Da verificare con percorsi completi |
| 2.5.3 | Etichetta visibile nel nome accessibile | FAIL iniziale tema, retest candidato |
| 2.5.7/2.5.8 | Alternative a trascinamento e dimensione target | Da verificare |
| 3.1.1/3.1.2 | Lingua pagina/parti | Presenza lang rilevata, semantica aperta |
| 3.2/3.3 | Comportamento prevedibile, moduli, errori, aiuto e autenticazione | Da verificare sui percorsi applicabili, nessun invio reale non autorizzato |
| 4.1.2/4.1.3 | Nome, ruolo, valore e status dinamici | Axe parziale, screen reader e interazioni da verificare |
| Altri criteri A/AA | Checklist integrale del riferimento W3C, inclusi media e contenuti scaricabili | Da valutare per applicabilità e prova |

Percorsi prioritari: apertura homepage → navigazione Status → scelta tema → lettura telemetria sconosciuta; Analytics → catalogo → sessione → report; Roadmap → filtri e stato milestone; planner → filtri senza azioni operative. Tab/Shift+Tab, Enter/Space, Escape, lettura screen reader, verifica focus e reflow. Nessun dispositivo mobile fisico o screen reader attestato dalla sola emulazione Chromium. Per PDF: titolo, lingua, struttura tag, ordine lettura, alternative, link, tabelle; verificare documenti rappresentativi e classificare residui. EAA applicabilità legale separata, non inferita da axe.

## Q5 — estensione della matrice automatica e semantica dei gruppi

Sul candidato successivo a PR #673: 32 combinazioni di AllSky, Mission Control, Observation Planner, catalogo sessioni, gallery, confronto sessioni, report e Portal Map, Chrome, 390/1440 CSS px, temi chiaro/scuro, provider esterni bloccati. Baseline 0 violazioni e 54 risultati incomplete per regola/caso; 18 `aria-prohibited-attr` su contenitori generici con aria-label. Correzione: ruolo group per package corrente, gruppo controlli AllSky/vista e gruppo telemetria interna. Retest su nuova build completa: 32 combinazioni, 0 violazioni e 36 incomplete, nessun `aria-prohibited-attr`; residui 32 color-contrast con sfondi non determinabili e 4 link-in-text-block. Restano da verificare manualmente contrasto, semantica in screen reader e interazioni. Il ruolo non cambia autorità, dati o controlli.

[Evidenza prima](evidence/BKL-050-AXE-EXTENDED-BASELINE-2026-12-17.json), [evidenza dopo](evidence/BKL-050-AXE-EXTENDED-RETEST-2026-12-17.json). Riproduzione con `.github/scripts/audit-bkl050-axe.cjs <site> <output> allsky/ mission-control/ observation-planner/ scientific-session-catalog/ scientific-image-gallery/ session-comparison/ session-reports/ portal-map/`; la matrice di default CI conserva le quattro pagine prioritarie. I conteggi per regola/caso non sono conteggi di singoli elementi o criteri WCAG superati.
