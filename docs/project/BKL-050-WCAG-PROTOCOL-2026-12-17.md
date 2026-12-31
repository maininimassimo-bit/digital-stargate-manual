# BKL-050 Q5 — protocollo manuale WCAG 2.2 AA

L'audit automatico axe è un campione di regole, non una certificazione. La matrice dei criteri A/AA deve usare la versione WCAG 2.2 e mappare ogni criterio all'interazione/artefatto applicabile. Ogni prova conserva viewport, browser, tema, page URL, data, procedura, esito e motivazione; N/A richiede motivazione specifica. Stati: PASS evidenziato, FAIL confermato, INCOMPLETE da verificare, N/A motivato.

| Criterio / area | Metodo | Stato |
|---|---|---|
| 1.1.1 | Testo alternativo significativo per immagini informative e decorative | Controllo presenza PASS, semantica da verificare |
| 1.3.1/1.3.2 | Struttura, heading, ordine e relazioni tabelle/moduli | Audit parziale, manuale aperto |
| 1.4.3/1.4.11 | Contrasto testo e controlli, entrambi i temi e stati | FAIL iniziale testo, retest candidato; controlli non testuali da verificare |
| 1.4.4/1.4.10/1.4.12 | Zoom 200%, reflow 320 CSS px, spaziatura | Parziale. Vedi prove sul menu e reflow. Zoom nativo Chromium campionato su sei viste |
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

## Q5-COLOR-02 — 18 dicembre 2026

Chrome locale, axe 4.14.1, due temi e larghezze 390 e 1440 px, home, Stato, Analytics e roadmap. Le regole aria-prohibited-attr e link-in-text-block passano da 16 risultati incompleti complessivi a zero. Il test di navigazione esteso ha rilevato anche i filtri della documentazione, ora corretti.

Per il contrasto, 72 occorrenze sotto soglia su 2.234 campionate prima, 20 su 2.238 dopo. Le 20 sono tutte nella roadmap. Ripetendo le misure dopo lo scorrimento, il punto centrale di ogni riga ricade sul testo e il minimo campionato è 5,008:1. Le coordinate della cattura integrale possono includere sovrapposizioni o spostamenti. Nessuna conclusione di conformità sui gradienti, sui 244 casi esclusi o sugli stati non misurati.

Per riprodurre, servire la build Pages in locale e impostare DSG_TEST_BASE_URL, DSG_BROWSER_CHANNEL=chrome e DSG_AX_DIR su una directory vuota esterna. Con Playwright e axe-core eseguire node .github/scripts/audit-bkl050-backgrounds.cjs, poi python .github/scripts/audit-bkl050-backgrounds.py DIR REPORT.json con Pillow. Impostare DSG_AX_REPORT sul report e DSG_AX_SPOT su una seconda directory vuota. Eseguire node .github/scripts/audit-bkl050-roadmap-contrast.cjs e ripetere lo script Python sulla seconda directory con un secondo report e opzione --spot. Conservare le catture fuori dal repository.

[Misure aggregate](evidence/BKL-050-CONTRAST-2026-12-18.json)

## Q5-COLOR-03 — 18 dicembre 2026

Riesaminate le esclusioni Q5-COLOR-02 in Chrome locale su 16 combinazioni. Dei 244 casi, 86 sono voci di navigazione fuori schermo, 104 includono effetti e 46 colori con trasparenza o non RGB. Otto selettori :root non hanno testo diretto. I conteggi comprendono le ripetizioni tra pagine, temi e larghezze.

Q5-COLOR-03, Minor. Prima delle correzioni risultano sotto soglia 12 occorrenze nella roadmap, due in Stato e nove nel copyright. Queste ultime sono marginali e sensibili agli arrotondamenti. Dopo le correzioni, nessuna delle 236 misure ripetute risulta sotto soglia. Il minimo tra i 23 casi corretti è 5,523:1. Un controllo non valido nella versione finale ha richiesto la ripetizione di Stato a 1440 px in tema chiaro. La nuova sonda sospende il tempo nella sola scheda di Stato dopo il caricamento per evitare che il refresh periodico sostituisca il testo durante le tre catture. DSG_AX_CASE permette di ripetere una combinazione completa. Le altre misure originali sono state mantenute. La regressione di navigazione controlla opacità e contrasto del testo del piè di pagina rispetto al colore più chiaro del gradiente attuale. Se cambia lo sfondo aggiornare anche il riferimento del test.

Riproduzione con Playwright, Chrome e Pillow. Generare gli input Q5-COLOR-02 dalla build Pages del commit e32d0eff2 con audit-bkl050-backgrounds.cjs. Mantenere DSG_AX_DIR su quella cartella per entrambi i confronti. Impostare DSG_TEST_BASE_URL sul server locale della versione da misurare, DSG_BROWSER_CHANNEL su chrome e DSG_AX_SPOT su una nuova cartella esterna per ogni esecuzione. Eseguire node .github/scripts/audit-bkl050-composite.cjs e python .github/scripts/audit-bkl050-composite.py CARTELLA_SPOT REPORT.json.

Ogni elemento viene portato a centro schermo. Su ciascuna riga si confrontano fino a 15 punti dello sfondo con la stessa area evidenziata nel colore calcolato del testo. Un terzo riempimento magenta controlla che il browser abbia applicato l’evidenziazione. È una stima del colore composito, sensibile a spostamenti, trasparenze e immagini dinamiche. Non misura i glifi reali e non sostituisce la verifica manuale WCAG.

[Confronto per pagina e selettore](evidence/BKL-050-COMPOSITE-2026-12-18.json)

## Q5-NAV-04 — 18 dicembre 2026

Difetto di navigazione da tastiera riprodotto nella build Pages locale. La barra fissa nascondeva controlli tornando indietro con Maiusc+Tab. Il pulsante Torna su poteva coprirli in parte. Correzione con margine di scorrimento e riposizionamento della finestra quando il controllo attivo non rientra nello spazio disponibile.

Su home, roadmap, documentazione, Stato e Analytics a 390 e 1440 px di larghezza per 720 px di altezza, Chrome e Firefox hanno percorso 492 passaggi ciascuno, WebKit 248. Le sequenze native differiscono. Su 616 passaggi in avanti e 616 indietro, 86 coperture totali e 69 parziali prima, zero totali e 38 parziali col solo CSS, zero di entrambi i tipi dopo la correzione completa. Superato anche il test di salto in Chrome su sei percorsi e due larghezze.

Con Playwright impostare DSG_TEST_BASE_URL sulla build servita in locale e lanciare node .github/scripts/test-bkl050-focus-visibility.cjs per DSG_ENGINE chromium, firefox e webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. DSG_AX_OUTPUT indica il file JSON esterno. Il test blocca le origini esterne e usa movimento ridotto. Dopo il salto campiona al massimo 25 Tab nel main e altrettanti Maiusc+Tab. Controlla nove punti per rettangolo e ricontrolla dopo 500 ms se la visibilità è incompleta. La CI respinge un percorso vuoto o una copertura totale. I casi parziali sono diagnostici. Il campionamento non certifica la percezione del contorno, l’ordine di lettura o la conformità WCAG.

[Confronto per pagina e motore](evidence/BKL-050-FOCUS-2026-12-18.json)

## Q5-PTR-01 — 18 dicembre 2026

[WCAG 2.2, criterio 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html). Screening geometrico Chrome a 320, 390 e 1440 px, altezza 800 px. Sette pagine, barra superiore, indice espanso e menu Esplora desktop. Le 28 combinazioni includono contenuti ripetuti. Per bersagli inferiori a 24 px su almeno un asse si confrontano distanze dal centro agli altri rettangoli e fra centri dei bersagli piccoli. I rettangoli multilinea possono sovrastimare le intersezioni. Le misure non escludono sovrapposizioni e non coprono ogni controllo personalizzato.

Le segnalazioni passano da 54 a 27. I 23 accessi rapidi della mappa sono stati ampliati e le 27 segnalazioni su quella pagina sono rientrate. Restano 26 occorrenze su due larghezze nei punti del grafico SQM, con la stessa destinazione ora disponibile in tabella, e un link Scientific Platform nella frase sulla cronologia della pagina Stato a 320 px. Valutare rispettivamente le eccezioni per controllo equivalente e testo in linea. Il conteggio da solo non determina violazioni o conformità.

Confronto sessioni, aprire **Valori e provenienza** e selezionare la notte per raggiungere la relativa scheda. Nessuna modifica alle misure, alle coordinate o alla provenienza. In Chrome, Firefox e WebKit, tre larghezze ciascuno, verificati 23 accessi rapidi e 20 link di sessione per combinazione. Rettangoli di almeno 44 × 44 px CSS e nove punti centrali raggiungibili. Verificata la corrispondenza di tutti i link con la proiezione e i punti del grafico. Aperta l’ultima scheda con tocco emulato alle due larghezze minori e clic su desktop. I dispositivi reali restano da provare.

Riproduzione su build Pages locale con DSG_TEST_BASE_URL, Playwright e origini esterne bloccate. Eseguire node .github/scripts/audit-bkl050-targets.cjs con DSG_AX_OUTPUT esterno per lo screening e node .github/scripts/test-bkl050-targets.cjs per le asserzioni, impostando DSG_ENGINE su chromium, firefox o webkit. Per Chrome impostare anche DSG_BROWSER_CHANNEL=chrome.

[Misure e aperture verificate](evidence/BKL-050-TARGETS-2026-12-18.json)

## Q5-PTR-02 — 18 dicembre 2026

Difetto di navigazione SQM, Major corretto nel campione. Una parte del marcatore selezionava la notte adiacente per sovrapposizione delle aree trasparenti. Il ritaglio SVG assegna lo spazio condiviso al centro più vicino. La tabella offre link equivalenti anche per punti indistinguibili. Per aprire una notte specifica in una zona affollata usare **Valori e provenienza** e selezionare la data.

Le 26 segnalazioni geometriche di Q5-PTR-01 sui punti mobili riguardano funzioni disponibili anche tramite i link di almeno 44 × 44 px della tabella. Il caso Stato a 320 px riguarda un link in una frase. La distanza dal centro al frammento più vicino del collegamento precedente supera 81 px CSS nei tre motori, mentre il rettangolo unico comprende spazio vuoto. Nel campione si applicano rispettivamente controllo equivalente e testo in linea. Rimangono da verificare i dispositivi fisici e gli altri percorsi.

Chrome, Firefox e WebKit a 320, 390 e 1440 px. Per ciascuno dei 20 punti, centro e 32 posizioni a raggio 4 in coordinate SVG. Su 5.940 campioni per versione, 227 associazioni errate prima, zero dopo e nessuna posizione vuota. La proiezione ha lo stesso SHA-256 nelle due build. Nella versione corretta intercettate prima della navigazione 180 attivazioni al centro con tocco simulato o clic, tutte verso la sessione prevista. Il conteggio geometrico non misura errori degli utenti. Le prove sintetiche Node verificano copertura delle intersezioni e alternative per coordinate coincidenti.

Eseguire node --test .github/scripts/test-sky-quality-trend.mjs e node .github/scripts/test-bkl050-sqm-points.cjs con lo stesso ambiente di Q5-PTR-01. Il secondo test fallisce sulla versione iniziale, salvare i conteggi emessi prima dell’asserzione per il confronto.

[Confronto e verifica dei frammenti](evidence/BKL-050-SQM-HIT-2026-12-18.json)

## Q5-REF-01 — 18 dicembre 2026

**Confronto sessioni.** Selezionare **Sospendi aggiornamenti** per leggere senza nuove verifiche automatiche. I dati già visualizzati possono diventare obsoleti. Un errore di una richiesta già partita può comunque rimuovere il confronto. **Riprendi aggiornamenti** avvia una verifica appena libera la richiesta in corso. L’intervallo ordinario resta di cinque minuti a pagina visibile. Ricaricando la pagina si riparte in modalità automatica.

Difetto di navigazione riprodotto su tre motori a 390 px. Al cambio della proiezione la tabella si chiudeva, perdeva lo scorrimento e il focus lasciava la notte selezionata. Dopo la modifica, la stessa destinazione resta attiva nella tabella o sul grafico. Se la notte scompare il focus passa al riepilogo della tabella, in caso di errore al titolo di indisponibilità. Il focus esterno resta invariato. La pagina annuncia lo stato della verifica tramite role=status.

Prova su build Pages locale con dati intercettati e orologio simulato, 390 e 1440 px, Chrome, Firefox e WebKit. Sei combinazioni superate, 12 richieste ciascuna. Verificati due intervalli in pausa senza richieste, ripresa, dati invariati, rimozione della notte, errore HTTP 503, ripristino, rifiuto di autorità incompatibile e risposta trattenuta durante pausa e ripresa. Quattro scansioni axe senza violazioni automatiche con contrasto indeterminato. Restano da verificare gli annunci assistivi e i dispositivi fisici.

Eseguire node .github/scripts/test-bkl050-comparison-refresh.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome impostare DSG_BROWSER_CHANNEL=chrome. Le risposte simulate restano nella scheda di test.

[Confronto prima e dopo](evidence/BKL-050-COMPARISON-REFRESH-2026-12-18.json)

## Q5-REF-02 — 18 dicembre 2026

**Catalogo delle sessioni.** Scegliere **Sospendi aggiornamenti** per fermare le verifiche automatiche ogni 60 secondi e al ritorno sulla pagina. I dati possono diventare obsoleti. **Aggiorna catalogo** esegue una verifica senza togliere la pausa. **Riprendi aggiornamenti** richiede il catalogo aggiornato e ripristina le verifiche periodiche. Ricaricando la pagina si riparte in modalità automatica. Gli errori rimuovono comunque le schede non verificabili.

In Chrome, Firefox e WebKit a 390 px, anche un aggiornamento senza variazioni sostituiva i collegamenti e rimuoveva il focus. La versione corretta conserva il nodo quando il contenuto è identico, ripristina il collegamento della stessa sessione se la scheda cambia e porta al conteggio dei risultati quando la sessione scompare. Corretta anche la perdita del focus attivando il pulsante manuale da tastiera.

Sei combinazioni a 390 e 1440 px, dieci richieste del catalogo ciascuna. Verificati anche la pausa attraverso due intervalli e un evento di visibilità, il rifiuto del secondo clic durante una richiesta, la risposta tardiva, il recupero da HTTP 503 e il focus sulla ricerca. Le quattro scansioni axe lasciano il contrasto indeterminato senza violazioni automatiche. Restano da provare gli annunci assistivi e i dispositivi fisici.

Usare node .github/scripts/test-bkl050-catalog-refresh.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome impostare DSG_BROWSER_CHANNEL=chrome. Orologio e risposte sono simulati nella scheda di prova. Eseguire anche node .github/scripts/test-session-catalog-consistency.cjs per dati, filtri, conteggi, ricevute e indisponibilità.

[Confronto prima e dopo](evidence/BKL-050-CATALOG-REFRESH-2026-12-18.json)

## Q5-REF-03 — 18 dicembre 2026

**Qualità scientifica.** Scegliere **Sospendi aggiornamenti** per leggere senza nuove verifiche automatiche. I dati possono diventare obsoleti. **Riprendi aggiornamenti** richiede la verifica di catalogo, proiezione e rapporto F5. La pausa vale per la pagina corrente, con intervallo ordinario di cinque minuti a pagina visibile. Un errore di una richiesta già iniziata può rimuovere i dati anche durante la pausa.

A 390 px, tre motori azzeravano la ricerca e il filtro, chiudevano le sezioni, riattivavano la serie nascosta e perdevano il focus alla sostituzione del contenuto. Ora il ripristino usa gli identificativi della configurazione e della sessione e le destinazioni dei collegamenti. Se una verifica fallisce il grafico e le schede vengono sostituiti dai messaggi di indisponibilità.

Chrome, Firefox e WebKit a 390 e 1440 px, undici richieste del rapporto per combinazione. La prova locale intercetta la risposta e varia data e digest ricalcolato della copia di test. Verificati anche la selezione del testo, la tabella, il punto del grafico, la legenda, la pausa, la ripresa, il digest errato, HTTP 503 e il recupero. Corretto il ruolo del gruppo del grafico. Quattro scansioni axe senza violazioni automatiche con contrasto indeterminato. Verifiche assistive e dispositivi reali aperti.

Eseguire node .github/scripts/test-bkl050-quality-refresh.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome impostare DSG_BROWSER_CHANNEL=chrome. Orologio e risposte sono simulati nella scheda. Eseguire anche node --test .github/scripts/test-quality-trend.mjs.

La prima esecuzione CI ha segnalato una differenza verticale tra grafico e atlante. In locale le coordinate risultavano uguali alle tre larghezze affiancate e i riquadri erano impilati a 390 px. Per evitare misure in istanti diversi il test legge entrambi i rettangoli insieme dopo il caricamento dei caratteri. Soglia invariata sotto 2 px, dimensioni positive obbligatorie. Tre ripetizioni locali superate su quattro larghezze e due temi.

[Confronto prima e dopo](evidence/BKL-050-QUALITY-REFRESH-2026-12-18.json)

## Q5-REF-04 — 18 dicembre 2026

**Planner F9.** Sospendi aggiornamenti interrompe le nuove verifiche automatiche nella pagina. Una richiesta già iniziata può ancora invalidare dati. Alla scadenza scompaiono previsioni e risultati e il cielo passa allo stato sconosciuto. Riprendi aggiornamenti richiede una nuova verifica.

Eseguire node .github/scripts/test-immersive-planner-refresh.cjs con Playwright e DSG_TEST_BASE_URL locale. Impostare DSG_ENGINE su chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Orologio e risposte sono simulati. Trattenere la risposta mentre si seleziona Solo nuovi target. Dopo la sostituzione verificare selezione e focus. Provare la pausa con Spazio, il timer, il ritorno alla pagina, la scadenza e la ripresa. Il test Node test-observation-planner-f9-consumer.mjs copre anche incertezza e policy precedente.

[Esito su tre motori](evidence/BKL-050-PLANNER-REFRESH-2026-12-18.json). Restano aperte le prove con tecnologie assistive.

## Q5-REF-05 — 18 dicembre 2026

**Dashboard esecutiva.** Sospendi aggiornamenti interrompe il controllo ogni cinque minuti e annulla una richiesta pendente. Riprendi aggiornamenti avvia subito la verifica nella pagina visibile. Se il server non risponde correttamente, leggere la data dello snapshot mantenuto a fondo pagina.

Difetto di gravità media riprodotto su tre motori. Dopo la sostituzione dello snapshot si perdevano ricerca, selezione, focus e apertura dei dettagli di target e configurazioni. Ora il filtro viene riapplicato alla nuova tabella. Verificati focus sul campo e sul riepilogo, pausa con Spazio, HTTP 503 alla ripresa, recupero e rifiuto della pagina priva del campo di ricerca.

Eseguire node .github/scripts/test-immersive-executive-dashboard.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome impostare DSG_BROWSER_CHANNEL=chrome. Orologio e risposte di aggiornamento sono simulati.

Con audit-bkl050-axe.cjs sulla rotta analytics/dashboard/ a 390 e 1440 px, i dieci testi a basso contrasto nel tema chiaro e le aree scorrevoli senza accesso da tastiera in entrambi i temi non producono più violazioni automatiche. Resta un controllo del contrasto inconclusivo per combinazione. Grafico e tre tabelle hanno regioni nominate. A 390 px Freccia destra scorre la tabella delle sessioni nei tre motori.

[Prova prima e dopo](evidence/BKL-050-EXECUTIVE-REFRESH-2026-12-18.json)

## Q5-REF-06 — 18 dicembre 2026

**Dettaglio sessione.** Sospendi aggiornamenti ferma i controlli automatici ogni minuto e al ritorno nella pagina. Una richiesta in corso può concludersi. Aggiorna catena informativa resta disponibile. Riprendi aggiornamenti avvia la verifica se la pagina è visibile e libera.

Il test Node esteso prima falliva per il comando assente. Ora verifica anche il ritiro di una pubblicazione durante la pausa tramite aggiornamento manuale. Eseguire node --test .github/scripts/test-scientific-session-publication.mjs e node .github/scripts/test-immersive-detail-refresh.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Orologio simulato, richieste esterne bloccate.

Corretti sei testi sotto soglia nel tema chiaro tra legenda meteo e connettori. audit-bkl050-axe.cjs sulla rotta scientific-session-detail/ a 390 e 1440 px in entrambi i temi non rileva più violazioni automatiche. Rimane il contrasto parzialmente indeterminato. Gravità seria secondo axe per il contrasto iniziale.

[Prove prima e dopo](evidence/BKL-050-DETAIL-REFRESH-2026-12-18.json)

## Q5-REF-07 — 18 dicembre 2026

**Mission Control.** Sospendi aggiornamenti interrompe le nuove verifiche automatiche al minuto e al ritorno sulla pagina. Una richiesta in corso può concludersi. Aggiorna copertura resta disponibile. Riprendi aggiornamenti richiede una verifica a pagina visibile se non ce ne sono in corso.

Difetto di gravità media. Il controllo al minuto faceva perdere il focus sul collegamento Apri della sessione recente. Ora il nome accessibile identifica la sessione. A 390 px su Chrome, Firefox e WebKit il focus ritorna sulla stessa destinazione e rimane sul comando di pausa se la persona si sposta durante la richiesta. Con HTTP 503 il gruppo resta focalizzato senza collegamenti obsoleti.

Eseguire node --test .github/scripts/test-scientific-session-publication.mjs e node .github/scripts/test-immersive-mission-refresh.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Orologio simulato, richieste esterne bloccate. Quattro scansioni axe senza violazioni automatiche, contrasto parzialmente indeterminato.

[Prove prima e dopo](evidence/BKL-050-MISSION-REFRESH-2026-12-18.json)

## Q5-REF-08 — 18 dicembre 2026

**Home.** Sospendi aggiornamenti home blocca le nuove verifiche automatiche al minuto e al ritorno sulla pagina sia nel riepilogo sia nella vista astronomica. I pulsanti nelle due sezioni cambiano insieme. Aggiorna riepilogo e Aggiorna vista astronomica restano indipendenti. Riprendi aggiornamenti home verifica entrambe le sezioni a pagina visibile se libere.

Difetto di gravità media. Prima, in un minuto simulato, i tre motori rilevavano una lettura del catalogo e due dell’ultima osservazione senza possibilità di pausa. A 390 px verificati Spazio, assenza di nuove letture automatiche dei due file durante la pausa, aggiornamenti manuali, persistenza della pausa e ripresa dall’altro comando.

Eseguire node .github/scripts/test-immersive-home-refresh.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Orologio simulato, richieste esterne bloccate. Ripetere test-home-snapshot.cjs e test-latest-observation.cjs. Quattro scansioni axe senza violazioni automatiche, contrasto parzialmente indeterminato.

[Prove prima e dopo](evidence/BKL-050-HOME-REFRESH-2026-12-18.json)

## Q5-REF-09 — 18 dicembre 2026

**Stato osservatorio.** Sospendi aggiornamenti ferma i nuovi controlli periodici dei dati osservatorio ed EAGLE nel browser. Le richieste avviate possono concludersi. Riprendi aggiornamenti avvia una rilettura. La scadenza rimane attiva. AllSky e le animazioni sono fuori da questa prova.

Prima della correzione, a 8 secondi e 1 ms dalla partenza simulata la proiezione era scaduta ma la pagina mostrava ancora OPEN, 17 °C e CPU al 23%. Ora scadenza della proiezione e scadenza del singolo segnale rimuovono i valori, compresa la diagnostica. La verifica del punteggio copre segnale assente, punteggio incoerente, qualità STALE, fallback di archivio e recupero. Il browser controlla freschezza, presenza dei dati e coerenza dello stato aggregato. La valutazione delle soglie resta al produttore.

Eseguire node .github/scripts/test-immersive-status-expiry.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Orologio e risposte relay simulati, altre origini bloccate. Ripetere test-immersive-dome-sync.cjs e node --test .github/scripts/test-eagle-health-portal-failure-injection.mjs. Quattro scansioni axe senza violazioni automatiche, contrasto parzialmente indeterminato.

[Prove prima e dopo](evidence/BKL-050-STATUS-EXPIRY-2026-12-18.json)

Q5 e Q8, ricerca. Nel primo workflow della PR #720 la chiusura con Esc è fallita. Su Chrome, Firefox e WebKit il callback a 80 ms spostava il focus dopo la chiusura. Ora il campo si inizializza subito. La prova test-immersive-search-escape.cjs con orologio simulato controlla il ritorno al pulsante e il testo digitato prima degli 80 ms.

Q8, Planner F9. Dopo il nuovo import e9ea0365f il test modificava la fine della notte senza riallineare i campioni. Riprodotto il rifiuto della proiezione incoerente. Ora si simulano i tempi del run e della pubblicazione conservando la finestra e tutte le ore. Prova superata sui tre motori con il nuovo import.

## Q5-REPORT-01 — indice e report delle sessioni, 18 dicembre 2026

Build strict Pages su 3da304698. A 320 px il contenitore dell’indice ospitava una tabella di 502 px. Dal collegamento alla verifica di luglio, Tab raggiungeva il primo link della tabella in Chrome, un contenitore senza nome in Firefox e il body in WebKit. Nessun nome di tabella negli snapshot iniziali dell’indice e del report del 14 luglio.

Dopo la correzione il contenitore ha ruolo region, istruzioni e tabindex 0 solo quando il contenuto supera lo spazio disponibile. Verificati ingresso con Tab, spostamento con frecce destra e sinistra, uscita con Tab, rimozione della tappa a 1440 px e ripristino a 320 px nei tre motori. La prova WebKit verifica l’uscita, senza presumere che Tab raggiunga un collegamento. Un primo passaggio ha segnalato ResizeObserver in WebKit, riprodotto anche sulla build precedente durante il ridimensionamento. Il test continua a segnalare ogni eccezione.

Eseguire test-bkl050-report-html.py sulla build. Impostare DSG_TEST_BASE_URL alla radice locale terminante con barra ed eseguire node .github/scripts/test-bkl050-report-navigation.cjs con Playwright 1.62.1 e DSG_ENGINE chromium, firefox o webkit. In CI controllo dei due report estremi dell’indice. In Chrome con DSG_BROWSER_CHANNEL=chrome e DSG_ALL_REPORTS=1 verificati tutti i 27 report. Accessibility.getFullAXTree conferma per ciascuna tabella il nome della sessione e le intestazioni e celle nello stesso ordine del testo reso, comprese le trasformazioni CSS. Prova automatica, senza sintesi vocale o dispositivo fisico.

[Esiti e limiti](evidence/BKL-050-REPORT-NAVIGATION-2026-12-18.json)

## Percorso dei report, 18 dicembre 2026

La pagina corrente riporta il titolo della sessione senza il carattere del permalink. Il controllo statico verifica presenza univoca, ordine prima del titolo e nome su 27 report. Il test di navigazione verifica anche il link Home. Rimane il controllo con lettore di schermo.

## Q5-TRAIL-01, 18 dicembre 2026

Nel primo capitolo e nel backlog il percorso duplicava il simbolo del link permanente. Test di regressione in test-immersive-portal.cjs sul capitolo. Controllare nome della navigazione, pagina corrente, Home e conservazione del permalink. Non equivale a verifica manuale WCAG.

## Q5-LTE-01, 18 dicembre 2026

[Tabelle LTE](../operations/lte-manciano-2026-12-17/profili.md). Con pypdf verificati ordine, nomi, fonte DEM ed etichette delle frequenze nelle 19 pagine del PDF. Confronto delle curve basato sui dati archiviati e sulle espressioni in geografia.py, senza estrazione dei tracciati vettoriali. Eseguire python .github/scripts/test-bkl050-lte.py site per confrontare le 12474 celle al livello di arrotondamento dichiarato. Presenza di didascalie, intestazioni di riga e colonna e regioni nominate. Rimangono la verifica con lettore di schermo e la valutazione semantica dei grafici.

## Q5-LTE-02, 18 dicembre 2026

Trascrizioni storiche disponibili nello [studio LTE](../operations/lte-manciano-2026-12-17/index.md). Eseguire python .github/scripts/test-bkl050-lte-archive.py site --pdf con pypdf. Confronto in ordine del testo estratto esclusi spazi, piè di pagina ripetuti e didascalie aggiunte. Confronto di pagina e destinazione delle 58 annotazioni, senza contattare i siti esterni. Il test CI senza --pdf verifica le [impronte di riferimento](evidence/BKL-050-LTE-ARCHIVE-2026-12-18.json) dei PDF, del testo, delle celle e dei collegamenti. La corrispondenza non attesta comprensione assistita o conformità PDF/UA.

## Q5-LTE-03 · Prove PDF locali, 18 dicembre 2026

Le quattro pagine HTML LTE verificate alimentano stampe sperimentali A3 orizzontali. I 19 profili sono presentati in 57 tabelle di 27 campioni con intestazioni ripetute esplicitamente. Questa versione tabellare non riproduce i tracciati del PDF grafico. La prima prova A4 aveva duplicato intestazioni e numerazione nel testo estratto. Dopo la correzione di impaginazione, metadati e liste, veraPDF rilevava ancora due regole fallite per documento (7.18.5 e 7.18.1). Inseriti i nomi visibili in Contents dopo confronto URL. Esito finale automatico 4/4. [Evidenza](evidence/BKL-050-LTE-PDF-LAB-2026-12-18.json).

Da una build Pages strict verificata, con Playwright e DSG_BROWSER_CHANNEL impostato a chrome, usare due directory nuove esterne al checkout. Eseguire anche i test LTE dell’HTML. Usare pypdf 7.2.0, pypdfium2 5.15.2 e Pillow per il confronto.

```text
python .github/scripts/test-bkl050-lte.py site
python .github/scripts/test-bkl050-lte-archive.py site --pdf
node .github/scripts/probe-bkl050-lte-pdf.cjs site ../lte-raw
python .github/scripts/probe-bkl050-lte-structure.py ../lte-raw ../lte-lab
verapdf -f ua1 --format xml ../lte-lab
python .github/scripts/test-bkl050-session-reading.py --lte ../lte-raw ../lte-lab
```

Controllare quattro esiti normali con isCompliant true. Le impronte identificano la singola esecuzione. Il confronto PDFium a scala 2 riguarda la stampa Chrome prima e dopo l’intervento strutturale. Verificati 16.094 riferimenti, ordine logico rispetto al testo di stampa normalizzato, intestazioni, liste e 60 annotazioni. Non attesta equivalenza grafica agli originali, lettura assistita o conformità completa. I PDF generati non vanno pubblicati come documenti accettati.

## Q5-PDF-02 · Segnalibri, 18 dicembre 2026

Conservare separatamente i prototipi precedenti e rigenerare i due insiemi in nuove directory esterne con i generatori Chrome, le correzioni di struttura e i test di lettura già descritti. Eseguire per ogni insieme `python .github/scripts/test-bkl050-pdf-outlines.py STAMPE COPIE_CORRETTE COPIE_PRECEDENTI`. STAMPE contiene anche le intestazioni del documento HTML di stampa. Il confronto verifica titolo, ordine e profondità, destinazione XYZ sulla pagina, presenza del testo e scarto massimo ammesso di 5 punti rispetto al primo carattere. La soglia è interna al test. Il rendering PDFium a scala 1 deve coincidere con quello della versione precedente. Ripetere veraPDF in modalità UA-1 sui due insiemi. [Risultati del laboratorio](evidence/BKL-050-PDF-OUTLINES-2026-12-18.json). Non equivale a verifica manuale né ad accettazione dei PDF pubblicati.

## Q5-TABLE-01 · Tastiera, 18 dicembre 2026

Per le tabelle standard che eccedono il contenitore, Tab raggiunge il gruppo, le frecce laterali scorrono e Tab prosegue. La denominazione include numero e didascalia o titolo di sezione disponibile. Verificare 2.1.1, 2.1.2 e 2.4.7. Il test automatico inserisce un pulsante temporaneo prima di ogni tabella larga per isolare il passaggio con Tab. Non dimostra ordine globale o annunci del lettore di schermo. [Misure](evidence/BKL-050-TABLE-SCROLL-2026-12-18.json).

## Q5-TABLE-02 · Intestazioni, 18 dicembre 2026

Per 1.3.1, test-bkl050-table-scroll.cjs verifica nomi distinti per pagina, struttura delle righe, attributi scope e ruoli. In Chrome verifica anche nomi e numero di intestazioni nell’albero di accessibilità. Prima della modifica Chrome esponeva 150 intestazioni di colonna, nessun nome di tabella e nessuna intestazione di riga. Verificati testo, stile inline e collegamenti delle 875 celle rispetto alla build precedente. [Evidenza](evidence/BKL-050-TABLE-HEADERS-2026-12-18.json). Restano gli annunci reali.

## Q5-SKY-01, 18 dicembre 2026

Chrome con WebGL2 e Aladin reale sulla home pubblica con script candidato locale. Corrette le violazioni axe select-name e image-alt nel visore. Verificati sette elementi, frecce, Home, End, Invio da SIN a MOL, Esc, Tab e clic esterno. Test isolato in Chrome, Firefox e WebKit con due opzioni simulate. In Firefox il test di riserva ora attende la decodifica della nuova sorgente prima di verificare la richiesta. [Evidenza e limiti](evidence/BKL-050-SKY-CONTROLS-2026-12-18.json).

## Q5-SEARCH-02, 18 dicembre 2026

Prima, il titolo della voce 46 riceveva il focus oltre 6.000 pixel sopra la vista e Chiudi lo perdeva. Collegamenti con q potevano anche aprire Material e bloccare lo scorrimento mobile. Chrome con JS e CSS candidati, 290 voci Operations in sei pagine nello stesso ordine del servizio, ricaricamento della pagina finale riuscito. A 320, 390 e 1440 pixel focus visibile sul primo risultato, sul dettaglio e sul pulsante di origine dopo Esc. Nessuna violazione axe nel Search Center dopo la chiusura. Test isolato in Chrome, Firefox e WebKit con 101 risultati, navigazione, link precedente, chiusura ed esito singolo dopo cambio ricerca. [Evidenza](evidence/BKL-050-SEARCH-PAGES-2026-12-18.json).

## Q5-REPORT-03, 19 dicembre 2026

Chrome sulle pagine pubbliche. Riscontrati nell’albero di accessibilità 577 blocchi di testo tra titoli, paragrafi e voci di elenco dei 27 report. A 320 pixel verificati anche ordine e celle KPI. Il test segue i childIds e confronta i nodi StaticText ignorando gli spazi e il simbolo di permalink. Per ripetere su tutti i report impostare DSG_ALL_REPORTS=1 e DSG_TEST_BASE_URL alla radice della build servita, poi eseguire `node .github/scripts/test-bkl050-report-navigation.cjs`. La CI ordinaria campiona primo e ultimo rapporto. Il riscontro non verifica pronuncia, annunci o usabilità con un lettore di schermo. [Evidenza](evidence/BKL-050-REPORT-CONTENT-2026-12-19.json).

## Q5-KEY-01, 19 dicembre 2026

PR #783 integrata e verificata su Pages. Q5 e Q8. Le sette scorciatoie globali di Material si possono disattivare a fondo pagina. Prove locali superate su Chrome, Firefox e WebKit. Q10 aperta. In test-immersive-search-escape.cjs disattivare con Spazio a 320 px, ricaricare e verificare f, s, /, p, virgola, n e punto. A 1440 px verificare la digitazione in ricerca, la riattivazione e il messaggio in caso di scrittura negata. [Evidenza automatica](evidence/BKL-050-SHORTCUTS-2026-12-19.json). Restano le prove manuali.

## Q5-KEY-02, 19 dicembre 2026

PR #784 integrata e verificata su Pages. Q5 e Q8. Preferenza delle scorciatoie sincronizzata tra schede aperte e al ritorno nella cronologia. Prove locali superate su Chrome, Firefox e WebKit. Q10 aperta. Aprire due schede dello stesso profilo sul capitolo introduttivo. Disattivare nella prima e premere / nella seconda. Verificare che la ricerca rimanga chiusa. Cambiare capitolo nella seconda, riattivare nella prima e tornare indietro nella seconda. [Prova automatica](evidence/BKL-050-SHORTCUT-SYNC-2026-12-19.json). Il ritorno non prova il riuso della cache di navigazione.

## Q5-KEY-03, 19 dicembre 2026

PR #785 integrata e verificata su Pages. Q5, Q6 e Q8. Scorciatoie coerenti in 8 ritorni su 8. Quattro ripristini da cache in Chrome ed Edge e quattro caricamenti ordinari in Firefox e WebKit. Q10 aperta. Eseguire `node .github/scripts/test-bkl050-shortcut-history.cjs` con Playwright e DSG_ENGINE impostato a chromium, firefox o webkit. Per Chromium scegliere DSG_BROWSER_CHANNEL chrome o msedge e impostare DSG_REQUIRE_BFCACHE a 1 per richiedere entrambi i ripristini. In due schede isolate nello stesso contesto si modifica la preferenza mentre il lettore è sul secondo capitolo. Al ritorno sul primo si verificano casella, memoria e risposta al tasto /. Solo l’ultimo evento pageshow con persisted vero attesta il ripristino. [Risultati per versione](evidence/BKL-050-SHORTCUT-HISTORY-2026-12-19.json). Nessuna prova manuale o mobile.

## Q5-ALLSKY-01, 19 dicembre 2026

PR #803 integrata e verificata su Pages. Q5 e Q8. La pausa Allsky conserva il fotogramma visualizzato e ignora le risposte tardive su home e stato osservatorio. Q10 aperta. Criteri 1.1.1 e 2.2.2. Nella versione precedente, attivando Vista essenziale con Spazio prima della prima risposta, il JPEG di prova appariva malgrado lo stato sospeso. Ora nessuna nuova immagine viene inserita durante la pausa. Il testo alternativo distingue il fotogramma fermo indicando l’ora locale di ricezione.

Eseguire `node .github/scripts/test-bkl050-allsky-pause.cjs site --all` dopo la build, con Playwright e i tre motori disponibili. Test isolato del controller su markup generato, immagini del repository, rete intercettata e orologio simulato. Sette richieste per combinazione. Verificati focus sul pulsante, ricezione tardiva, conservazione del fotogramma, nessun refresh in pausa, timeout, errore e recupero. CI su Chromium. [Evidenza](evidence/BKL-050-ALLSKY-PAUSE-2026-12-19.json).

Sulla home pubblicata prima della modifica, Tab e Maiusc+Tab a 320, 640, 390 e 1440 px hanno raggiunto i sei link e il pulsante in Chrome e Firefox. In WebKit con le impostazioni del test è stato raggiunto solo il pulsante. Nessuna occlusione rilevata nei punti campionati. Da verificare la navigazione dei link con tastiera completa su Safari reale. Nessuna attestazione di conformità complessiva.

## Q5-KEY-04, 19 dicembre 2026

PR #805 integrata e verificata su Pages. Q5, Q6 e Q8. Percorso da tastiera della home verificato nei due sensi in 12 combinazioni. Safari reale e Q10 aperti. Criteri 2.1.1, 2.4.3, 2.4.7 e 2.4.11. Prima, WebKit saltava i sei link. Anche su una pagina minima con un link fra due pulsanti, Tab e Alt+Tab passavano al secondo pulsante. Con tabindex zero entrambi raggiungevano il link. Con i soli indici espliciti, in Chrome a 390 × 844 un ritorno rapido con Maiusc+Tab lasciava il link Allsky a y = −143 px. Con lo scorrimento immediato durante il focus visibile, tre ripetizioni Chrome alle quattro dimensioni sono passate prima della serie finale. Il comportamento del link nativo in WebKit non basta per dichiarare una violazione WCAG.

Eseguire `node .github/scripts/test-bkl050-home-keyboard.cjs` con DSG_TEST_BASE_URL alla radice della build locale servita via HTTP con slash finale e DSG_ENGINE impostato a chromium, firefox o webkit. Il test attende l’arrivo del salto al contenuto. Tab attraversa Mission Control, sessioni, Allsky Pocket, configurazione, installazione, Allsky e il pulsante per la vista essenziale. Maiusc+Tab li percorre in senso inverso. Verificati focus visibile e nove punti per rettangolo. Nella pagina stato si parte dal pulsante di pausa e si raggiunge Allsky tornando poi al pulsante, verificando il centro del controllo. Quattro dimensioni della finestra per motore. [Evidenza](evidence/BKL-050-HOME-KEYBOARD-2026-12-19.json). Nessun dispositivo fisico o lettore di schermo in questa serie.


Q5, 19 dicembre. Dopo #822–824 la verifica CI ha rilevato due tabelle TerB senza nome e intestazioni di riga. Aggiunte le associazioni per cronologia SMS e consumi SIM2 senza cambiare i valori. Su otto pagine LTE, 40 tabelle controllate per motore in Chrome, Firefox e WebKit. TerB ha quattro tabelle, otto intestazioni di colonna e sedici di riga. Dopo #825 è stata aggiunta la quinta tabella TerB sui cicli SIM. Il generatore riconosce le colonne anche quando cambia l’orario del backup. Controllate ora 41 tabelle per motore, 12 intestazioni di colonna e 18 di riga su TerB. Ripetere test-bkl050-table-scroll.cjs sulla build Pages. Q10 aperta.


## Q5-LTE-96, 19 dicembre 2026

PR #821 integrata e verificata su Pages. Q5 e Q8. Esteso il controllo LTE a 84 tabelle in 15 pagine. Percorso e collegamenti LTE disponibili prima degli script. Preferenza delle scorciatoie verificata sui tre motori. Q10 aperta. Nella build precedente E05, FA e FB avevano sei tabelle senza nome e senza intestazioni di riga. Il test esteso falliva su E05. Nell’audit storico otto azioni erano identificate da priorità ripetute. Le intestazioni ora identificano le azioni. Il confronto con gli originali conferma testo, celle e indirizzi senza riscrivere i PDF.

WebKit a 320 px segnalava notifiche di ridimensionamento non consegnate sulle pagine di archivio. Anticipare solo la navigazione LTE non bastava. Nella prova isolata, omettendo il controllo delle scorciatoie l’avviso scompariva. La versione finale include il controllo disabilitato nel footer del tema e ne carica subito lo stile. JavaScript collega il gestore una sola volta e abilita la casella. Con JavaScript disattivato la casella resta nascosta. In Firefox disabilitare il completamento automatico della casella e distinguere il gestore dallo stato disabled ha superato la prova di ritorno alla pagina precedente.

Sulla build strict con mkdocs.pages.yml eseguire `python .github/scripts/test-bkl050-lte-archive.py site --pdf` e `python .github/scripts/test-bkl050-lte.py site`. Servire site localmente con DSG_TEST_BASE_URL alla radice con slash finale. Per ogni DSG_ENGINE chromium, firefox e webkit eseguire `node .github/scripts/test-bkl050-table-scroll.cjs` e `node .github/scripts/test-immersive-search-escape.cjs`. In locale DSG_BROWSER_CHANNEL=chrome per Chromium. Verificati nomi, righe e colonne delle 84 tabelle per motore. Fra quelle con scorrimento gestito dal tema, 19 richiedevano scorrimento a 320 px e hanno superato la prova da tastiera. Profili e trascrizioni hanno regioni dedicate. [Evidenza](evidence/BKL-050-LTE-COVERAGE-2026-12-19.json). Nessuna attestazione di lettura vocale.


## Q5-97, 19 dicembre 2026

PR #827 integrata e verificata su Pages. Q5 e Q8. Verificate 86 tabelle LTE in 16 pagine, comprese le due di H-A. Aggiunti nomi e intestazioni alle tre tabelle della dashboard anche dopo aggiornamento. Q10 aperta. Confronto delle celle prima e dopo il trattamento HTML con contenuti invariati. In WebKit il caricamento iniziale ha prodotto un errore ResizeObserver. Il test attende ora i font prima del filtro e due frame tra le variazioni di layout e continua a intercettare tutti gli errori. Vedi [evidenza](evidence/BKL-050-TABLE-HEADERS-2026-12-19.json).


## Q3-98, 19 dicembre 2026

PR #829 integrata e verificata su Pages. Q3 e Q8. La dashboard conserva i dati visibili se un aggiornamento fallisce i controlli strutturali. Verificati nove casi negativi, stati vuoti espliciti e recupero. Q10 aperta. In caso di errore restano invariati filtro e focus sul riepilogo. La regione di stato segnala il problema. [Evidenza](evidence/BKL-050-DASHBOARD-INTEGRITY-2026-12-19.json).


## Q5-100, 19 dicembre 2026

PR #833 integrata e verificata su Pages. Q3, Q5 e Q8. La dashboard mostra le sessioni con dati per completamento e RMS e spiega la finestra dei salvataggi. Valori invariati. Q10 aperta. Verificate le dimensioni delle 21 note e del testo del catalogo in cinque larghezze e due temi su tre motori, anche dopo aggiornamento a 390 px. Test automatico, senza valutazione vocale.


## Q5-101, 19 dicembre 2026

PR #834 integrata e verificata su Pages. Q3, Q5 e Q8. Le schede mensili espongono ore e sessioni per mese e una percentuale leggibile. Riconciliati quattro mesi con i CSV. Q10 aperta.

In Chrome le etichette del grafico formavano una sequenza continua. Il valore di luglio con due decimali era disponibile nel titolo della barra. Ora la scheda di luglio espone anche 13,67 ore e 3 sessioni. Il misuratore comunica 35,0% alla precisione del testo visibile. Verificati ruoli e testo con Playwright, anche dopo aggiornamento. Il controllo automatico non certifica la lettura vocale. [Evidenza](evidence/BKL-050-MONTHLY-CARDS-2026-12-19.json).


## Q5 e Q6, incremento 110 del 20 dicembre 2026

[Controllo Firefox su PR #843](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/843#issuecomment-7877639735). Nei confronti A/A solo elementi nascosti variavano. Con tutti i gruppi espansi i 16 confronti A/B sono risultati identici.

Con JavaScript attivo, prima della correzione, WebKit Playwright saltava Home dopo il collegamento alla mappa in 4/4 dimensioni, sia in locale sia su Pages. Riprodotto anche su HTML minimo con due link seguiti da details e summary. Con tabindex zero sul secondo link il focus lo raggiunge. Osservazione specifica della configurazione provata, senza inferenze su ogni installazione Safari.

Nella build strict candidata 320697 occorrenze di link in 1063 menu di sezione hanno tabindex zero. Sulla home 6461 byte aggiunti, 109 byte dopo gzip livello 6. Il test CI verifica link, salto del gruppo chiuso, Invio, Tab e Maiusc+Tab. Con DSG_SECTION_FULL=1 eseguire node .github/scripts/test-bkl050-section-keyboard.cjs con DSG_TEST_BASE_URL locale, DSG_ENGINE chromium, firefox o webkit e DSG_BROWSER_CHANNEL chrome per Chromium. Solo GET interni.

Tre motori per quattro viewport, 320x256, 390x844, 768x844 e 1440x900. Con tutti i gruppi aperti, focus iniziale sulla mappa e 535 Tab per combinazione. Superate 6432 verifiche di ordine e visibilità parziale tramite almeno un punto raggiungibile su 15 campionati. Il test non certifica contrasto del focus, visibilità integrale o funzionamento dello screen reader.

[Esiti per browser](evidence/BKL-050-SECTION-KEYBOARD-2026-12-20.json)


## Q5 e Q6, incremento 111 del 20 dicembre 2026

Nella versione #844 su Pages, WebKit Playwright saltava i link dei report da tastiera a 320 e 1440 px. Nella prima build con tabindex zero, Chrome a 320 px dava il focus ad Apri con il bordo sinistro a 316 px e larghezza di circa 27 px. Lo scorrimento orizzontale ora mantiene un margine di 6 px quando disponibile. Nessun cambio di destinazione o ordine.

Dopo build Pages strict, eseguire python .github/scripts/test-bkl050-report-html.py --site SITE. Verificati 2197 blocchi ordinati, 27 tabelle KPI e corrispondenze dei file PDF. Per le prove interattive eseguire node .github/scripts/test-bkl050-report-navigation.cjs con DSG_TEST_BASE_URL locale, DSG_ALL_REPORTS=1 e DSG_ENGINE chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome.

Partenza dalla nota sulla verifica dei file di luglio. A 320 px verificare la regione scorrevole e le frecce. A 1440 px verificare la rimozione della regione. Tornare a 320 px. In ciascuna fase Tab raggiunge i 54 collegamenti e Maiusc+Tab torna al punto iniziale. Il test controlla ordine, limiti orizzontali e un punto nel centro della porzione visibile. Verificare anche la navigazione dei report e le intestazioni KPI. Il confronto con l'albero di accessibilità completo usa Chrome. Il server locale ha registrato connessioni interrotte durante la navigazione tra pagine, senza errori JavaScript o fallimenti delle verifiche. Restano necessari i test con tecnologie assistive reali. Q5-PDF-01 resta aperto.

[Esiti delle prove](evidence/BKL-050-REPORT-KEYBOARD-2026-12-20.json)


## Q5 e Q6, incremento 112 del 20 dicembre 2026

Nella versione #845 su Pages, dopo il focus sul primo collegamento della tabella Documentazione e allegati LTE, Tab in WebKit Playwright usciva dalla tabella a 320 e 1440 px. La build strict candidata modifica esclusivamente i 17 attributi tabindex dei link nel confronto della tabella con quella precedente. Il test statico test-bkl050-report-html.py verifica la precedenza delle alternative HTML nelle quattro righe dei PDF e confronta i file pubblicabili con gli originali.

Eseguire node .github/scripts/test-bkl050-lte-keyboard.cjs con DSG_TEST_BASE_URL locale, DSG_ENGINE chromium, firefox o webkit e DSG_BROWSER_CHANNEL chrome per Chromium. Le richieste sono limitate a GET interni. Dopo essere usciti dalla tabella con Maiusc+Tab, entrare con Tab, attraversare tutti i 17 collegamenti e tornare al primo in 16 passi. Il controllo verifica che almeno un frammento di testo sia entro i limiti orizzontali e raggiungibile nel suo punto centrale. Il centro del rettangolo complessivo di un titolo su più righe potrebbe cadere nello spazio vuoto.

Tre motori e quattro viewport, 396 verifiche di focus. Il test non attiva gli allegati e non qualifica i PDF per la lettura assistita. Q5-PDF-01 resta aperto.

[Esiti delle prove](evidence/BKL-050-LTE-KEYBOARD-2026-12-20.json)


## Q6-120, incremento 120 del 20 dicembre 2026

Difetto Major di accesso ai risultati. Su Pages a 390 per 800 CSS px il pannello mobile misurava 26 px, con il primo risultato sotto il bordo inferiore. La sfocatura della testata limitava il contenitore della ricerca fissa. Rimuovendo il filtro a ricerca aperta il pannello misura 752 px nei tre motori. A 960 px Material passa al campo di ricerca visibile.

Con risposta 503 simulata Chrome restava su Inizializza la ricerca dopo dieci secondi. Dopo cinque secondi la modifica offre la mappa senza diagnosticare un guasto. Tab dal campo raggiunge il collegamento. Se arriva un risultato mentre il collegamento ha il focus, Maiusc+Tab torna al campo senza perdere il testo. Escape prima della soglia annulla il messaggio.

Eseguire node .github/scripts/test-bkl050-search-wait.cjs con DSG_TEST_BASE_URL locale, DSG_ENGINE chromium, firefox o webkit e DSG_BROWSER_CHANNEL chrome per Chromium. Verificare il centro del primo risultato e aprire il capitolo 18 da sei viewport. Simulare indice lento, risposta 503 e chiusura anticipata. Superati 33 casi locali. Gli errori Service Unavailable sono attesi solo con il 503 simulato. Nessuna prova fisica o vocale.

[Evidenza e tempi](evidence/BKL-050-SEARCH-WAIT-2026-12-20.json)


## Ricerca mobile, incremento 121

Su Pages #854 nei tre motori Esc lasciava il focus nel campo nascosto e Tab raggiungeva lo scorrimento invisibile. Per WCAG 2.1.1, 2.4.3 e 2.4.7 verificati in locale il ritorno al pulsante visibile, Tab e Maiusc+Tab, Invio e Spazio. La query emergenze e il primo risultato rimangono disponibili nelle sette dimensioni. Ripetere con node .github/scripts/test-bkl050-search-return.cjs nel workflow portal-immersive-validation. [Evidenza](evidence/BKL-050-SEARCH-RETURN-2026-12-20.json). Simulazione browser, nessuna attestazione di conformita globale.


## Navigazione nei risultati, incremento 122

Firefox a 320 x 256 su Pages #855. Dopo due Freccia giu e una Freccia su, il primo risultato iniziava a -41 px e il campo copriva il centro del collegamento. Il link funzionava ma il titolo era nascosto. Per verificare la visibilita del focus e la navigazione da tastiera eseguire node .github/scripts/test-bkl050-search-keyboard.cjs nel workflow portal-immersive-validation. Verificati localmente due punti per ogni selezione, indirizzo, titolo e chiusura del pannello in nove combinazioni. [Evidenza](evidence/BKL-050-SEARCH-KEYBOARD-2026-12-20.json). Prova mirata, conformita AA complessiva ancora da valutare.


## Tabelle prima del caricamento degli script, incremento 128

Sulla versione pubblica #861 senza JavaScript a 320 px, Chrome, Firefox e WebKit misuravano 502 px per la pagina dei report e 802 px per lo studio LTE. Difetto di adattamento della pagina. Il nuovo contenitore mantiene lo scorrimento bidimensionale nella tabella e lascia il testo della pagina nella finestra. Controlli mirati per 1.4.10 e 2.1.1.

Build strict. Confronto byte per byte dei 50 elementi table tra le due build, nessuna variazione. Eseguire node .github/scripts/test-bkl050-static-tables.cjs con DSG_TEST_BASE_URL e DSG_ENGINE del workflow immersivo. Per ogni motore, 13 pagine e 50 tabelle a 320 x 640 senza script. Tolleranza di un pixel. Su 21 contenitori con eccedenza, focus e freccia destra spostano il contenuto senza spostare la pagina. Con JavaScript ripetere test-bkl050-report-navigation.cjs, test-bkl050-table-scroll.cjs e test-bkl050-lte-keyboard.cjs. [Risultati](evidence/BKL-050-STATIC-TABLES-2026-12-20.json). Nessuna dichiarazione di conformita complessiva.


## Adattamento del manuale, incremento 129

Sulla build di ec82fa901, a 320 px senza JavaScript, 25 capitoli su 44 in Chrome, 23 in Firefox e 24 in WebKit richiedevano scorrimento orizzontale della pagina. Larghezza massima 902 px. Cause osservate nelle tabelle da quattro colonne e nel codice in linea. Controllo mirato per 1.4.10 e 2.1.1.

Confrontati i 176 elementi table delle due build, byte invariati. Dopo la build strict eseguire node .github/scripts/test-bkl050-chapter-reflow.cjs con DSG_TEST_BASE_URL e DSG_ENGINE del workflow immersivo. A 320 x 640 nessuna eccedenza nei 264 percorsi locali, con e senza JavaScript. Focus e freccia destra hanno spostato le 41 tabelle larghe senza spostare la pagina in ciascuna delle sei combinazioni. Il test limita le richieste al sito in esame. Il server locale ha registrato anche connessioni interrotte durante le navigazioni. La prova verifica geometria e tastiera, non la consegna di ogni risorsa. [Misure per capitolo e risultati](evidence/BKL-050-CHAPTER-REFLOW-2026-12-20.json).

Il run Linux 50614543775 ha rilevato 321 px nel capitolo 06 senza JavaScript. Nel run 50615746214 la larghezza vincolata alle tabelle corte non ha risolto il problema. Un elemento code raggiungeva 320,796875 px. Ritirata la modifica alle tabelle corte e riservato spazio ai frammenti di codice in linea, privi dei bordi laterali su schermo piccolo. Conservato il limite rigoroso di 320 px anche in CI.


## Larghezza delle pagine documentali, incremento 130

Su d1d20d09f, con Chrome senza script a 320 x 640, 465 documenti su 1068 superavano la finestra. Di questi, 312 in architecture e 132 in project. La dashboard Analytics autonoma arrivava a 1132 px. Delle misure di partenza, 794 sono state ripetute dopo errori del primo passaggio, riducendo a due le pagine simultanee e aumentando a 128 la coda del server. I conteggi finali richiedono HTTP 200 e caratteri caricati per ogni documento.

La build candidata aggiunge 279 contenitori su 178 pagine, applica il trattamento del codice in linea alle sezioni interessate e corregge la griglia della dashboard autonoma anche nel generatore. Confronto byte per byte degli elementi table e svg tra build, 2239 tabelle e nessuna differenza. Generatore provato con output temporaneo separato. Tutti i 1068 documenti misurati rientrano a 320 px. Controllo geometrico circoscritto alla build locale prima delle note di rilascio, senza attestazione di conformita AA.

Dopo la build strict servire site su 127.0.0.1, impostare DSG_TEST_BASE_URL alla radice locale con barra finale, DSG_ENGINE a chromium e DSG_BROWSER_CHANNEL a chrome. Eseguire node .github/scripts/audit-bkl050-document-reflow.cjs site e conservare lo standard output JSONL. Per la prova mirata del workflow immersivo eseguire node .github/scripts/test-bkl050-document-reflow.cjs. Nove percorsi in tre motori con e senza JavaScript, 54 misure di larghezza e 90 prove di scorrimento da tastiera. [Esiti per sezione](evidence/BKL-050-DOCUMENT-REFLOW-2026-12-20.json).


## Alternativa al grafico mensile, incremento 131

Nella pagina analytics/dashboard.html di #864 il valore di efficienza era disponibile nel titolo interno delle forme SVG ma assente dalla rappresentazione accessibile osservata in Chrome. Aggiunta una lista di mesi e valori visibili, generata sugli stessi aggregati del grafico. Se manca RMS viene indicato come non disponibile. La versione storica usa i valori del suo grafico.

Eseguire python .github/scripts/test-bkl050-analytics-archive.py per confrontare la lista con barre, punti ed etichette della versione storica e del generatore. Verificati anche dati vuoti, valore mancante, escaping e sei alterazioni respinte. Eseguire node .github/scripts/test-bkl050-analytics-archive.cjs con DSG_TEST_BASE_URL e DSG_ENGINE del workflow immersivo. Tre motori a 320 e 1280 px, rappresentazione accessibile, primo Tab e Invio verso la dashboard corrente. In Chrome anche controllo del testo statico tramite DevTools. [Evidenza](evidence/BKL-050-ANALYTICS-ARCHIVE-2026-12-20.json). Prova vocale ancora necessaria.


## BKL-050 Q8, incremento 132

Il test test-bkl050-analytics-archive.cjs assegna il focus al link di approfondimento nella dashboard corrente, lo attiva con Invio e verifica URL e titolo di destinazione. Il test non certifica la lettura vocale.


## BKL-050 Q5, incremento 134

Il test test-immersive-executive-dashboard.cjs verifica dieci ulteriori aggiornamenti invalidi per motore e tre casi validi (0%, 100%, arrotondamento al decimo). In caso di errore controlla avviso, filtro e focus. Dopo un errore ResizeObserver su WebKit il test attende due fotogrammi dopo il passaggio a 390 px e dopo il filtro. Rimane il controllo sugli errori della pagina. Lettura vocale da verificare.


## Inventario dei media

Incremento 135 del 20 dicembre 2026. La [scansione offline](evidence/BKL-050-MEDIA-2026-12-20.json) copre 1068 pagine HTML, 128 script JS/MJS e sei immagini PNG/WebP della build Pages. Nessun elemento audio o video, traccia, incorporamento o file preregistrato riconosciuto. Le due librerie Three.js contengono riferimenti ad API multimediali. La presenza di codice della libreria da sola non dimostra una riproduzione.

| Vista | Contenuto | Verifica |
| --- | --- | --- |
| Home, Allsky e Stato | Immagine JPEG periodica Allsky | Tre elementi con testo alternativo, da verificare rispetto alle informazioni visive |
| Stato | Diretta MJPEG della TVCC interna | Un elemento con testo alternativo. Il client richiede audio disattivato e il relay produce fotogrammi JPEG. Quattro test locali del relay superati |

Il [contratto della TVCC](../developer/dome-camera-public-relay.md) esclude l'audio. Non sono state aperte connessioni alle telecamere. Restano da verificare in esercizio eventuali contenuti inseriti dinamicamente, servizi esterni e avvii automatici. L'inventario non misura i lampeggi, non valuta la qualità delle alternative e non determina da solo l'inapplicabilità dei criteri 1.2.1-1.2.5 e 1.4.2.

Dopo la build Pages eseguire `python .github/scripts/test-bkl050-media.py site`. Il controllo segnala per riesame nuovi candidati riconoscibili da tag, URL, estensione, indicatori di animazione PNG/WebP o chiamate JavaScript note. Controlla anche le quattro immagini dinamiche e le loro alternative. I casi sintetici includono dodici riscontri positivi e un esempio di markup mostrato come testo.


## Prove browser dei media

Incremento 136 del 20 dicembre 2026. [Nove prove locali](evidence/BKL-050-MEDIA-RUNTIME-2026-12-20.json) su Home, Allsky e Stato in Chrome, Firefox e WebKit. Il test `node .github/scripts/test-immersive-media-runtime.cjs` usa DSG_TEST_BASE_URL e DSG_ENGINE. In CI viene eseguito con Chromium. Le risposte delle telecamere sono simulate con metadati e una fotografia locale. Le altre richieste esterne vengono bloccate.

- La pausa da tastiera mantiene il testo alternativo di pausa e impedisce richieste Allsky per 31 secondi simulati. La ripresa carica una nuova immagine.
- Nella pagina Stato ogni motore ritira il fotogramma TVCC per cinque varianti del campo audio (vero, assente, stringa false, nullo e zero). Il ripristino del booleano falso consente di ricevere nuovamente il fotogramma.
- Prima dei controlli positivi non sono stati rilevati elementi audio o video, eventi play, richieste di tipo media o costruzioni Audio e AudioContext nei percorsi esaminati. Il test finale crea un elemento audio senza sorgente e invia un evento play sintetico per verificare il rilevatore. Non viene riprodotto alcun suono.

Il test non decodifica una sequenza multipart MJPEG reale, non registra l'uscita audio e non copre servizi esterni o stati non visitati. L'applicabilità finale resta da verificare in esercizio.


## Testo al 200% nella navigazione

Incremento 137 del 20 dicembre 2026. Difetto Q5-RESIZE-01, severità Minor. In Chrome a 1280 px il raddoppio del testo tagliava tre etichette nella navigazione della roadmap. La voce Governance e documentazione richiedeva 227 px su 194 disponibili. A 390 px anche le intestazioni del menu laterale imponevano una riga sola. Ora le parole lunghe possono andare a capo e le intestazioni mobili crescono con il testo.

[Confronto prima e dopo](evidence/BKL-050-NAV-RESIZE-2026-12-20.json). Il test `node .github/scripts/test-immersive-nav-resize.cjs` usa DSG_TEST_BASE_URL e DSG_ENGINE. Verifica le dimensioni calcolate prima e dopo il raddoppio delle etichette, con tolleranza di due pixel CSS per il contenuto dei riquadri. Controlla lo scorrimento orizzontale della pagina e, su mobile, apre il menu, risale dal sottomenu e chiude il pannello.

Nove combinazioni superate su Chrome, Firefox e WebKit a 320, 390 e 1280 px. Chromium in CI. Il test misura anche etichette dei pannelli laterali fuori vista. Il numero di elementi misurati non rappresenta il numero di voci visibili simultaneamente. Restano da verificare lo zoom nativo, le sovrapposizioni visive e il resto dei percorsi.


## Zoom nativo del browser

Incremento 138 del 20 dicembre 2026. [Risultati completi](evidence/BKL-050-NATIVE-ZOOM-2026-12-20.json) su Windows con Chrome for Testing 151.0.7922.34 in modalità headless. Viste esaminate: roadmap, Home, Stato, Allsky, Analytics e dashboard Analytics. Un profilo temporaneo con estensione senza permessi sui siti usa le API tabs.setZoom e tabs.getZoom. Le richieste esterne sono bloccate. Dopo ogni percorso il test ripristina lo zoom iniziale.

| Zoom | Larghezza utile da 1304 px CSS | Crescita minima del testo campionato | Pagine senza scorrimento orizzontale globale |
| --- | ---: | ---: | ---: |
| 200% | 652 px | 1,446 volte | 6/6 |
| 300% | 434 px | 2,169 volte | 6/6 |
| 400% | 326 px | 2,892 volte | 6/6 |

Per ogni vista si confrontano il primo titolo principale, un paragrafo, un titolo di secondo livello e un collegamento. Il rapporto usa la dimensione CSS calcolata per il testo moltiplicata per il rapporto tra pixel del dispositivo e pixel CSS. Il cambio di layout riduce alcuni caratteri. Ad esempio il titolo della roadmap al 200% cresce del 44,6% e al 300% supera il doppio. La misura stima la scala del testo e non la dimensione dei singoli glifi.

Il collegamento alla mappa riceve il focus ed è raggiungibile al centro del suo riquadro in 18 casi. Al 400% Invio apre la mappa da tutte e sei le pagine. Eseguire `node .github/scripts/test-bkl050-native-zoom.cjs` dopo la build, con Chromium completo di Playwright e DSG_TEST_BASE_URL impostato sul server locale. Restano aperti gli altri motori, gli stati interattivi non visitati, le sovrapposizioni e la verifica visiva manuale.


## Testata mobile con zoom nativo

Incremento 139 del 20 dicembre 2026. Difetto Q5-RESIZE-02, severità Minor. Al 400% con 326 px CSS disponibili, il nome Digital StarGate veniva troncato anche in assenza di scorrimento orizzontale globale. La misura sulla roadmap rilevava 152 px di contenuto in un riquadro di 102 px. La testata ora lascia andare a capo il nome, che occupa due righe in 122 px. Il confronto visivo delle schermate della Home conferma la correzione.

[Misure prima e dopo](evidence/BKL-050-HEADER-ZOOM-2026-12-20.json). Il test di zoom nativo verifica anche le dimensioni interne della testata con tolleranza di un pixel CSS, la separazione orizzontale dal nome e il punto centrale di logo, menu, tema e ricerca. Superate 18 combinazioni di pagina e zoom. Superato anche il test di reflow con spaziatura maggiorata. La prova riguarda il nome del sito a inizio pagina. Non valuta tutti i titoli contestuali durante lo scorrimento.


## Titoli contestuali dopo lo scorrimento

Incremento 140 del 20 dicembre 2026. Difetto Q5-RESIZE-03, severità Minor. Dopo lo scorrimento oltre il titolo principale, otto combinazioni su 18 mostravano un titolo abbreviato senza accesso diretto al testo completo dalla testata. Sulla Home al 400% erano disponibili 122 px per 392 px di testo.

Ora una sottolineatura puntinata segnala i titoli abbreviati. Premere Invio sul titolo oppure toccarlo per leggerlo per intero. Esc o Chiudi riportano al contenuto. A inizio pagina e quando il titolo entra nello spazio disponibile il comando scompare.

[Confronto e prove](evidence/BKL-050-CONTEXT-TITLE-2026-12-20.json). Su Chromium con zoom nativo al 200%, 300% e 400% il test ha confrontato il titolo completo, verificato le due aperture, la chiusura e il ritorno del focus negli otto casi. Nelle altre dieci combinazioni il pulsante resta nascosto. Controllo visivo delle schermate della Home al 400%. Sei prove aggiuntive con tocco emulato su Home e dashboard in Chrome, Firefox e WebKit, passando da 320 a 720 px e ritorno. Restano aperte le verifiche vocali e su dispositivi fisici.


## Chat di consultazione

Incremento 141 del 20 dicembre 2026. Q5-CHAT-01, severità Minor. Prima della correzione Chrome perdeva il focus dopo Invio. Il messaggio di avanzamento non aveva ruolo di stato e scrivere una nuova domanda riabilitava il pulsante durante la richiesta.

Il campo Domanda espone obbligatorietà e istruzioni. Il pulsante rimane focalizzabile durante l'attesa, segnala la temporanea indisponibilità e ignora ulteriori attivazioni. I messaggi di stato vengono aggiornati integralmente. La bozza resta modificabile.

[Esito e casi](evidence/BKL-050-CHAT-FEEDBACK-2026-12-20.json). Il test test-immersive-chat-feedback.cjs carica la pagina compilata con accesso e gateway simulati. Chrome, Firefox e WebKit hanno superato cinque scenari ciascuno. Chrome espone il messaggio in corso con ruolo status, live polite e atomic true nel proprio albero di accessibilità. Questa prova non conferma la lettura vocale. Non sono stati usati account, servizi IA o credenziali reali.


## Errori del caricamento fotografico

Incremento 142 del 20 dicembre 2026. Q5-FILE-01, severità Minor. Un workflow vuoto era segnalato come troppo grande dopo aver calcolato due impronte. Il messaggio generico non individuava il campo e il focus non raggiungeva il file da correggere.

Il modulo verifica insieme originale, anteprima e workflow prima del calcolo delle impronte. Segnala il primo errore nel campo corrispondente con aria-invalid e aria-describedby. Il messaggio indica la correzione senza riportare nomi di file privati. Il focus raggiunge il campo dopo la riattivazione del modulo. Cambiare il file rimuove la segnalazione e permette di ripetere la verifica conservando gli altri dati.

[Confronto e prove](evidence/BKL-050-PHOTO-ERRORS-2026-12-20.json). Il test test-immersive-photo-errors.cjs usa accesso e file sintetici. Chrome, Firefox e WebKit hanno respinto nove casi ciascuno, senza calcolare impronte o scrivere sul servizio. I tre valori limite sono stati accettati fino alla fase di calcolo. Le dimensioni al limite e superiori di un byte sono simulate mantenendo riferimenti ai file durante la prova. Il test separato test-photo-ingestion.cjs ha esercitato il flusso HTTP sintetico locale, inclusa la ripresa di un caricamento interrotto. Non sono stati trasferiti file reali al servizio pubblico.


## Provenienza delle foto

Incremento 143 del 20 dicembre 2026. Q5-FILE-02, severità Minor. Prima della correzione la mancanza di una sessione e gli errori nei dati storici erano segnalati senza associazione al campo. Con titolo composto da spazi o oggetto N/A la prova intercettava tre chiamate per il calcolo delle impronte prima di interrompere il trasferimento simulato.

Il modulo verifica i dati prima delle impronte. Indica il campo da correggere, suggerisce un esempio per il nome dell'oggetto e porta il focus alla prima casella di selezione quando manca una sessione. La segnalazione scompare correggendo il dato o passando a un'origine che non lo richiede. Le richieste già conservate mantengono i metadati originali.

[Confronto e prove](evidence/BKL-050-PHOTO-SOURCE-2026-12-20.json). Su Chrome, Firefox e WebKit il test test-immersive-photo-errors.cjs copre otto casi sui metadati e nove sui file per motore. Verificati focus, associazione del messaggio, conservazione della bozza, file selezionati e assenza di scritture esterne. Superato anche il flusso HTTP sintetico locale con ripresa da catalogo modificato. La prova non include un accesso reale o una lettura vocale.


## Revisione fotografica

Incremento 144 del 20 dicembre 2026. Q5-PHOTO-03. Prima della correzione il focus restava fuori dalla revisione. Il clic sul titolo del processo poteva cambiarne la selezione e la conferma dei diritti rimaneva valida dopo la selezione di un nuovo parametro.

Ora il titolo della revisione riceve il focus. La casella del processo e il comando per aprire i dettagli sono separati. Escludere il processo cancella la selezione dei suoi parametri. Cambiare i campi revoca la conferma precedente e richiede di verificare nuovamente i diritti per pubblicare. Il salvataggio privato resta disponibile senza conferma.

[Prove prima e dopo](evidence/BKL-050-PHOTO-REVIEW-2026-12-20.json). Il test test-immersive-photo-review.cjs usa archivio, credenziale e risposte simulate su Chrome, Firefox e WebKit. Verifica anche il blocco dei controlli durante la richiesta, la distinzione tra salvataggio privato e pubblicazione e la riapertura in sola lettura. Il ritiro simulato di una pubblicazione aperta chiude la revisione e svuota il riepilogo nei tre motori. Il test HTTP locale copre anche il ritiro. Nessun contenuto reale pubblicato. Restano aperti il collaudo con identità reale e la verifica assistiva.


## Conflitto di revisione fotografica

BKL-050, incremento 145 del 20 dicembre 2026. Il focus passa al messaggio che indica di riaprire il caricamento. La riapertura richiede una nuova conferma dei diritti per pubblicare. Verificati nove casi su Chrome, Firefox e WebKit. Resta la prova con tecnologia assistiva. [Prove sintetiche](evidence/BKL-050-PHOTO-CONFLICT-2026-12-20.json).


## Accesso negato al modulo fotografico

BKL-050, incremento 146 del 20 dicembre 2026. Su Chrome, Firefox e WebKit il focus raggiunge il messaggio di accesso negato. Il nuovo accesso ripristina il modulo e richiede una nuova conferma per pubblicare. Resta la prova con provider reale e tecnologia assistiva. [Prove sintetiche](evidence/BKL-050-PHOTO-SESSION-2026-12-20.json).


## Scadenza della sessione fotografica

BKL-050, incremento 147 del 20 dicembre 2026. Avviso di stato negli ultimi due minuti. In Chrome, Firefox e WebKit il rinnovo simulato prima della scadenza conserva il titolo oltre il termine originale. Verificare ancora provider reale, tecnologie assistive e rinnovo durante operazioni lunghe. Nessuna attestazione di conformità al criterio 2.2.1. [Prove sintetiche](evidence/BKL-050-PHOTO-EXPIRY-2026-12-20.json).


## Rinnovo durante il trasferimento

BKL-050, incremento 148 del 20 dicembre 2026. Il messaggio di stato segnala che il nuovo accesso attende la fine della richiesta. Su Chrome, Firefox e WebKit il salvataggio privato simulato conserva il messaggio di esito dopo il rinnovo. Verifica assistiva e provider reale aperti. [Prove sintetiche](evidence/BKL-050-PHOTO-TRANSFER-2026-12-20.json).


## Associazioni delle celle dei prototipi PDF

Criterio 1.3.1. [Verifica strutturale](BKL-050-PDF-ASSESSMENT-2026-12-17.md#associazioni-delle-celle-dei-prototipi-pdf) superata sui prototipi locali. Per la prova con lettore di schermo attraversare una riga e una colonna, verificare gli annunci al cambio di pagina e confrontare con la tabella HTML. Q5-PDF-01 rimane aperta.


## Tabelle HTML con Windows UI Automation

Incremento 155 del 21 dicembre 2026. Criterio 1.3.1. Su Windows con pywin32, Windows PowerShell, Chrome e Playwright, eseguire `python .github/scripts/test-bkl050-windows-tables.py`. Il programma crea un desktop temporaneo separato, lancia Chrome con accessibilità attiva e apre le 31 alternative HTML su Pages. Consente richieste GET al portale. Contrassegna il titolo della finestra di prova con un identificatore casuale e apre con Invio i dettagli dei profili.

GridPattern individua le celle. Per ogni dato, TableItemPattern deve restituire un solo oggetto di riga e uno di colonna corrispondenti alle posizioni dichiarate dalla tabella. Verificati anche i nomi delle intestazioni e il valore rispetto al testo visualizzato, normalizzando spazi e Unicode NFC. La prima prova ipotizzava la prima colonna come intestazione e falliva sulla tabella Azioni proposte. La versione finale legge la posizione di th con scope row, nella seconda colonna per quella tabella.

[Esiti per documento](evidence/BKL-050-WINDOWS-TABLES-2026-12-21.json). Controllate 64 tabelle e 12.017 celle dati. Il numero di celle coincide per documento con quello dei prototipi, che suddividono le tabelle dei profili per la stampa. La verifica riguarda l'interfaccia di accessibilità esposta da Chrome su Windows. Rimangono da provare navigazione e annunci con lettore di schermo.


## Intestazioni di riga su Windows

Firefox su Windows non esponeva entrambe le intestazioni per la prima priorità in Azioni proposte di audit-v11. Difetto localizzato di associazione (WCAG 1.3.1, severità media). L'azione nella seconda colonna identifica la riga. I riferimenti espliciti headers collegano ciascuna delle 16 celle dati alla colonna e all'azione corretta. Testo e ordine invariati.

Dalla radice del checkout Windows con Playwright e browser installati, impostare DSG_BROWSER_CHANNEL a chrome, msedge o firefox ed eseguire python .github/scripts/test-bkl050-windows-tables.py. Per la prova prima della pubblicazione impostare DSG_UIA_SITE al percorso assoluto della build MkDocs Pages. Sono locali i documenti HTML, mentre le risorse provengono dal portale.

[Confronto per documento](evidence/BKL-050-WINDOWS-BROWSERS-2026-12-21.json). Su desktop isolati i tre browser espongono gli stessi valori e le stesse intestazioni per 12.017 celle in 64 tabelle. Restano da verificare gli annunci con lettore di schermo.


## Priorità e classifica su Windows

Firefox su Windows non esponeva entrambe le intestazioni per la prima cella di Proposte per approvazione e Ore di integrazione per target (WCAG 1.3.1, severità media). Il generatore collega 16 celle alle azioni e 15 ai target. Rimuovendo solo gli attributi aggiunti si ritrova il markup originale delle 14 tabelle. La regressione test-bkl050-lte-archive.py verifica riferimenti e unicità nel sito generato.

[Risultati per browser](evidence/BKL-050-WINDOWS-RECORDS-2026-12-21.json). Ripetere la prova Windows precedente con DSG_UIA_SCOPE impostato prima a router e poi a dashboard. Il test della dashboard apre da tastiera i due pannelli con tabelle. Dopo aver azionato anche i dettagli estranei, una prima osservazione ha restituito solo due griglie su tre. Il pannello dei target risultava chiuso e la tabella invisibile. Riaprendolo da tastiera si ritrovano tre griglie e la stessa impronta per le 144 celle. Resta da isolare la causa della chiusura. I tre browser concordano su 156 celle dell'audit e 144 della dashboard nel percorso verificato. Restano da provare gli annunci vocali.


## Focus dei pannelli tabellari

Chiarimento della prova precedente. In Firefox lo script tentava di attivare Appendici quando il comando era nascosto. Il focus rimaneva su Valori completi dei target e Invio lo attivava di nuovo. La [traccia degli eventi](evidence/BKL-050-TABLE-DISCLOSURES-2026-12-21.json) conferma due clic sullo stesso comando. Difetto dello strumento di verifica, severità media. Nessuna modifica al comportamento del portale.

Eseguire node .github/scripts/test-bkl050-disclosures.cjs con DSG_ENGINE impostato a firefox, webkit o chromium (DSG_BROWSER_CHANNEL=chrome per Chrome). La funzione condivisa dai quattro test apre solo i pannelli con tabelle. Controlla il focus prima di Invio e lo stato dopo. La regressione esercita anche i casi annidato, già aperto e nascosto. Per ciascun browser 21 aperture su 33 pagine, 78 tabelle visibili, zero riattivazioni al secondo passaggio. Su Firefox Windows le 300 celle mantengono le stesse impronte della prova precedente. Questi risultati non coprono la lettura vocale.


## Intestazioni dei target dopo aggiornamento

[Controllo della dashboard](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#intestazioni-dei-target-dopo-aggiornamento) con sei nuovi casi negativi. In WebKit l'avviso ResizeObserver si riproduceva anche senza lo script della dashboard. La regola CSS a specificità zero nasconde il menu desktop privo di stili fino al caricamento della griglia. Il menu Material rimane disponibile durante l'attesa.

Eseguire node .github/scripts/test-bkl050-navigation-load.cjs con DSG_TEST_BASE_URL sulla build locale 127.0.0.1 e DSG_ENGINE impostato a chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Nove prove riuscite a 390, 1157 e 1440 pixel. Il test ritarda la risposta CSS, verifica la geometria del menu originale, poi controlla la modalità compatta o desktop, gli errori e la larghezza della pagina. Copertura limitata alla dashboard. Q10 aperta.


## Focus della ricerca durante il caricamento

Con gli stili della navigazione ritardati il focus sul pulsante Cerca passava al corpo della pagina in Chrome, Firefox e WebKit a 970, 1157 e 1440 pixel. A 390 pixel restava sul pulsante. Difetto di severità media relativo alla sequenza del focus (WCAG 2.4.3).

Quando il foglio di stile nasconde il pulsante attivo, il focus passa al campo di ricerca a 970 pixel e al pulsante desktop a 1157 e 1440 pixel. Se il caricamento fallisce, Invio ed Esc restano operativi sul comando originale. Se il focus si trova nel filtro delle sessioni, resta nel filtro.

[Traccia e risultati](evidence/BKL-050-SEARCH-FOCUS-LOAD-2026-12-21.json). Ripetere test-bkl050-navigation-load.cjs e test-bkl050-search-return.cjs sulla build locale con DSG_TEST_BASE_URL su 127.0.0.1. Tre scenari per quattro larghezze su tre browser, 36 prove riuscite. Superati anche i controlli di ridimensionamento, tocco simulato e tastiera sulla home. Restano le prove con dispositivi fisici e lettore di schermo.


## Focus della ricerca durante il ridimensionamento

A pagina caricata, cambiando larghezza con Cerca attivo e ricerca chiusa, il focus passava al corpo della dashboard in 12 prove su 12. Difetto di severità media relativo alla sequenza del focus (WCAG 2.4.3). Il nuovo controllo trasferisce il focus dal pulsante nascosto a quello visibile. A 970 pixel si usa la regione di ricerca con indicatore di 3 pixel, senza aggiungere una tappa alla sequenza Tab. Tab porta al campo e apre la ricerca. Il caricamento tardivo degli stili resta coperto dalla prova precedente.

[Tracce e regressioni](evidence/BKL-050-SEARCH-FOCUS-RESIZE-2026-12-21.json). Sulla dashboard verificati quattro passaggi in Chrome, Firefox e WebKit, con altre due ripetizioni in Chrome. Sulla home test-bkl050-search-return.cjs controlla nove passaggi consecutivi per browser e l'accesso al campo. Ripetuti anche i 36 casi di test-bkl050-navigation-load.cjs. Build locale con DSG_TEST_BASE_URL su 127.0.0.1 e DSG_ENGINE impostato a chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Le dimensioni simulate non attestano la rotazione su dispositivi fisici.


## Tabelle UPS e celle vuote

Il 21 dicembre Windows UI Automation ha restituito le intestazioni di riga e colonna e il valore delle 107 celle nelle nove tabelle delle due trascrizioni. Per le 60 celle vuote del verbale il valore resta vuoto e le due intestazioni identificano cosa registrare. Una copia locale senza intestazione Ora ha provocato il rifiuto della prima cella dati della tabella su Chrome.

In precedenza il tema convertiva Hz in HZ e AllSky in ALLSKY. La regola limitata alle tabelle delle due trascrizioni conserva la grafia originale. [Confronto](evidence/BKL-050-UPS-UIA-2026-12-21.json) fra Pages prima della modifica e build locale con il nuovo CSS. Le impronte successive coincidono con quelle calcolate indipendentemente da lxml sul testo HTML in forma NFC con spazi normalizzati. Tre browser su Windows, Chrome, Edge e Firefox. La prova verifica il canale di accessibilità, senza ascoltare un lettore di schermo.

Per ripetere su desktop isolato impostare DSG_UIA_SCOPE=power e DSG_BROWSER_CHANNEL a turno su chrome, msedge e firefox. Eseguire python .github/scripts/test-bkl050-windows-tables.py con pywin32 e Playwright disponibili. Per Pages lasciare DSG_UIA_SITE non impostato. Per la prova locale indicare la radice della build, che sostituisce HTML ed extra.css mentre gli altri asset restano quelli di Pages. Il controllo storico alternatives resta separato.


## Tabelle UPS dopo la revisione 3 SMS

Il 22 dicembre il controllo Windows UI Automation in ambiente isolato sulle pagine pubblicate ha verificato su Chrome, Edge e Firefox le associazioni tra intestazioni e celle per nove tabelle. Delle 113 celle dati, 48 sono nel documento SMS e 65 nel collaudo. Le impronte coincidono fra i tre browser per ciascuna pagina. Ripetere il protocollo power descritto sopra. [Risultati per browser](evidence/BKL-050-UPS-REV3-2026-12-22.json). La verifica riguarda la struttura esposta da Windows. La lettura vocale rimane da verificare.


## Intestazioni delle tabelle incidenti

Il 22 dicembre Chrome a 320 pixel con e senza JavaScript mostrava quattro tabelle senza intestazioni di riga nel registro incidenti e nella scheda EAGLE3. La build riconosce le colonne esaminate e assegna un nome a ogni tabella. Nel registro la seconda colonna identifica la riga. I riferimenti espliciti associano anche la data al nome dell'incidente. Nella scheda ogni riga usa la prima colonna come intestazione. Le etichette mantengono la grafia originale. Nessuna modifica delle istruzioni operative.

Su desktop Windows isolato Chrome, Edge e Firefox hanno verificato 33 celle dati per browser, tre nel registro e 30 nella scheda. Le impronte coincidono. Usare test-bkl050-windows-tables.py con DSG_UIA_SCOPE impostato su incidents ed eagle, DSG_UIA_SITE sulla build locale e DSG_BROWSER_CHANNEL su chrome, msedge e firefox. Gli altri asset provengono da Pages. [Evidenza](evidence/BKL-050-INCIDENT-TABLES-2026-12-22.json). La prova verifica le associazioni esposte dal sistema, senza lettura vocale.

## Inventario dei riferimenti multimediali del 23 dicembre

La build strict locale comprende 1.116 pagine HTML e 128 script. La pagina DECam MGC rimanda a una dimostrazione PixInsight su YouTube tramite un solo collegamento esterno. Il portale non incorpora il lettore. Il controllo test-bkl050-media.py registra la destinazione esatta solo sulla pagina esaminata. Segnala duplicati, cambi di pagina o destinazione e contenuti incorporati. Nessuna valutazione di sottotitoli o accessibilità del sito terzo. [Inventario](evidence/BKL-050-MEDIA-2026-12-23.json).


## Pausa del catalogo e focus

Il 23 dicembre su Chrome a 390 pixel un errore HTTP 503 ricevuto dopo la pausa eliminava le schede. Ora il catalogo conserva il collegamento selezionato e il messaggio sui dati potenzialmente obsoleti. Se la lettura parte dal pulsante Aggiorna catalogo, un errore svuota invece le schede e lascia il focus sul pulsante.

Per verificare i criteri 2.2.2 e 2.4.3 trattenere la risposta automatica, sospendere con la barra spaziatrice e spostare il focus su una scheda. Restituire prima un 503 e in una seconda prova byte UTF-8 invalidi. Verificare che il nodo selezionato resti collegato e attivo. Ripetere dopo una ripresa immediata, prima della risposta tardiva. [Prove automatiche](evidence/BKL-050-CATALOG-PAUSE-2026-12-23.json). Rimane necessaria la verifica con tecnologie assistive.


## Focus al ritorno delle previsioni F9

Il 23 dicembre Chrome perdeva il focus al ritorno di una previsione valida. Per la verifica di 2.4.3, portare il focus sul filtro dello stato e simulare la scadenza. Il titolo di indisponibilità riceve il focus. Al ritorno dei dati il nuovo titolo deve essere visibile e mantenere il focus senza introdurre una tappa di tabulazione. Ripetere durante un aggiornamento valido, poi spostarsi sul pulsante di pausa prima della risposta. Il pulsante deve conservare il focus.

La pausa continua a consentire la rimozione delle previsioni scadute e l'invalidazione da parte di una richiesta in corso. [Prove automatiche](evidence/BKL-050-PLANNER-FOCUS-2026-12-23.json). Resta da verificare la lettura con tecnologie assistive.


## Menu mobile da tastiera

Il comando originale era escluso dalla sequenza Tab. Dopo apertura con il puntatore, Esc lasciava aperti sia la sezione sia il menu. Con JavaScript attivo, Tab raggiunge Menu di navigazione. Invio o Spazio aprono la sezione e spostano il focus sul comando di ritorno. Tab e Maiusc+Tab restano nel livello visibile. Esc risale di un livello e alla chiusura riporta il focus sul comando iniziale. Il cambio di layout ripristina le etichette desktop.

Controlli mirati per WCAG 2.1.1, 2.1.2, 2.4.3, 2.4.11 e 4.1.2. Resta da confermare la resa con lettore di schermo e dispositivo fisico. Senza script resta il comportamento originale di Material. [Risultati](evidence/BKL-050-MENU-KEYBOARD-2026-12-23.json).


## Focus del menu al cambio di layout

Con il menu aperto a 390 pixel, passando a 1440 e tornando a 390, il focus finiva sul corpo della pagina e il menu restava selezionato. Il passaggio al desktop ora chiude il pannello. Se il comando scompare, il focus passa al collegamento visibile alla home. Il controllo al centro del link distingue il logo visibile da quello nascosto che conserva le dimensioni. Prova mirata per ordine e visibilità del focus. Resta la verifica con tecnologie assistive. [Risultati](evidence/BKL-050-MENU-RESIZE-2026-12-23.json).


## Ritorno del focus nel menu su schermi bassi

Su Roadmap a 320 per 256 pixel CSS, aprire il menu con Invio e premere Esc da Governance. Prima della correzione il pulsante riceveva il focus ma rimaneva interamente fuori schermo, fra 295 e 338 pixel dall'alto in Chrome, Firefox e WebKit. Difetto Major di visibilità del focus, pertinente ai criteri 2.4.7 e 2.4.11. Il 24 dicembre 2026 la correzione scorre la sola lista interna quando il pulsante rischia di restare tagliato. Il rettangolo torna fra 172 e 215 pixel in tutti e tre i browser.

Il test controlla il focus effettivo, il centro raggiungibile, i bordi verticali nella lista e la posizione verticale invariata del documento. Verifica anche riapertura con Spazio, Tab e Maiusc+Tab, chiusura e passaggio a desktop. Superate 27 combinazioni locali su Roadmap, Analytics e Stato a 320 per 256, 844 per 390 e 390 per 844 pixel. La build strict conferma le coordinate corrette. Le verifiche automatiche non coprono lettori di schermo o dispositivi fisici.

Usare `node .github/scripts/test-bkl050-mobile-branches.cjs` con `DSG_TEST_BASE_URL` alla radice della build con barra finale. Per provare Chrome installato, Firefox e WebKit impostare `DSG_BROWSER_CHANNEL=chrome` e lasciare `DSG_ENGINE` vuota. La CI del portale esegue le nove combinazioni Chromium con `DSG_ENGINE=chromium` e browser Playwright.

[Evidenze](evidence/BKL-050-DRAWER-RETURN-2026-12-24.json)


## Passaggio dal puntatore alla tastiera

Il 24 dicembre 2026 su Appendici, a 320 per 256 pixel CSS, il clic di apertura lasciava il focus sul pulsante coperto dal menu. Attivando da script il comando Indietro dopo averlo focalizzato, il focus passava al corpo della pagina. Riprodotto in Chrome, Firefox e WebKit. Difetto di navigazione mista di severità Minor. Con Tab si poteva recuperare il livello attivo.

La correzione gestisce il focus al cambio di stato del menu e dei suoi livelli. Mantiene i controlli nativi e la gestione separata della ricerca. Il pulsante Indietro del livello attivo riceve il focus in apertura. In uscita lo riceve il comando che ha aperto il livello.

Eseguire `node .github/scripts/test-bkl050-mobile-branches.cjs` con `DSG_TEST_BASE_URL` alla radice della build con barra finale, `DSG_BROWSER_CHANNEL=chrome` e `DSG_ENGINE` vuota. Su Assessment tecnici, Appendici e Archivio LTE il test aumenta la spaziatura del testo e scorre la pagina prima di alternare clic, Invio ed Esc. Verifica otto passaggi per caso, incluso il ritorno al pulsante iniziale. Il controllo richiede che il centro del controllo attivo sia raggiungibile e che lo scorrimento verticale del documento rimanga invariato.

Superate nove combinazioni miste e 27 da tastiera sulla build locale. La CI Chromium copre tre casi misti e nove da tastiera. Restano separate le prove fisiche e con lettore di schermo.

[Evidenze](evidence/BKL-050-DRAWER-MIXED-2026-12-24.json)


## Testo e collegamenti delle copie UPS

PR #1104 integrata e verificata su Pages. Q5 e Q8. Confrontati testo e destinazioni dei link delle 11 pagine dei prototipi UPS con le trascrizioni HTML. Originali invariati. Q5-PDF-01 e Q10 aperti. [Metodo e risultati](BKL-050-PDF-ASSESSMENT-2026-12-17.md#testo-e-collegamenti-delle-copie-ups)


## Avvisi RAW nei prototipi di sessione

PR #1106 integrata e verificata su Pages. Q3, Q5 e Q8. Rigenerati in laboratorio 27 report con i tre avvisi RAW di luglio. Confronto con HTML pubblico e tastiera Firefox superati. Originali invariati, Q3-RAW-01 e Q5-PDF-01 aperti. [Metodo e risultati](BKL-050-PDF-ASSESSMENT-2026-12-17.md#avvisi-raw-nei-prototipi-di-sessione)


## Geometria delle tabelle LTE e lotto di revisione

PR #1108 integrata e verificata su Pages. Q5 e Q8. Controllate 12.474 celle dei profili LTE e 60 collegamenti nelle quattro copie di laboratorio. Verifica automatica PDF/UA-1 positiva sui 33 prototipi. Originali invariati, Q5-PDF-01 e Q10 aperti. [Metodo e risultati](BKL-050-PDF-ASSESSMENT-2026-12-17.md#geometria-delle-tabelle-lte-e-lotto-di-revisione)


## Testo dei prototipi nei lettori PDF

Con Chrome, Playwright, Firefox e pypdf eseguire node .github/scripts/test-bkl050-reader-text.cjs DIRECTORY sulle 33 copie numerate in una directory esterna al checkout. Confrontare prima le impronte del lotto con il manifesto r2. Il test richiede le etichette italiane delle pagine Chrome e fallisce anche in presenza di caratteri di controllo inattesi nei due trattini. Verificare poi manualmente spazi, pronuncia, sequenza di lettura e associazione fra celle e intestazioni. [Risultati e limiti](BKL-050-PDF-ASSESSMENT-2026-12-17.md#testo-dei-prototipi-nei-lettori-pdf).


## Mappa BTS di Manciano, 24 dicembre 2026

Q5-BTS-01, Major in verifica. Senza risorse esterne la mappa originale non esponeva titoli o collegamenti. Con Leaflet attivo i nomi dei pulsanti erano glifi. Il tasto Esc lasciava aperta la finestra nella prima prova. La build ora presenta i dati del CSV in un elenco espandibile, assegna ai marcatori il nome della rispettiva etichetta e gestisce Spazio ed Esc. La legenda precede la mappa e non copre i controlli. I file geografici originali restano invariati.

Con DSG_TEST_BASE_URL impostato alla radice del sito compilato, eseguire node .github/scripts/test-bkl050-bts-map.cjs con Playwright, Chrome, Firefox e WebKit. Sei casi a 320 pixel con richieste esterne bloccate, con e senza JavaScript, senza scorrimento orizzontale. Confrontati con il CSV i 19 nomi e 133 valori con relative etichette. Aggiungere --online per la prova Chrome con servizi esterni. Verificati 19 tracciati e 20 pulsanti, ciascuno aperto con Invio e Spazio e richiuso con Esc.

Restano da verificare la lettura delle schede con tecnologia assistiva, il percorso completo di tabulazione e dispositivi fisici. Le prove automatiche non attestano conformita WCAG complessiva. Evidenza in evidence/BKL-050-BTS-MAP-2026-12-24.json.


## Tabulazione BTS del 24 dicembre 2026

Q5-BTS-01. Su Pages dopo la PR #1131 i 19 tracciati SVG ricevevano il focus senza nome. In Chrome altri simboli o controlli coprivano il centro di sette marcatori a 320 pixel e di sei a 1280 pixel in ciascuna direzione. Il controllo del centro misura la sovrapposizione e non dimostra occultamento totale. La proiezione assegna ai tracciati i nomi delle direttrici dai tooltip, evidenzia il tracciato selezionato e tiene il marcatore attivo in primo piano e lontano dai comandi.

Sul file generato in locale, test-bkl050-bts-map.cjs --online verifica 47 passaggi con Tab e altrettanti con Maiusc+Tab a ciascuna larghezza, con elenco chiuso e zoom iniziale. Sequenze inverse coincidenti, 19 tracciati nominati e centro visibile in tutti gli 80 passaggi sui marcatori. Ripetuti anche i 40 cicli sui popup. Prova automatica in Chrome. Restano lettore di schermo, dispositivi fisici e verifica manuale del contrasto del focus sulle diverse cartografie. Evidenza in evidence/BKL-050-BTS-FOCUS-2026-12-24.json.


## Verifica delle tabelle PDF r4 del 27 dicembre 2026

Usare la cartella PDF del lotto r2 verificato e una nuova destinazione esterna al checkout. Dalla radice del repository con pypdf 7.2.0, Playwright e Firefox 153 eseguire le prove seguenti sostituendo R2 e R4 con i percorsi locali.

~~~text
python .github/scripts/build-bkl050-pdf-lab-r4.py R2 R4
verapdf --flavour ua1 --format xml R4
node .github/scripts/test-bkl050-pdf-lab-r4.cjs R4
~~~

Il generatore accetta solo i 33 input con le impronte r2. La prova verifica le impronte r4, cinque zoom del documento UPS e i ruoli per ciascun PDF in Firefox. Il foglio tabelle.csv del lotto r4 contiene un campione per tabella da leggere con tecnologia assistiva. Registrare le intestazioni annunciate, controllare il cambio pagina nei profili LTE e verificare separatamente i fornitori Octo24 e Ollo Store senza aprire collegamenti. Conservare il confronto HTML in Chrome.


## Verifica SMS r5 del 30 dicembre 2026

Per la revisione 3.2 usare il lotto r5 indicato nella [valutazione PDF](BKL-050-PDF-ASSESSMENT-2026-12-17.md). Mantenere separati i risultati r4. Confrontare in particolare le pagine 1 e 5 della trascrizione con HTML e fonte tecnica. Ripetere i controlli sui fornitori della pagina 2, sulle intestazioni delle sei tabelle e sull'ordine di lettura con tecnologie assistive. Registrare lettore, versione, esito e pagina nelle schede del lotto. Le copie di laboratorio sono escluse dall'uso operativo.


## Controllo dei lettori r5 del 30 dicembre 2026

Con Chrome e Firefox Playwright, Python e pypdf, eseguire node .github/scripts/test-bkl050-reader-text.cjs ../r5 --r5 dalla radice del checkout. Usare l'archivio verificato e le alternative pubblicate. L'opzione --r5 controlla le impronte del lotto prima di aprire i documenti. Le varianti r4 e r5 scambiate sono state rifiutate. Ripetere node .github/scripts/test-bkl050-pdf-lab-r4.cjs ../r5 --r5 per i collegamenti ai fornitori.

In Chrome usare l'articolo HTML per la navigazione tabellare. Per ciascun campione registrare separatamente il risultato del lettore di schermo nel PDF e nella pagina HTML. Non dedurre la pronuncia o la conformità WCAG dalla corrispondenza dei caratteri.


## Navigazione ai riferimenti alternativi, 31 dicembre 2026

**Q5-ANCHOR-01.** Nella versione della PR #1366 il testo di [Fonti alternative](BKL-050-SEO-ASSESSMENT-2026-12-17.md#fonti-alternative) iniziava a circa 72 px dal bordo superiore a 390 per 844 pixel. La barra fissa terminava a 75 px. Il punto a due pixel dal bordo alto del testo ricadeva sulla barra in Chrome, Firefox e WebKit. Con la configurazione predefinita di WebKit per Windows, Tab saltava i riferimenti e tornava a inizio pagina.

Il margine di scorrimento per le intestazioni da h2 a h6 con identificatore tiene conto della barra. Il collegamento dal piano e quelli nella sezione esplicitano tabindex zero senza introdurre valori positivi. Sullo stesso campione mobile il testo inizia ora a circa 144 px. La modifica non forza il focus tramite JavaScript.

Eseguire node .github/scripts/test-bkl050-skip.cjs con DSG_TEST_BASE_URL alla radice della build Pages, DSG_ENGINE per ciascun motore e DSG_BROWSER_CHANNEL impostato a chrome per Chromium. A 390 e 1440 pixel di larghezza la prova porta il focus sul collegamento nel piano operativo, preme Invio, verifica la posizione del titolo e segue i collegamenti con Tab senza aprire siti esterni. Per ogni fonte controlla che almeno un rettangolo del collegamento sia visibile al centro. Sei combinazioni superate con movimento ridotto. La prova non copre tutti i frammenti del portale, l'ascolto assistito o Safari su dispositivi fisici.
