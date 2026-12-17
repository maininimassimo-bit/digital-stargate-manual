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

## Q5 — text spacing e reflow a 320/390 CSS px

Prova sintetica Chrome con line-height 1.5, letter-spacing .12em, word-spacing .16em e margine inferiore paragrafi 2em. Prima della correzione: 8/16 casi con overflow (tutte le quattro pagine prioritarie a 390px, entrambi i temi), scrollWidth 415. Diagnostica: il titolo Material non consentiva al pulsante ricerca e alle icone di rimanere entro la viewport perché la regola di shrink del titolo era limitata a 24rem. Estensione della regola al breakpoint del vero header mobile, 62rem. Retest su artefatto locale con solo CSS candidato sostituito: 16/16 senza overflow/errori. Regressione permanente in `test-bkl050-reflow.cjs` a 320 e 390 CSS px, PASS locale anche per focus e gruppi. La CI ripeterà su build completa. [Baseline](evidence/BKL-050-TEXT-SPACING-BASELINE-2026-12-17.json), [retest](evidence/BKL-050-TEXT-SPACING-RETEST-2026-12-17.json). Non copre perdita di contenuto, leggibilità o funzionalità di ogni elemento; prova manuale ancora necessaria.

## Q5-NAV-01 — navigazione da tastiera in Esplora

Prima della modifica, Chrome a 1440 × 900 CSS px su home, status, roadmap e analytics nei due temi. Il focus iniziale e il ritorno con Escape funzionavano. In 8/8 prove mancava il passaggio dall'ultimo al primo elemento con Tab e dal primo all'ultimo con Maiusc+Tab. Durante lo sviluppo il controllo dell'intero percorso ha individuato anche quattro link coperti dall'intestazione fissa in risalita e link saltati in WebKit. [Baseline](evidence/BKL-050-DRAWER-BASELINE-2026-12-17.json).

La finestra modale nativa isola il resto della pagina. Tab e Maiusc+Tab scorrono i controlli disponibili, il pannello mantiene il focus sotto l'intestazione e la chiusura ripristina lo scorrimento. Escape, pulsante di chiusura e clic sullo sfondo riportano a Esplora. Verificati anche passaggio alla ricerca e riduzione a 390 px con ritorno al logo mobile.

Retest su build locale con JS e CSS candidati, Chrome, Firefox e WebKit, quattro pagine e due temi, 24/24 combinazioni superate. Sulla home controllati tutti i 25 elementi avanti e indietro per ciascun browser e tema. Il test verifica focus attivo e raggiungibilità del centro del controllo tramite elementFromPoint a fine animazione. Non sostituisce la verifica del contrasto dell'indicatore o dell'annuncio con tecnologie assistive.

Ripetizione con Playwright e sito locale in DSG_TEST_BASE_URL, `node .github/scripts/test-bkl050-drawer.cjs`. DSG_ENGINE seleziona chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. La CI esegue Chromium. Verificare nuovamente dopo ogni modifica alla navigazione.

## Q5-NAV-02 — salto della navigazione e focus iniziale

Baseline 89468dcaa. Su 1.049 pagine del tema, 1.024 collegamenti al contenuto e 25 mancanti, inclusi home, roadmap, centro documentazione e 404. I tre HTML autonomi non usano il tema. In Chrome desktop il primo Tab sulla home si fermava sul logo nascosto. Nel centro documentazione il completamento della ricerca portava il focus al campo di interrogazione, con il controllo successivo fuori schermo. Su Status e Backlog a 390 px i titoli iniziavano circa 7 px dietro la barra fissa.

Difetto di navigazione da tastiera classificato Major nel perimetro del portale. Il collegamento nativo viene conservato quando presente. In assenza di indice si aggiunge una destinazione con tabindex negativo dopo i collegamenti ripetuti. Ordine naturale esplicito per collegamento e logo, anche in WebKit. Il logo nativo nascosto esce dal percorso desktop e il campo di ricerca resta raggiungibile con la scorciatoia. La ricerca federata non sposta automaticamente il focus. A 390 px nelle due pagine osservate i titoli iniziano circa 25 px sotto la barra.

Eseguire `python .github/scripts/test-bkl050-skip.py site` e, con DSG_TEST_BASE_URL su loopback, `node .github/scripts/test-bkl050-skip.cjs`. Il controllo statico verifica presenza e destinazione, quello Playwright usa Tab, Invio, il Tab successivo nelle pagine con controlli e il percorso alternativo al logo sulla home. Per la pagina 404 locale vengono ricondotti gli asset del sottopercorso Pages alla radice del server di test. Controlli di ricerca su desktop con tastiera e pulsante. Matrice sintetica su home, roadmap, documentazione, status, backlog e 404 a 1440 e 390 CSS px con Chrome, Firefox e WebKit. Le prove iniziali sul candidato superano 36 combinazioni. Restano da verificare annunci, contrasto del focus, ordine completo e hardware reale.

Build Pages strict locale finale. Il test statico ha verificato 1.049 destinazioni su 1.049 pagine del tema, comprese le 25 prima prive del collegamento. Playwright ha completato 36/36 combinazioni sulle sei pagine nei tre motori a due larghezze. La scorciatoia / e il pulsante Cerca aprono la ricerca su desktop. I tre HTML autonomi sono esclusi da questa prova di navigazione del tema.

## Q5-NAV-03 — aree di navigazione e nomi accessibili, 18 dicembre 2026

Baseline 9952b5076. In Chrome senza interfaccia grafica, su home, roadmap, status e documentazione a 390, 1.100 e 1.440 CSS px, due aree principali annidate in 6 casi su 12. A 1.100 px il collegamento al portale non aveva nome e il comando Esplora esponeva soltanto il simbolo del menu, su tutte e quattro le pagine. La barra laterale chiusa esponeva 38 o 39 aree a 390 e 1.100 px. Classificazione Major per la navigazione assistita, senza dedurre una violazione normativa da ogni singola regola di buona pratica.

Rimossi i due main interni senza modificare i contenuti o la regione di aggiornamento della roadmap. Nomi espliciti del logo e di Esplora. La visibilità della barra laterale e dei rami chiusi segue i controlli del tema. Retest su 12 combinazioni con una sola area principale, nessun rilievo nelle sette regole axe del retest e zero aree laterali esposte a menu chiuso sugli schermi ridotti. Sulla home a 390 px, conteggio 0, 1, 2, 1, 0 durante apertura, espansione, ritorno e chiusura.

[Evidenze prima e dopo](evidence/BKL-050-LANDMARKS-2026-12-18.json). Eseguire `node .github/scripts/test-bkl050-landmarks.cjs` con Playwright, axe-core e DSG_TEST_BASE_URL su loopback. DSG_AX_OUTPUT indica il file JSON facoltativo. Il conteggio delle aree principali usa CDP, i nomi e le navigazioni laterali sono verificati con Playwright. I controlli axe includono quattro regole sulle aree e due sui nomi dei collegamenti e pulsanti. Dopo la prima CI si aggiunge il controllo label-content-name-mismatch. Verifiche manuali di annuncio, orientamento e ordine di lettura ancora necessarie.

La CI 50180400149 ha rilevato una regressione nel candidato a 1.440 px. Il testo del marchio su due righe non aveva uno spazio fra i nodi HTML e il nome accessibile non coincideva. Riproduzione su Status nei due temi, aggiunta del separatore e nuova scansione locale su home, status, roadmap e analytics a 390 e 1.440 px. Zero violazioni automatiche in 16 casi, con 32 occorrenze di regole incomplete da esaminare manualmente. Il confronto delle sei regole comuni resta distinto dal controllo aggiunto.
