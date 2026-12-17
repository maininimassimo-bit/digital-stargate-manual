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
