# BKL-050 Q5 — matrice dei criteri WCAG 2.2 A/AA

Riferimento normativo: [WCAG 2.2, W3C Recommendation](https://www.w3.org/TR/2024/REC-WCAG22-20241212/). Stato della preparazione al 17 dicembre 2026. La matrice mappa individualmente i 55 criteri A/AA, con descrizioni operative sintetiche. Tutti restano aperti a livello portale fino a verifica completa di applicabilità, pagine, stati e percorsi. Evidenze campionate nel [protocollo](BKL-050-WCAG-PROTOCOL-2026-12-17.md) e nel [report PDF](BKL-050-PDF-ASSESSMENT-2026-12-17.md).

| Criterio | Livello | Prova e ambito | Stato preparatorio |
|---|---|---|---|
| 1.1.1 | A | Alternative testuali in immagini, grafici, canvas e documenti | Parziale: presenza alt, semantica da verificare |
| 1.2.1 | A | Alternative per audio/video preregistrati senza traccia corrispondente | Nessun preregistrato rilevato. [Inventario offline](BKL-050-WCAG-PROTOCOL-2026-12-17.md#inventario-dei-media), [prove simulate](BKL-050-WCAG-PROTOCOL-2026-12-17.md#prove-browser-dei-media), servizi reali da verificare |
| 1.2.2 | A | Sottotitoli video preregistrati | Nessun preregistrato rilevato. [Inventario offline](BKL-050-WCAG-PROTOCOL-2026-12-17.md#inventario-dei-media), [prove simulate](BKL-050-WCAG-PROTOCOL-2026-12-17.md#prove-browser-dei-media), servizi reali da verificare |
| 1.2.3 | A | Alternativa o descrizione audio dei video preregistrati | Nessun preregistrato rilevato. [Inventario offline](BKL-050-WCAG-PROTOCOL-2026-12-17.md#inventario-dei-media), [prove simulate](BKL-050-WCAG-PROTOCOL-2026-12-17.md#prove-browser-dei-media), servizi reali da verificare |
| 1.2.4 | AA | Sottotitoli di media sincroni in diretta | TVCC MJPEG senza audio nel contratto del relay. [Inventario offline](BKL-050-WCAG-PROTOCOL-2026-12-17.md#inventario-dei-media), [prove simulate](BKL-050-WCAG-PROTOCOL-2026-12-17.md#prove-browser-dei-media), servizi reali da verificare |
| 1.2.5 | AA | Descrizione audio dei video preregistrati | Nessun preregistrato rilevato. [Inventario offline](BKL-050-WCAG-PROTOCOL-2026-12-17.md#inventario-dei-media), [prove simulate](BKL-050-WCAG-PROTOCOL-2026-12-17.md#prove-browser-dei-media), servizi reali da verificare |
| 1.3.1 | A | Relazioni semantiche di heading, tabelle, moduli e grafici | Parziale: Q5-NAV-03, una sola area principale nei 12 casi, struttura PDF pubblici aperta |
| 1.3.2 | A | Ordine significativo in DOM e PDF | Manuale e screen reader aperti |
| 1.3.3 | A | Istruzioni comprensibili senza riferimenti sensoriali esclusivi | Manuale aperto |
| 1.3.4 | AA | Uso portrait e landscape | Parziale: profili tablet e iPad emulati |
| 1.3.5 | AA | Identificazione dello scopo dei campi dati personali | Form e applicabilità da verificare |
| 1.4.1 | A | Stato e significato indipendenti dal colore | Parziale, cinque link sottolineati. Verifica manuale su stato, grafici e planner |
| 1.4.2 | A | Controllo dell'audio automatico | Nessun avvio audio rilevato. [Inventario offline](BKL-050-WCAG-PROTOCOL-2026-12-17.md#inventario-dei-media), [prove simulate](BKL-050-WCAG-PROTOCOL-2026-12-17.md#prove-browser-dei-media), servizi reali da verificare |
| 1.4.3 | AA | Contrasto testo/sfondo nei temi e stati | Parziale, Q5-COLOR-02 e 03 su 16 combinazioni, 236 testi recuperati, gradienti da verificare manualmente |
| 1.4.4 | AA | Ridimensionamento del testo al 200% | Parziale. [Menu della roadmap](BKL-050-WCAG-PROTOCOL-2026-12-17.md#testo-al-200-nella-navigazione), nove prove sintetiche. [Zoom nativo Chromium](BKL-050-WCAG-PROTOCOL-2026-12-17.md#zoom-nativo-del-browser) su sei pagine. [Testata mobile](BKL-050-WCAG-PROTOCOL-2026-12-17.md#testata-mobile-con-zoom-nativo) corretta. Altri motori e percorsi aperti |
| 1.4.5 | AA | Testo sostituibile rispetto a immagini di testo | Manuale immagini, grafici e brand |
| 1.4.10 | AA | Reflow a 320 CSS px | Parziale: 8 casi iniziali PASS, matrice estesa |
| 1.4.11 | AA | Contrasto elementi non testuali e stati | Manuale aperto |
| 1.4.12 | AA | Spaziatura testo personalizzata | Parziale: overflow 8/16, retest 16/16 senza overflow; verifica manuale aperta |
| 1.4.13 | AA | Contenuto su hover/focus gestibile | Da verificare |
| 2.1.1 | A | Operabilità completa con tastiera | Parziale: tema ed Esplora, test tastiera PASS |
| 2.1.2 | A | Nessuna trappola tastiera | Esplora: Escape e chiusura PASS, altri percorsi aperti |
| 2.1.4 | A | Scorciatoie carattere singolo gestibili | Parziale Q5-KEY-01. Sette tasti disattivabili su tre motori, prova assistiva aperta |
| 2.2.1 | A | Limiti temporali regolabili quando applicabili | [Avviso e rinnovo fotografico](BKL-050-WCAG-PROTOCOL-2026-12-17.md#scadenza-della-sessione-fotografica) simulati. [Rinnovo durante il trasferimento](BKL-050-WCAG-PROTOCOL-2026-12-17.md#rinnovo-durante-il-trasferimento) simulato. Provider, tempi reali e altri flussi da qualificare |
| 2.2.2 | A | Pausa o arresto contenuti animati e autoaggiornati | Parziale Q5-REF-01/02/03/04/05/06/07/08/09, pausa verificata su confronto, catalogo, qualità scientifica, Planner, dashboard esecutiva, dettaglio sessione, Mission Control, home e telemetria della pagina Stato, altri flussi live e animazioni aperti |
| 2.3.1 | A | Assenza di lampeggi a rischio | Inventario animazioni/media |
| 2.4.1 | A | Salto dei blocchi ripetitivi | Parziale Q5-NAV-02, salto su sei percorsi, screen reader aperto |
| 2.4.2 | A | Titoli di pagina descrittivi | Parziale: presenza titoli su crawl |
| 2.4.3 | A | Ordine del focus coerente | Esplora e salto iniziale verificati, rimossa acquisizione automatica del focus nella ricerca, altri percorsi aperti |
| 2.4.4 | A | Scopo dei link dal testo o contesto | Parziale: axe link-in-text-block, manuale aperto |
| 2.4.5 | AA | Più modalità per trovare pagine | Menu, ricerca, mappa: task da verificare |
| 2.4.6 | AA | Heading e label descrittivi | Parziale: axe, manuale aperto |
| 2.4.7 | AA | Focus visibile | Parziale. Verificati pulsante tema e [titoli contestuali](BKL-050-WCAG-PROTOCOL-2026-12-17.md#titoli-contestuali-dopo-lo-scorrimento) |
| 2.4.11 | AA | Focus non occultato da contenuto autore | Parziale Q5-NAV-04, Esplora e 1.232 passaggi nel contenuto verificati, prova manuale aperta |
| 2.5.1 | A | Alternativa a gesti complessi | Canvas, mappe e gallery da verificare |
| 2.5.2 | A | Annullabilità delle azioni puntatore | Controlli interattivi e touch da verificare |
| 2.5.3 | A | Nome accessibile coerente con label visibile | Parziale: correzione tema e retest axe |
| 2.5.4 | A | Alternativa a movimento dispositivo | Inventario e applicabilità aperti |
| 2.5.7 | AA | Alternativa a trascinamento | Mappe e controlli da verificare |
| 2.5.8 | AA | Dimensione e separazione target | Parziale Q5-PTR-01 e 02, alternative SQM e link in linea qualificati nel campione, prove fisiche aperte |
| 3.1.1 | A | Lingua principale dichiarata correttamente | Parziale: HTML presente, PDF legacy senza lingua |
| 3.1.2 | AA | Lingua delle parti di contenuto | Manuale aperto |
| 3.2.1 | A | Focus senza cambi inattesi | Task tastiera da verificare |
| 3.2.2 | A | Input/modifiche prevedibili | Parziale. Chat verificata con bozza modificata in attesa. Revisione foto verificata con dati sintetici. Altri moduli e filtri aperti |
| 3.2.3 | AA | Navigazione coerente tra pagine | Multi-browser parziale, task aperti |
| 3.2.4 | AA | Identificazione coerente di funzioni | Controlli ripetuti e nomi da verificare |
| 3.2.6 | A | Aiuto localizzato coerentemente | Inventario e verifica manuale |
| 3.3.1 | A | Identificazione degli errori input | Parziale. [Errori dei file](BKL-050-WCAG-PROTOCOL-2026-12-17.md#errori-del-caricamento-fotografico) e [metadati](BKL-050-WCAG-PROTOCOL-2026-12-17.md#provenienza-delle-foto) associati ai campi. Altri flussi aperti |
| 3.3.2 | A | Etichette e istruzioni di compilazione | Parziale. Chat con etichetta, campo obbligatorio e istruzioni associate. Manuale aperto |
| 3.3.3 | AA | Suggerimenti per correggere input | Parziale. Correzioni suggerite per file, oggetto, titolo, provenienza e sessioni. Altri casi aperti |
| 3.3.4 | AA | Prevenzione errori con effetti rilevanti | [Revisione fotografica](BKL-050-WCAG-PROTOCOL-2026-12-17.md#revisione-fotografica) simulata con [conflitto al salvataggio](BKL-050-WCAG-PROTOCOL-2026-12-17.md#conflitto-di-revisione-fotografica). Applicabilità e altri flussi da confermare |
| 3.3.7 | A | Evitare reinserimento ripetuto quando applicabile | Parziale. Bozza e file conservati dopo gli errori locali. [Ripresa dopo accesso negato](BKL-050-WCAG-PROTOCOL-2026-12-17.md#accesso-negato-al-modulo-fotografico) simulata. Percorsi autenticati reali aperti |
| 3.3.8 | AA | Autenticazione accessibile senza test cognitivo non assistito | Provider e percorsi autorizzati da qualificare |
| 4.1.2 | A | Nome, ruolo e valore esposti | Parziale: gruppi ARIA inclusi i filtri di ricerca, tema e nomi della barra compatta corretti, verifica assistiva aperta |
| 4.1.3 | AA | Messaggi di stato comunicati senza spostare focus | [Chat di consultazione](BKL-050-WCAG-PROTOCOL-2026-12-17.md#chat-di-consultazione), stato verificato in Chrome AX. Lettura vocale aperta |

Il criterio 4.1.1 delle versioni precedenti è rimosso da WCAG 2.2; eventuali obblighi derivanti da altre versioni o EAA richiedono valutazione separata. Nessun N/A globale dedotto da assenza di violazioni automatiche. A ogni retest registrare URL, browser/AT, viewport, tema, stato, procedura, esito ed evidenza. La conformità può essere dichiarata solo coprendo i criteri applicabili e i requisiti di conformità W3C sul portale integrato.

Screening preliminare EAA: [ambito legale e decisioni da confermare](BKL-050-EAA-SCOPE-2026-12-17.md). Q5 HTML/PDF: [equivalenza, semantica e prototipo](BKL-050-PDF-ASSESSMENT-2026-12-17.md).

## Evidenza integrativa del 18 dicembre 2026

Q5-REPORT-01. Evidenza parziale per 1.3.1, 2.1.1 e 4.1.2. Nomi e ruoli delle tabelle controllati in Chrome, scorrimento da tastiera verificato su tre motori. [Protocollo e limiti](BKL-050-WCAG-PROTOCOL-2026-12-17.md). Nessuna conclusione globale di conformità.


## Attesa della ricerca, 31 dicembre 2026

Prove mirate per 2.1.1, 2.4.3 e 4.1.3. Dopo cinque secondi il messaggio di stato indica quanti titoli del menu sono disponibili, fino a tre per query normalizzate da 3 a 100 caratteri. Tab passa dal campo alla mappa e ai collegamenti. Shift+Tab torna indietro. Se l'indice arriva durante la navigazione, il pannello resta fino all'uscita del focus. Escape permette di chiudere.

test-bkl050-search-wait.cjs copre anche indice lento, risposta 503, query senza corrispondenze, ordine delle parole invertito, attivazione da tastiera e recupero dei risultati. Resta da verificare la lettura del messaggio con tecnologia assistiva reale.


## Q3-SKY-03, 31 dicembre 2026

Verifica mirata 1.1.1. Durante l'attesa del secondo servizio il ritaglio ha alt vuoto e il testo di caricamento identifica la sessione. Dopo il caricamento, testo alternativo e nota indicano CDS e FOV 1,5 gradi nel caso controllato. Rimane la verifica con lettore di schermo.


## Associazioni nelle tabelle offline, 31 dicembre 2026

Per 1.3.1, [confronto UI Automation delle alternative HTML](BKL-050-PDF-ASSESSMENT-2026-12-17.md#tabelle-offline-con-windows-ui-automation-31-dicembre-2026) positivo sulle 12130 celle in ciascuno dei tre browser Windows. La prova non include la lettura vocale o la navigazione con comandi di un lettore di schermo.


## Ricerca nelle ultime sessioni della dashboard

PR #1381 integrata e verificata su Pages. Q5, Q6 e Q8. La ricerca nella dashboard indica quante sessioni sono visibili e come recuperare una ricerca vuota. Prova vocale e Q10 aperte.

WCAG 4.1.3, verifica parziale. Prima della modifica il filtro nascondeva le righe senza indicare il numero di risultati. Con zero corrispondenze la tabella appariva vuota. Ora una regione di stato separata dal messaggio di aggiornamento automatico presenta il conteggio o suggerisce di modificare la ricerca. Il campo conserva il focus. Gli spazi iniziali e finali sono ignorati.

Prova sulla pagina pubblica con lo script candidato sostituito localmente. Chrome, Firefox e WebKit a 320, 390, 768 e 1440 pixel. Con interlinea 1,5, spaziatura lettere 0,12 em, parole 0,16 em e paragrafi 2 em, conteggio coerente con le righe visibili, nessun taglio del messaggio e nessuna perdita del focus nei 36 casi. Provati filtro senza risultati, quattro con spazi esterni e cancellazione. Il test automatico test-immersive-executive-dashboard.cjs verifica anche la presenza di una sola regione dei risultati dopo un nuovo snapshot.

Verifica manuale residua con lettore di schermo. Ascoltare il conteggio, il messaggio senza risultati e il ripristino delle dodici sessioni. Verificare che gli annunci di aggiornamento non interrompano la digitazione.


## Notifiche Windows della ricerca sessioni

PR #1384 integrata e verificata su Pages. Q5, Q6 e Q8. Windows UI Automation riceve i tre esiti della ricerca in Chrome, Edge e Firefox. Firefox emette anche notifiche ripetute. Prova vocale e Q10 aperte.

[Eventi originali e messaggi distinti](evidence/BKL-050-UIA-SEARCH-2026-12-31.json). Sulla dashboard Pages della PR #1384 ogni browser ha esposto tramite LiveRegionChanged i tre esiti attesi in ordine con priorità polite. Il campo ha conservato il focus. Chrome ed Edge hanno emesso tre eventi ciascuno. Firefox ne ha emessi sei, uno vuoto e due ripetuti oltre ai tre attesi. Il confronto ignora i testi vuoti e le ripetizioni consecutive conservando gli eventi grezzi. Una variante locale che aggiornava il nodo di testo ha perso il primo messaggio in Firefox ed è stata scartata.

Per ripetere su Windows predisporre Python con pywin32 e comtypes 1.5.1, Node con Playwright, Chrome, Edge e Firefox di Playwright. Impostare DSG_UIA_SCOPE a search, scegliere DSG_BROWSER_CHANNEL tra chrome, msedge e firefox ed eseguire python .github/scripts/test-bkl050-windows-tables.py per ciascun browser. Il launcher usa un desktop temporaneo non interattivo. La sottoscrizione riguarda soltanto la finestra marcata. La prova usa tre inserimenti completi, senza simulare la digitazione carattere per carattere.

WCAG 4.1.3 resta in verifica. Con un lettore di schermo reale verificare se i messaggi sono pronunciati una volta sola e se la digitazione resta comprensibile, in particolare su Firefox. Questi eventi non documentano l'audio prodotto.


## Ricerca per singola cella

PR #1385 integrata e verificata su Pages. Q5, Q6 e Q8. La ricerca delle sessioni verifica ogni cella separatamente per evitare corrispondenze tra colonne adiacenti. Prova vocale e Q10 aperte.

Difetto funzionale minore. Sulla revisione 29cc4c669 la ricerca 17quattro mostrava una sessione combinando il suffisso della data con il prefisso del setup. Anche la regione di stato riportava la corrispondenza errata. Ora una corrispondenza richiede che il testo sia contenuto in una singola cella.

Prova sulla dashboard pubblica con script candidato locale a 320, 390, 768 e 1440 pixel con spaziatura aumentata in Chrome, Firefox e WebKit. Digitazione progressiva di 17quattro, quattro e 2026-09-22, seguita da cancellazione. Risultati finali rispettivamente 0, 4, 2 e 12. Verificati focus e visibilità delle righe dopo ogni carattere, conteggio e spazio del messaggio per tutti i 48 casi. In Chrome anche il cambio di snapshot ha preservato testo, selezione e focus. La regressione test-immersive-executive-dashboard.cjs costruisce il caso negativo dalle celle effettive. Restano da verificare a voce la digitazione e le notifiche Firefox.


## Focus sulle schede native, 1 gennaio 2027

Q5-NAV-TAB-01, Minor, criteri 2.1.1 e 2.4.3. Sulla revisione 2f8e54f89d102fea31c459fd770db47d3c8dceec, ritardando il foglio di stile della navigazione avanzata, Chrome a 1440 pixel perdeva il focus da Home quando compariva il menu. Tab portava al marchio invece della scheda Osservatorio. Il test esteso fallisce anche sulla build precedente a 1220 pixel.

Quando una scheda nativa riceve il focus prima del caricamento dello stile, il browser mantiene la navigazione originale fino all'uscita dall'intestazione. Il passaggio tiene conto della destinazione del focus prima del successivo evento focusin. Le schede senza tabindex esplicito entrano nell'ordine naturale anche in WebKit. Il percorso originale rimane disponibile anche per le voci senza una destinazione equivalente nella barra avanzata.

Con DSG_TEST_BASE_URL alla radice della build strict locale su 127.0.0.1, eseguire node .github/scripts/test-bkl050-header-stability.cjs. Superate 39 prove su Analytics in Chrome, Firefox e WebKit, comprese le sette schede a 1440 pixel e il passaggio da Home a Osservatorio con Tab e Invio. Il test verifica anche che la barra avanzata compaia senza spostare il focus dal collegamento esterno all'intestazione. Le 36 prove di node .github/scripts/test-bkl050-navigation-load.cjs sulla dashboard coprono caricamento, errore e focus esterno a quattro larghezze per browser. Impostare DSG_ENGINE a chromium, firefox e webkit e DSG_BROWSER_CHANNEL a chrome solo per Chromium. Resta la prova manuale con tecnologie assistive.


## Collegamenti del menu avanzato, 1 gennaio 2027

Q5-NAV-LINKS-01, Minor, criteri 1.4.12, 2.1.1 e 2.4.3. Su Analytics alla revisione a6b460dbeef6d0912e7c77dcb26e67875392eef1, WebKit a 1440 pixel passava dal marchio a Cerca saltando sei collegamenti. Chrome sulla build precedente a 1217 pixel rileva intersezioni tra i rettangoli di Osservatorio e del marchio e tra Roadmap e il pacchetto corrente. Con spaziatura aumentata le intersezioni crescono. Il test misura le aree interattive e non la sovrapposizione dei singoli caratteri.

Le sei destinazioni mantengono indirizzi e ordine. Il tabindex pari a zero consente il passaggio da tastiera in WebKit. Il menu riduce gli spazi intermedi su desktop e dispone i collegamenti su più righe quando necessario.

Impostare DSG_TEST_BASE_URL alla radice della build strict con barra finale ed eseguire node .github/scripts/test-bkl050-nav-links.cjs. Superate 96 combinazioni in Chrome, Firefox e WebKit con tema chiaro e scuro, larghezze 993, 1216, 1217, 1280, 1366, 1440, 1441 e 1600 pixel, stile ordinario e spaziatura aumentata. La variante usa 0,12 em tra lettere, 0,16 em tra parole e interlinea 1,5. Controllati indirizzi, intersezioni, focus e centro dei sei collegamenti in entrambe le direzioni fra marchio e Cerca. Superate anche 39 prove di test-bkl050-header-stability.cjs e sei combinazioni di test-bkl050-drawer.cjs. Restano le prove manuali e su dispositivi fisici. Il campione non certifica la conformità WCAG del portale.


## Pagina corrente e sezione attiva, 1 gennaio 2027

Q5-NAV-CURRENT-01, Minor, criteri 1.3.1 e 4.1.2. Alla revisione 0c5ed53f9b2b526eaf72b12e71bfc01d0201d542 la dashboard indicava Analytics come pagina corrente nel menu avanzato. La guida UPS indicava Operations. In entrambi i casi il collegamento porta alla sezione superiore.

Il menu mantiene la selezione visiva della sezione e usa aria-current con valore location per la sezione superiore e page per la destinazione esatta. Home, Esplora e la voce attiva del menu Material indicano la pagina quando disponibile. Gli ancoraggi interni conservano il loro comportamento. Nella build strict locale 497 dei 1.117 file HTML contengono un solo collegamento con classe md-nav__link--active. Tutti i 497 puntano alla pagina corrispondente. Gli altri 620 file non contengono un collegamento con quella classe.

Con DSG_TEST_BASE_URL alla radice del sito eseguire node .github/scripts/test-bkl050-current-page.cjs. Superate 21 prove in Chrome, Firefox e WebKit fra Home, Analytics con e senza parametri e frammento, dashboard, guida UPS, Roadmap e Mappa. Il test apre Esplora e il menu mobile e controlla i valori nel DOM. Il caso dashboard fallisce sulla build precedente. Superate anche 96 prove di test-bkl050-nav-links.cjs e sei combinazioni di test-bkl050-drawer.cjs. Resta da ascoltare la resa con lettore di schermo.


## Navigazione esposta a Windows UI Automation, 1 gennaio 2027

[Osservazioni native sui collegamenti](evidence/BKL-050-UIA-NAVIGATION-2027-01-01.json) della revisione fe611aad23e0b5ebb9a28cea2f82a6d20e8560d3 per Q5-NAV-CURRENT-01. Su desktop Windows non interattivo, Chrome, Edge e Firefox hanno visitato dieci pagine pubblicate ciascuno, a 1440 per 900 pixel. Per pagina il test legge sette collegamenti della barra e 23 di Esplora. Le 900 osservazioni riguardano il nome accessibile, la presenza del focus e la proprietà current tramite UI Automation. Il test porta il focus su un collegamento per gruppo e controlla che gli altri non lo abbiano.

Le letture complete coincidono nei tre browser. Per browser la barra riporta sette pagine esatte, due sezioni superiori e 61 collegamenti senza indicazione corrente. Esplora riporta sette pagine esatte e 223 collegamenti senza indicazione corrente. La Mappa compare solo in Esplora fra i due gruppi. Le sottopagine della dashboard e della guida UPS indicano location sulla barra.

Nella serie registrata 59 gruppi su 60 erano completi alla prima lettura. Sulla Home Firefox ha esposto prima sei e poi sette collegamenti della barra. Anche una prova preliminare aveva restituito un elenco parziale. Solo per elenchi incompleti il test prevede fino a tre letture distanziate di almeno 500 ms e conserva i conteggi. Un elenco completo ma discordante fallisce subito. Resta da controllare il primo annuncio vocale su Firefox e da provare il percorso con lettore di schermo. La verifica automatica non certifica la conformità WCAG.

Per ripetere usare Python con pywin32 e comtypes, Node con Playwright e i tre browser su Windows. Impostare PYTHONUTF8 a 1, DSG_UIA_SCOPE a navigation e DSG_BROWSER_CHANNEL a turno a chrome, msedge e firefox. Eseguire python .github/scripts/test-bkl050-windows-tables.py. Il controllo esamina soltanto la finestra marcata sul desktop temporaneo e non attiva la sintesi vocale.


## Prima lettura di Firefox su Windows, 1 gennaio 2027

Q5-UIA-START-01, rischio aperto. [Evidenza delle 30 prove](evidence/BKL-050-FIREFOX-STARTUP-2027-01-01.json) sulla Home pubblicata alla revisione 018fa706075e4196f6b8cef9516e25a7f0fe03e2. In Firefox 153 il DOM esponeva le sette destinazioni previste prima e dopo ciascuna prima lettura Windows. Il test rigoroso ha restituito errore in 14 avvii su 30. La seconda acquisizione, eseguita dopo almeno 500 ms, era completa in tutti i casi. Gli errori iniziali restano registrati.

| Serie | Metodo | Prime letture complete |
| --- | --- | --- |
| A | standard | 2 su 6 |
| A | paired | 2 su 6 |
| B | paired | 5 su 6 |
| C | paired | 1 su 6 |
| C | primed | 6 su 6 |

Il metodo standard legge direttamente le proprietà correnti. Il metodo paired confronta le proprietà raccolte durante la ricerca UIA con una rilettura sugli stessi elementi. Nelle serie B e C il test conserva anche i dettagli dei collegamenti esclusi dal filtro per classe. Nei sei casi incompleti di queste due serie la prima acquisizione conteneva il nome Home e il focus, ma mancavano la classe e lo stato page. La rilettura degli stessi elementi era completa. La prova primed interroga UIA anche sulla scheda vuota prima di aprire il portale. Le serie A e C alternano l'ordine dei due metodi fra iterazioni. Il campione non stabilisce un rapporto causale.

Per ripetere usare il launcher Windows della prova precedente con DSG_UIA_SCOPE impostato a navigation, DSG_BROWSER_CHANNEL a firefox e PYTHONUTF8 a 1. Impostare DSG_UIA_STARTUP a standard, paired o primed e avviare python .github/scripts/test-bkl050-windows-tables.py una volta per prova. Conservare il JSON anche con esito negativo. Senza DSG_UIA_STARTUP la regressione ordinaria ha confermato 900 osservazioni complete su tre browser. Firefox Home ha richiesto due letture della barra, prima quattro e poi sette voci.

Nessuna modifica alla pagina o al comportamento del lettore. Verificare manualmente il primo annuncio di Home con il lettore già avviato e con avvio successivo, annotando nome, stato e ordine del focus. Non dedurre dalla seconda lettura che l'annuncio iniziale sia corretto.


## Tabelle PDF e Windows, 1 gennaio 2027

Criterio 1.3.1. La [prova nativa sulle copie di laboratorio](BKL-050-PDF-ASSESSMENT-2026-12-17.md#associazioni-native-nelle-tabelle-pdf-1-gennaio-2027) risolve nel candidato LTE r7 le otto associazioni di riga mancanti in Firefox. Verificare a voce le otto priorità insieme alle rispettive azioni e condizioni. Restano aperti Q5-PDF-01 e la valutazione sui lettori reali.


## Nome della colonna LTE, 1 gennaio 2027

Criterio 1.3.1. Nel [candidato r8](BKL-050-PDF-ASSESSMENT-2026-12-17.md#nome-accessibile-della-colonna-priorita-1-gennaio-2027) Firefox e Windows espongono la parola Priorità senza separazioni interne. Verificare a voce le otto celle e la leggibilità della nuova intestazione. Q5-PDF-01 resta aperto sui PDF pubblicati.


## Confini delle parole nelle tabelle LTE, 1 gennaio 2027

Criterio 1.3.1. Le [copie di laboratorio r9](BKL-050-PDF-ASSESSMENT-2026-12-17.md#spazi-nei-nomi-delle-tabelle-lte-1-gennaio-2027) correggono le differenze nelle terne di nomi e valori di 1.725 celle su Firefox e Windows. Verificare a voce le intestazioni dei profili e le frasi multilinea dell'audit prima della decisione Owner.


## Ridimensionamento del testo nella testata, 1 gennaio 2027

Criteri 1.4.4 e 1.4.10. Corretto il pulsante Cerca fuori schermo con carattere radice raddoppiato a 320 pixel. [Verifiche su tre browser](BKL-050-COMPATIBILITY-ASSESSMENT-2026-12-17.md#testata-con-testo-al-200-1-gennaio-2027){tabindex="0"}. La tabella mantiene lo scorrimento locale da tastiera. Il test sintetico non copre le impostazioni di sistema dei dispositivi reali.


## Status e Planner con carattere raddoppiato, 2 gennaio 2027

Criteri 1.4.4 e 1.4.10. [Sessanta verifiche sintetiche](BKL-050-COMPATIBILITY-ASSESSMENT-2026-12-17.md#testo-al-200-nelle-pagine-prioritarie-2-gennaio-2027){tabindex="0"} senza scorrimento orizzontale della pagina dopo la correzione. Verificare su telefono la lettura del setup dopo il cambio di opzione e la dimensione del testo nei controlli nativi.


## Stato della previsione, 2 gennaio 2027

4.1.3, Q5-F9-STATUS-01. [Scadenza e ripresa](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#disponibilita-del-planner-2-gennaio-2027). Test prima e dopo su Chrome, Firefox e WebKit. Il primo controllo falliva nei tre motori. Ora la regione status indica disponibilità, indisponibilità e pausa. Un secondo errore identico non produce mutazioni, il ripristino ne produce una. Focus e filtri verificati. Chrome AX a 320 px con proiezione scaduta espone status, live polite e atomic true. Lettura manuale ancora da verificare, inclusa la possibile ripetizione quando anche il titolo riceve il focus.


## Eventi Windows del Planner, 2 gennaio 2027

4.1.3, Q5-F9-STATUS-01. [Nove sequenze e notifiche originali](evidence/BKL-050-F9-UIA-2027-01-02.json){tabindex="0"}. Tre prove per browser, con una finestra di osservazione di otto secondi ciascuna. La pagina pubblicata usa la proiezione del checkout all'ora di generazione tramite intercettazione locale. Dopo il caricamento iniziale, il controllo forza due letture della stessa previsione scaduta e ripristina la proiezione iniziale. Il pulsante di pausa conserva il focus. I risultati scompaiono e poi tornano.

| Browser | Prima indisponibilità | Errore invariato | Ripristino |
| --- | ---: | ---: | ---: |
| Chrome 159 | 1 | 0 | 1 |
| Edge 159 | 1 | 0 | 1 |
| Firefox 153 | 2 | 0 | 2 |

Conteggi grezzi per singola prova. Tutti gli eventi hanno priorità polite. Firefox invia anche un evento vuoto alla prima transizione e ripete il testo al ripristino. La sequenza dei messaggi distinti coincide in tutti i casi. Una prova esplorativa con modifica del nodo di testo esistente ha dato gli stessi conteggi, quindi il codice pubblicato resta invariato. Verificare con lettore di schermo se la ripresa produce doppia lettura, anche con focus nel pannello. Queste prove non misurano il parlato o la disponibilità corrente del fornitore.

Su Windows con pywin32, comtypes e Playwright, impostare DSG_UIA_SCOPE=planner e DSG_BROWSER_CHANNEL a chrome, msedge o firefox. Eseguire python .github/scripts/test-bkl050-windows-tables.py dalla radice. Il launcher crea un desktop temporaneo separato. Il listener osserva solo la finestra identificata dal test. Rollback con revert della prova, del selettore del launcher e dei documenti, seguito da rigenerazione della roadmap.
