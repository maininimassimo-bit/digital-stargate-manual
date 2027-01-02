# BKL-050 Q6 — matrice browser e dispositivi

Baseline candidata PR #675, Playwright 1.62.1, ambiente Windows, provider esterni bloccati, sei percorsi prioritari (home, Status, Roadmap, Analytics, Mission Control, Observation Planner). Verifica su motori installati e profili emulati; la prova fisica di iOS/Android, Safari e dispositivi tablet resta aperta.

| Browser | Versione | Profili | Casi | Risultato |
|---|---|---|---:|---|
| Chrome | 159.0.8154.58 | desktop, Pixel 7 emulato, tablet portrait e landscape | 48 | 48 HTTP 200, nessun overflow o eccezione osservata |
| Edge | 159.0.4402.55 | desktop, tablet landscape | 24 | 24 HTTP 200, nessun overflow o eccezione osservata |
| Firefox Playwright | 153.0 | desktop e viewport 390 | 24 | 24 HTTP 200, nessun overflow o eccezione osservata |
| WebKit Playwright | 26.5 | desktop, iPhone 13 emulato, iPad Mini landscape emulato | 36 | 36 HTTP 200, nessun overflow, un avviso ResizeObserver |

Entrambi i temi in ciascun profilo; 132/132 con tema previsto e navigazione presente nel DOM, 0 overflow orizzontale, 1 evento pageerror. [Matrice con dati per caso](evidence/BKL-050-BROWSER-EXTENDED-2026-12-17.json). Non è un audit completo UX: presenza DOM non equivale a raggiungibilità o correttezza dell'interazione.

## Difetto Q6-WK-01

Home, WebKit iPhone emulato, tema chiaro: `ResizeObserver loop completed with undelivered notifications`. Ripetizione mirata di tre caricamenti per tema: 1/6 avvisi, nessun overflow. [Retest](evidence/BKL-050-WEBKIT-RETEST-2026-12-17.json). Diagnostica con strumentazione della classe nativa ha osservato callback creati da Material `bundle.d7400e89.min.js` su `md-header` e `md-main` poco prima dell'avviso. Non è attribuita una causa certa a un componente del portale; prova candidata senza `navigation.tabs.sticky`, dato che la barra tab nativa è nascosta dal CSS enterprise, da confrontare prima dell'adozione. Nessuna modifica alle librerie vendorizzate, nessuna soppressione dei pageerror. Severity iniziale Minor per avviso riproducibile, impatto funzionale ancora da qualificare.

Riproduzione: `node .github/scripts/audit-bkl050-compatibility.cjs <site> <output>` con Playwright 1.62.1, Chrome ed Edge disponibili e Firefox/WebKit installati in directory isolata tramite `playwright install firefox webkit`. Opzioni `DSG_COMPATIBILITY_BROWSER`, `DSG_COMPATIBILITY_PROFILE` e liste route CLI permettono retest mirati. Le prove precedenti 320 CSS px e ciclo tastiera sono tracciate nel [protocollo WCAG](BKL-050-WCAG-PROTOCOL-2026-12-17.md). Il wrapper diagnostico resta nel work isolato.

Residui Q6: percorsi completi e tempi task, zoom e text spacing, dispositivi reali, screen reader, verifica menu e ricerca oltre semplice presenza DOM, retest della baseline finale dopo tutte le milestone.

### Esperimento configurazione del tema

Build senza `navigation.tabs.sticky`, 10 caricamenti mirati iPhone WebKit: 7/10 avvisi ResizeObserver, nessun overflow; metadata 16/16 PASS. [Evidenza](evidence/BKL-050-WEBKIT-NO-STICKY-EXPERIMENT-2026-12-17.json). L'esperimento non risolve il difetto, pertanto la configurazione originale è stata ripristinata. Nessuna correzione dichiarata; Q6-WK-01 rimane aperto per ulteriore diagnosi e retest, compresi browser/dispositivi reali.

## Percorsi utente sintetici

Chrome desktop e Pixel 7 emulato, light/dark, quattro percorsi reali mediante click su link visibili: home -> Status, home -> catalogo sessioni, home -> Roadmap, Analytics -> Dashboard. 16/16 PASS con navigazione e destinazione attese. [Evidenza e tempi per caso](evidence/BKL-050-UX-TASKS-2026-12-17.json). Misura click-to-DOMContentLoaded su loopback, non tempo di un utente reale e non INP. Riproduzione `node .github/scripts/audit-bkl050-ux.cjs <site> <output>`. I test non usano API esterne o comandi operativi. Restano task con filtri, ricerca, leggibilità e prove umane su dispositivi fisici.

## Q6-SEARCH-01 e Q6-WK-01 — 18 dicembre 2026

Il tema legge il campo di ricerca al cambio di focus e al rilascio di un tasto. In Chrome, sostituendo PixInsight con un termine senza corrispondenze a ricerca già pronta, il primo risultato precedente era ancora presente dopo sei secondi. Il portale ora invia al solo campo una notifica keyup senza propagazione su input e compositionend. Nessuna notifica aggiuntiva durante la composizione. In test-bkl050-home-defer.cjs i risultati obsoleti spariscono e tornano alla fine della composizione sintetica in Chrome, Firefox e WebKit a 390 e 1440 px. Superati i test Escape.

Build strict Pages di ce9e695b4 e candidata con le sole modifiche a page-enhancements.js e immersive-portal.css. Eseguire node .github/scripts/audit-bkl050-webkit-resize.cjs per ciascuna build con DSG_TEST_BASE_URL alla radice locale http://127.0.0.1 con porta e barra finale, Playwright 1.62.1 e WebKit 26.5. Sei prove per tema, iPhone 13 emulato, larghezze 390, 1440, 320, 1440 e 390 px. Prima, 2/12 ricerche in blocco con risultati entro cinque secondi. Negli altri dieci casi un tasto End ha reso disponibili i risultati. Dopo, 12/12 senza tasti aggiuntivi. Una richiesta CSS di navigazione per apertura e nessun overflow di pagina.

Avvisi ResizeObserver all’apertura della home da 7/12 a 0/12. Si riserva la geometria della testata compatta prima dell’inserimento del menu desktop. La suite separata dei report in WebKit ha ancora segnalato un errore intermittente, riprodotto sia prima sia dopo sul report del 14 luglio a 320 px. Test report superato in Chrome e Firefox. Q6-WK-01 resta aperto. Nessuna attestazione su Safari fisico o tastiera IME reale.

[Campioni WebKit e Lighthouse](evidence/BKL-050-WEBKIT-SEARCH-2026-12-18.json)

## Q6-WK-01 sui report, 18 dicembre 2026

Build Pages locali con MkDocs strict. Eseguire audit-bkl050-report-resize.cjs con DSG_TEST_BASE_URL su 127.0.0.1. WebKit 320 × 800, dodici aperture dirette del report del 14 luglio per versione, richieste esterne bloccate. Avviso ResizeObserver da 12/12 a 0/12. Invariati 29 righe, larghezza 320 px e posizione finale della tabella. In una serie diagnostica separata con osservatore strumentato, da 1/12 a 0/12. Carico variabile, nessuna stima della frequenza in produzione. [Misure senza strumentazione](evidence/BKL-050-REPORT-GEOMETRY-2026-12-18.json).

## Q5-TRAIL-01, 18 dicembre 2026

Scansione esplorativa della build locale del precedente incremento. In 1001 contenitori di pagina il primo H1 include un link permanente senza percorso statico o hero riconosciuti. È un insieme di candidati, non un conteggio di difetti confermati. Chrome, Firefox e WebKit a 375 × 812 su introduzione e backlog, richieste esterne bloccate. Duplicazione da 6/6 a 0/6 con il solo script aggiornato. [Misure](evidence/BKL-050-BREADCRUMB-2026-12-18.json).

## Q5-LTE-01, 18 dicembre 2026

La prima versione a 320 px portava il focus sul contenitore esterno, mentre il tema faceva scorrere quello interno. Dopo la correzione CSS, test-bkl050-lte.cjs con DSG_TEST_BASE_URL locale e richieste esterne bloccate. Invio, Tab, freccia destra, controllo della larghezza pagina e delle intestazioni su 19 profili in Chrome, Firefox e WebKit. 57/57 prove sintetiche riuscite. [Evidenza](evidence/BKL-050-LTE-2026-12-18.json).

## Q5-LTE-02, 18 dicembre 2026

Build Pages strict, ricerca interna senza le tre trascrizioni. Test locale test-bkl050-lte-archive.cjs con DSG_TEST_BASE_URL e richieste esterne bloccate. Chrome, Firefox e WebKit a 320 × 800. Collegamenti dallo studio, nomi delle tabelle, intestazioni di riga, focus programmatico, freccia destra e uscita con Tab su 6 tabelle di audit, 7 della relazione e 5 del riepilogo. 54/54 casi riusciti, pagina larga 320 px. Prove fisiche residue.

## Q5-LTE-03, 18 dicembre 2026

Chrome offline senza richieste a provider. Resa PDFium identica su 72 pagine tra stampe iniziali e copie corrette della stessa serie. Audit 5, profili 58, relazione 6 e riepilogo 3. Ripetuto anche il confronto delle 54 pagine dei 27 report con il verificatore condiviso. Restano da provare lettori PDF e tecnologie assistive reali.

## Q5-PDF-02, 18 dicembre 2026

I 27 prototipi di sessione e i 4 LTE passano da zero a 217 segnalibri. Scarto massimo 0,157 punti. Resa invariata sulle 126 pagine. Verificati nuovamente 19087 riferimenti di lettura e profilo automatico veraPDF UA-1 su 31/31 copie locali. Restano le prove in lettori reali.

## Q5-TABLE-01, 18 dicembre 2026

WebKit sulla versione pubblicata prima della modifica, richieste esterne bloccate. 16 tabelle su 38 superavano i 320 px. Nessuna delle 16 riceveva il focus con Tab o scorreva con la freccia destra. Sul candidato locale test-bkl050-table-scroll.cjs in Chrome, Firefox e WebKit. 16/16 in ogni motore, verifica attributi a 320, 1440 e di nuovo 320 px. Confermati i test separati su 19 profili, 18 tabelle di archivio, indice dei report e primo e ultimo report. Restano le prove fisiche.

## Q5-TABLE-02, 18 dicembre 2026

Chrome, Firefox e WebKit su otto pagine LTE, 38 tabelle e 16 scorrimenti per motore a 320 px. Controllo axe limitato a sei regole sulle tabelle in Chrome, due temi, zero violazioni segnalate. Contrasto non determinato da axe per due celle dell’indice in entrambi i temi. Controllo separato sui colori CSS calcolati dopo scorrimento, sfondi opachi e rapporto minimo 13,63 a 1. Nessuna attestazione manuale.

## Q3-SKY-01, 18 dicembre 2026

Chrome, Firefox e WebKit. test-latest-observation.cjs con sette valori di campo visivo, cambio di livello fallito, ritorno alla sessione precedente, servizi simulati e stato HTTP 503. test-immersive-latest-consistency.cjs con i dati di 27 sessioni su build locale e script candidato. In tutti i motori campo 1,5°, integrazione 3,67 ore, 22 pose e RMS 0,973″. Nessuna chiamata a provider reali.

## Q5-SKY-01, 18 dicembre 2026

Chrome con WebGL2 e Aladin reale sulla home pubblica con script candidato locale. Corrette le violazioni axe select-name e image-alt nel visore. Verificati sette elementi, frecce, Home, End, Invio da SIN a MOL, Esc, Tab e clic esterno. Test isolato in Chrome, Firefox e WebKit con due opzioni simulate. In Firefox il test di riserva ora attende la decodifica della nuova sorgente prima di verificare la richiesta. [Evidenza e limiti](evidence/BKL-050-SKY-CONTROLS-2026-12-18.json).

## Q2-SKY-01, 18 dicembre 2026

La prova Chrome con richieste esterne limitate ha ricondotto il rifiuto non gestito al logger di avvio Aladin. La chiamata è stata bloccata prima della trasmissione durante il test. La libreria include URL della pagina e opzioni di avvio. Con log disabilitato nessun tentativo verso log.py e nessun errore non gestito osservato. Visore SIN e otto risposte JPEG riuscite. Restano richieste di metadati a mirror esterni, bloccate e gestite nella prova. [Evidenza](evidence/BKL-050-SKY-PRIVACY-2026-12-18.json).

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

## Q3-SEARCH-01, 18 dicembre 2026

Confronto isolato del servizio in Chrome, Firefox e WebKit su 11.559 percorsi univoci dell’indice pubblicato dopo #772 e 27 sessioni. Per 4.097 voci cambia la sezione assegnata. Operations passa da 0 a 290 risultati, Developer da 0 a 107 e Manuale tecnico da 0 a 893. SHA-256 invariati per ID, collegamenti, titoli e testi ordinati per ID e per la risposta integrale alla query type:scientific-session. Il punteggio dei documenti può cambiare per effetto della sezione. Verificati in Chrome i tre filtri nella pagina pubblica con script candidati. Il pannello esplicita il conteggio mostrato, fino a 50 risultati. [Confronto per motore](evidence/BKL-050-SEARCH-SECTIONS-2026-12-18.json).

## Q5-SEARCH-02, 18 dicembre 2026

Prima, il titolo della voce 46 riceveva il focus oltre 6.000 pixel sopra la vista e Chiudi lo perdeva. Collegamenti con q potevano anche aprire Material e bloccare lo scorrimento mobile. Chrome con JS e CSS candidati, 290 voci Operations in sei pagine nello stesso ordine del servizio, ricaricamento della pagina finale riuscito. A 320, 390 e 1440 pixel focus visibile sul primo risultato, sul dettaglio e sul pulsante di origine dopo Esc. Nessuna violazione axe nel Search Center dopo la chiusura. Test isolato in Chrome, Firefox e WebKit con 101 risultati, navigazione, link precedente, chiusura ed esito singolo dopo cambio ricerca. [Evidenza](evidence/BKL-050-SEARCH-PAGES-2026-12-18.json).

## Q3-SEARCH-03, 18 dicembre 2026

Chrome, ricerca Operations a pagina 2, cambio immediato in Developer. Prima, il JSON dichiarava Developer ma conteneva 50 voci Operations e il CSV iniziava con Operations. Con lo script candidato sulla pagina pubblica non viene creato alcun file durante l’attesa. A ricerca conclusa il JSON mostra pagina 1 e 50 voci Developer, confermate dalla prima riga CSV. Prova isolata su Chrome, Firefox e WebKit con 101 voci e filtro finale univoco. Controllati i dati in memoria prima del salvataggio, lo stato dei tre comandi e aria-busy. [Evidenza](evidence/BKL-050-SEARCH-EXPORTS-2026-12-18.json).

## Q5-KEY-01, 19 dicembre 2026

PR #783 integrata e verificata su Pages. Q5 e Q8. Le sette scorciatoie globali di Material si possono disattivare a fondo pagina. Prove locali superate su Chrome, Firefox e WebKit. Q10 aperta. In test-immersive-search-escape.cjs disattivare con Spazio a 320 px, ricaricare e verificare f, s, /, p, virgola, n e punto. A 1440 px verificare la digitazione in ricerca, la riattivazione e il messaggio in caso di scrittura negata. [Evidenza automatica](evidence/BKL-050-SHORTCUTS-2026-12-19.json). Restano le prove manuali.

## Q5-KEY-02, 19 dicembre 2026

PR #784 integrata e verificata su Pages. Q5 e Q8. Preferenza delle scorciatoie sincronizzata tra schede aperte e al ritorno nella cronologia. Prove locali superate su Chrome, Firefox e WebKit. Q10 aperta. Aprire due schede dello stesso profilo sul capitolo introduttivo. Disattivare nella prima e premere / nella seconda. Verificare che la ricerca rimanga chiusa. Cambiare capitolo nella seconda, riattivare nella prima e tornare indietro nella seconda. [Prova automatica](evidence/BKL-050-SHORTCUT-SYNC-2026-12-19.json). Il ritorno non prova il riuso della cache di navigazione.

## Q5-KEY-03, 19 dicembre 2026

PR #785 integrata e verificata su Pages. Q5, Q6 e Q8. Scorciatoie coerenti in 8 ritorni su 8. Quattro ripristini da cache in Chrome ed Edge e quattro caricamenti ordinari in Firefox e WebKit. Q10 aperta. Eseguire `node .github/scripts/test-bkl050-shortcut-history.cjs` con Playwright e DSG_ENGINE impostato a chromium, firefox o webkit. Per Chromium scegliere DSG_BROWSER_CHANNEL chrome o msedge e impostare DSG_REQUIRE_BFCACHE a 1 per richiedere entrambi i ripristini. In due schede isolate nello stesso contesto si modifica la preferenza mentre il lettore è sul secondo capitolo. Al ritorno sul primo si verificano casella, memoria e risposta al tasto /. Solo l’ultimo evento pageshow con persisted vero attesta il ripristino. [Risultati per versione](evidence/BKL-050-SHORTCUT-HISTORY-2026-12-19.json). Nessuna prova manuale o mobile.


## Tabelle HTML con Windows UI Automation

[Prova nativa su Windows](BKL-050-WCAG-PROTOCOL-2026-12-17.md#tabelle-html-con-windows-ui-automation) sulle 31 alternative HTML pubblicate. Associazioni e testo confermati per 783 celle nei report di sessione e 11.234 nei documenti LTE. La prova non copre il lettore PDF o la sintesi vocale. Q5-PDF-01 e Q10 restano aperte.


## Intestazioni di riga su Windows

[Verifica Windows](BKL-050-WCAG-PROTOCOL-2026-12-17.md#intestazioni-di-riga-su-windows) sulle 31 alternative HTML generate dopo la correzione della tabella Azioni proposte. Chrome, Edge e Firefox concordano su 12.017 celle. I PDF pubblicati restano invariati. Q5-PDF-01 e Q10 aperte.


## Priorità e classifica su Windows

[Prova della dashboard e dell'audit router](BKL-050-WCAG-PROTOCOL-2026-12-17.md#priorita-e-classifica-su-windows) con 300 celle verificate in Chrome, Edge e Firefox. Dopo la navigazione estesa il pannello dei target era chiuso. Riaprendolo si ritrovano le tre tabelle.


## Focus dei pannelli tabellari

[Diagnosi della doppia attivazione](BKL-050-WCAG-PROTOCOL-2026-12-17.md#focus-dei-pannelli-tabellari). La chiusura dei target era causata da un secondo Invio dello script sullo stesso controllo. Verificate 78 tabelle su 33 pagine in ciascuno dei tre browser. Q10 aperta.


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


## Ripristino dei dati scientifici

Il 22 dicembre cinque suite per motore hanno superato le verifiche locali con Chromium tramite Chrome, Firefox e WebKit. Verificati errori UTF-8 e recupero nel riepilogo, nel pannello astronomico e nella pagina Stato. La prova sulla build confronta 27 sessioni per motore. I risultati riguardano browser automatizzati su PC. [Procedura e limiti](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#dati-scientifici-e-utf-8-nel-browser).


## Recupero della roadmap

Il 22 dicembre le prove locali su home, Documentazione, Roadmap, Architettura e Backlog hanno verificato rifiuto e recupero su Chromium tramite Chrome, Firefox e WebKit. Ripetuti anche test-home-snapshot.cjs e test-latest-observation.cjs per ciascun motore. Sono prove automatizzate su PC. [Procedura e risultati](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#decodifica-della-roadmap-nel-browser).


## Ripristino della telemetria su Stato

Il 22 dicembre Chrome, Firefox e WebKit hanno superato le prove di scadenza, ripristino e formattazione numerica su build locale. Le prove usano canali simulati e non verificano il funzionamento operativo dei relay. [Procedura](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#risposte-utf-8-non-valide-e-copie-di-riserva).


## Dettaglio delle misure assenti

Chrome, Firefox e WebKit a 390 x 900 hanno verificato il percorso predefinito, 27 sessioni e 11 casi simulati con zeri, limiti e valori anomali. [Procedura](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#misure-assenti-nel-dettaglio-sessione).


## Recupero del catalogo dopo risposte incoerenti

Chrome, Firefox e WebKit a 390 e 1440 pixel, 16 richieste per configurazione. Il catalogo rimuove le schede dopo testo danneggiato, ID duplicato o data incoerente e le ripristina alla successiva risposta valida. Verificati anche pausa e ripresa nel dettaglio a 390 pixel. [Procedura](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#identificazione-univoca-delle-sessioni).


## Ripristino delle sessioni recenti

Chrome, Firefox e WebKit a 390 x 900 pixel hanno superato le prove di aggiornamento periodico su dettaglio e Mission Control con date incoerenti e successivo ripristino. Le risposte sono simulate. [Procedura](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#date-negli-aggiornamenti-periodici).


## Collegamento alla guida LCD del produttore

Il 22 dicembre la build strict locale supera le verifiche di navigazione da tastiera e larghezza dei due documenti UPS in Chrome, Firefox e WebKit a 320 e 1280 pixel. Il test controlla la destinazione completa con pagina 7, il nome del link e la rimozione del vecchio indirizzo dai collegamenti attivi. Eseguire python .github/scripts/test-bkl050-sms.py e, sulla build locale con DSG_TEST_BASE_URL e DSG_ENGINE, node .github/scripts/test-bkl050-sms.cjs. [Riscontri esterni](BKL-050-SEO-ASSESSMENT-2026-12-17.md#riesame-dei-riferimenti-esterni-del-22-dicembre).


## Alternative HTML e PDF UPS revisionati

Le pagine HTML pubblicate espongono le associazioni delle 113 celle su Chrome, Edge e Firefox. I visualizzatori dei PDF di laboratorio mantengono limiti nella presentazione delle tabelle. Conservare il percorso HTML. [Verifica Windows](BKL-050-WCAG-PROTOCOL-2026-12-17.md#tabelle-ups-dopo-la-revisione-3-sms) e [confronto dei lettori PDF](BKL-050-PDF-ASSESSMENT-2026-12-17.md#riesame-ups-con-revisione-3-sms).


## Registro incidenti a 320 pixel

Il 22 dicembre la suite test-bkl050-document-reflow.cjs comprende 11 pagine, incluse le due pagine incidenti. Chrome, Firefox e WebKit hanno verificato 17 scorrimenti da tastiera per configurazione con e senza JavaScript. Nessuno scorrimento orizzontale della pagina. [Associazioni delle celle](BKL-050-WCAG-PROTOCOL-2026-12-17.md#intestazioni-delle-tabelle-incidenti).


## Isolamento delle sorgenti di Stato

Chrome, Firefox e WebKit con risposte simulate verificano il rifiuto di computer, sorgente e schema inattesi e il ripristino dei due canali. Il meteo resta disponibile dopo il rifiuto di EAGLE. Una stazione errata rimuove lo stato corrente della cupola e lascia disponibile il punteggio EAGLE valido.

Servire la build strict in locale, impostare DSG_TEST_BASE_URL e DSG_ENGINE. Eseguire con Node test-immersive-status-expiry.cjs e test-immersive-status-numbers.cjs da .github/scripts. Su Chrome eseguire anche le suite immersive instruments, dome-camera e dome-sync. [Esiti](evidence/BKL-050-STATUS-SOURCE-2026-12-22.json).


## Recupero del riepilogo EAGLE

Su build strict locale con risposte simulate, test-immersive-status-expiry.cjs verifica in Chrome, Firefox e WebKit il passaggio alla fonte di riserva valida con punteggio live indisponibile. Se entrambe le fonti contraddicono lo stato HEALTHY o DEGRADED, spariscono CPU e punteggio corrente. Il meteo resta disponibile e il successivo aggiornamento valido ripristina le misure. [Esiti](evidence/BKL-050-STATUS-SUMMARY-2026-12-22.json).


## Recupero dei dati storici

Su build strict locale con risposte simulate, test-immersive-status-expiry.cjs alterna un archivio completo e dodici anomalie in Chrome, Firefox e WebKit. Verifica il rifiuto di punteggi parziali, dati incompleti, duplicati o scaduti, date impossibili o future, informazioni live, contratto o policy errati e UTF-8 invalido. Il meteo resta disponibile. Il test torna al file originale con 0/7 e infine a cinque segnali correnti simulati. [Esiti](evidence/BKL-050-STATUS-ARCHIVE-2026-12-22.json).


## Larghezza dei dossier ZTF e DECam

Il 23 dicembre la prova locale audit-bkl050-document-reflow.cjs in Chrome a 320 per 640 pixel con JavaScript disattivato ha misurato 320 pixel di larghezza per tutte le 44 pagine dei dossier. Font caricati. Per riprodurre il campione filtrare i percorsi che iniziano per project/bkl046-ztf- oppure project/bkl046-conoscenza-decam-mgc-20261210/. Il controllo riguarda lo scorrimento orizzontale della pagina. [Misure](evidence/BKL-050-DOSSIERS-2026-12-23.json).


## Ricevute dei pacchetti di sessione

Il 23 dicembre in Chrome, Firefox e WebKit il catalogo locale ha mostrato le 27 ricevute generate, poi ha rimosso gli stati precedenti durante un errore 503 simulato e li ha ripristinati alla lettura valida. La verifica associa ogni scheda al suo identificativo. Eseguire dopo la generazione con DSG_ENGINE impostato a chromium, firefox o webkit. [Evidenza](evidence/BKL-050-TRANSFER-PATHS-2026-12-23.json).

~~~text
node .github/scripts/test-session-catalog-consistency.cjs --projection
~~~


## Stati dei pacchetti nel catalogo

Il 23 dicembre Chrome, Firefox e WebKit hanno superato la suite sintetica e la verifica delle 27 schede con dati generati, errore HTTP 503 e recupero. Il catalogo mostra Manifest non valido senza rapporto numerico per il 31 agosto. Conserva INCOMPLETE e 0/7 nelle tre sessioni di luglio. Una risposta incoerente rimuove le precedenti conferme di trasferimento senza nascondere le schede.

Eseguire test-session-catalog-consistency.cjs con e senza --projection dopo la generazione. Impostare DSG_ENGINE per ciascun motore. I 15 test Node di test-session-package-transfer.mjs includono il rifiuto delle combinazioni contraddittorie. [Risultati](evidence/BKL-050-RECEIPT-STATES-2026-12-23.json).


## Errori tardivi nel catalogo

Il 23 dicembre la prova locale test-bkl050-catalog-refresh.cjs ha superato sei combinazioni di motore e larghezza. Chrome, Firefox e WebKit hanno eseguito 24 richieste simulate per configurazione a 390 e 1440 pixel. Verificati pausa, errore automatico tardivo, errore esplicito, ripresa e conservazione del focus. Anche test-session-catalog-consistency.cjs con e senza --projection ha superato le prove sui tre motori.

Servire la build strict in locale, impostare DSG_TEST_BASE_URL e DSG_ENGINE, poi eseguire node .github/scripts/test-bkl050-catalog-refresh.cjs. [Risultati](evidence/BKL-050-CATALOG-PAUSE-2026-12-23.json).


## Ripristino del titolo F9

Su build strict locale il 23 dicembre Chrome, Firefox e WebKit hanno superato la sequenza di scadenza, ripristino, nuova pubblicazione e spostamento volontario sul pulsante di pausa. Verificati anche la selezione del filtro e il ritiro dei dati scaduti in pausa. Nessuna modifica alle regole meteo.

Con DSG_TEST_BASE_URL locale e DSG_ENGINE impostato per ogni motore eseguire node .github/scripts/test-immersive-planner-refresh.cjs. Per il controllo delle regole eseguire node .github/scripts/test-observation-planner-f9-consumer.mjs. [Risultati](evidence/BKL-050-PLANNER-FOCUS-2026-12-23.json).


## Codifica della previsione F9

Il 23 dicembre Chrome manteneva i risultati dopo una risposta con byte 0xff in una stringa JSON. Chrome, Firefox e WebKit ora rimuovono i risultati, mostrano un messaggio di errore e impostano il cielo su sconosciuto. Una risposta valida al ritorno sulla pagina ripristina i controlli. La prova usa dati simulati e non documenta un incidente del fornitore.

Su build strict locale eseguire node .github/scripts/test-immersive-planner-refresh.cjs con DSG_TEST_BASE_URL e DSG_ENGINE per ciascun motore. Il test Node test-observation-planner-f9-consumer.mjs controlla separatamente le regole meteo con un lettore simulato. [Evidenza](evidence/BKL-050-PLANNER-UTF8-2026-12-23.json).


## Codifica delle tre fonti scientifiche

Il 23 dicembre Chrome a 390 px non segnalava il byte 0xff nella proiezione simulata. Severità Minor per questo caso riprodotto, poiché la seconda occorrenza della chiave ripristina il valore originale e i punteggi non cambiano. Il controllo della codifica precede ora le verifiche di coerenza.

Su build strict locale eseguire node .github/scripts/test-bkl050-quality-refresh.cjs con DSG_TEST_BASE_URL e DSG_ENGINE per ciascun motore. Proiezione, catalogo e rapporto F5 alterati separatamente a 390 e 1440 px in Chrome, Firefox e WebKit. In 18 casi su 18 schede e grafico scompaiono e il focus passa al messaggio, poi torna alla ricerca quando i dati validi ricompaiono. [Evidenza e rettifica](evidence/BKL-050-QUALITY-UTF8-2026-12-23.json).

**Rettifica PR #1055**. Il campo base del [rapporto F9](evidence/BKL-050-PLANNER-UTF8-2026-12-23.json) riporta 77fe902df. Il test iniziale usava ac3e4e4e1, genitore di 7bbe7e900, e la PR era basata su 4ca819ca1. Il codice F9 e il test di aggiornamento coincidono tra queste due basi. Il rapporto originale resta invariato.


## Navigazione mobile e indice

Eseguire node .github/scripts/test-bkl050-home-keyboard.cjs con DSG_TEST_BASE_URL alla radice della build strict locale e DSG_ENGINE impostato a chromium, firefox o webkit. Per Chrome impostare anche DSG_BROWSER_CHANNEL=chrome. A 320 e 390 pixel si verificano apertura, stato espanso, passaggio a Mission Control, ritorno e chiusura. A 390 pixel si aggiungono un secondo sottomenu e l'indice del backlog. Il test controlla il focus e verifica che al centro del comando si trovi il comando stesso o un suo discendente. Restano separati i controlli con puntatore senza script. [Evidenza](evidence/BKL-050-MENU-KEYBOARD-2026-12-23.json).

La [prima regressione CI](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/51338964987) ha rilevato una perdita intermittente di focus nella ricerca. Riprodotta in Chrome tra 960 e 1024 pixel, quando il focus lasciava la regione di ricerca prima del cambio di layout. Il recupero interviene solo se manca una destinazione e il focus resta sul corpo della pagina. Dopo la correzione, test-bkl050-search-return.cjs superato nei tre motori locali e cinque ripetizioni con tracciamento in Chrome. Timeout invariato.


## Cambio di layout del menu

Eseguire lo stesso test da tastiera della home con JavaScript attivo. Partire da 320 pixel nella home con pannello aperto e da 390 nel backlog con pannello chiuso e focus sul comando. Passare a 1440 pixel e tornare alla larghezza iniziale. Verificare che il link Home visibile abbia il focus in entrambi i layout, che il menu resti chiuso e che Invio ed Esc consentano di riaprirlo e richiuderlo. Prove locali nei tre motori con viewport emulate. [Evidenza](evidence/BKL-050-MENU-RESIZE-2026-12-23.json).


## Storico meteo su emulatore Android

Caso Q3-ANDROID-01. Emulatore Android 15, 720 per 1280 pixel, lingua italiana, schermate Compose del candidato con risposte simulate. Scegliere sette notti fino al 19 dicembre, passare a 30 e tornare a sette. Selezionare Temperatura e toccare la terza notte. Con i pulsanti verificare la sequenza 15, 14, 15, 16, 15 dicembre. Con Tab raggiungere Notte successiva e premere Invio, poi freccia su e Invio. Devono risultare il 16 con misure e il 15 senza dati. [Esiti del percorso](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#notti-mancanti-nello-storico-android).


## Persistenza Android con rete reale

Il lettore del candidato ha caricato 33 notti al primo avvio offline e 282 dopo la connessione HTTPS. Un processo nuovo, senza rete, ha riletto le 282 notti dalla cache Android. [Prova su API 35](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#catalogo-android-via-https). Il percorso visivo precedente usava risposte simulate. Restano da provare interfaccia e aggiornamento sul dispositivo fisico.


## Verifica APK e AAB

Il 23 dicembre 2026 la verifica della versione 0.2.15 (17) ha rilevato gli stessi dati nel sorgente, nell'APK e nell'AAB locali. Manca rain_condition su 33 notti e sei presentano ulteriori differenze. Il 14 agosto la massima risulta 999 invece di 36,8 gradi. Il 7 settembre la minima risulta 0 invece di 21,1.

Nella copia isolata i cinque file corretti portano tutte le 33 notti incluse in linea con il riferimento di 282 notti. Verificata anche l'identità dei byte del JSON tra sorgente e pacchetti. Il 15 dicembre rimane escluso in attesa di dati validi (Q3-WX-01).

Per ripetere il confronto eseguire dalla radice del manuale `python .github/scripts/audit-bkl050-weather-asset.py PACCHETTO CATALOGO.json` separatamente su APK e AAB, con il riferimento identificato dal digest nelle evidenze. Usare `python .github/scripts/test-bkl050-weather-asset.py` per i cinque test del verificatore.

La build isolata conserva ottimizzazione e riduzione delle risorse, senza firma. Superati 14 test JVM in ciascuna variante debug e release. Restano da verificare integrazione nel progetto Android, esecuzione della release su dispositivo fisico e versione distribuita su Google Play. Nessuna pubblicazione effettuata.

[Evidenze](evidence/BKL-050-ANDROID-PACKAGES-2026-12-23.json)


## Sottomenu mobili nelle pagine interne

PR #1098 integrata e verificata su Pages. Q4, Q5 e Q6. Layout mobile rinviato per i soli sottomenu chiusi su Roadmap, Analytics e Stato. Prove comparative locali e nove verifiche da tastiera. INP reale e Q10 aperti. [Metodo e risultati](BKL-050-PERFORMANCE-ASSESSMENT-2026-12-17.md#sottomenu-mobili-nelle-pagine-interne)


## Ritorno del focus nel menu su schermi bassi

PR #1099 integrata e verificata su Pages. Q5, Q6 e Q8. Corretto il ritorno del focus fuori schermo nel menu mobile. Superate 27 prove automatiche e aggiunti nove casi Chromium alla CI. Q10 aperta. [Metodo e risultati](BKL-050-WCAG-PROTOCOL-2026-12-17.md#ritorno-del-focus-nel-menu-su-schermi-bassi)


## Passaggio dal puntatore alla tastiera

PR #1102 integrata e verificata su Pages dopo il deploy successivo. Q5, Q6 e Q8. Focus del menu mobile sincronizzato anche con il puntatore. Nove prove miste e 27 da tastiera superate. Q10 aperta. [Metodo e risultati](BKL-050-WCAG-PROTOCOL-2026-12-17.md#passaggio-dal-puntatore-alla-tastiera)


## Navigazione iniziale di Analytics

Il 24 dicembre WebKit ha segnalato una notifica ResizeObserver non consegnata in [7 visite pubbliche su 12](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1118#issuecomment-8029551168). A 390 px il primo valore osservato per il contenuto principale era circa 4.446 px. Dopo l'inserimento del percorso e delle schede di navigazione raggiungeva 4.806 px. Il documento si stabilizzava senza errori di tastiera. Severità Minor.

Solo nell'indice Analytics, page-enhancements.js inserisce ora i due blocchi appena trova il markup disponibile. L'inizializzazione ordinaria rimane attiva e controlla la presenza dei blocchi per evitare duplicati. Nessun filtro sulle notifiche del browser.

[Confronto locale](evidence/BKL-050-ANALYTICS-LAYOUT-2026-12-24.json) con 320, 390 e 768 px di larghezza e 844 px di altezza. Due visite per variante e dimensione in ciascun browser, in ordine ABBA. WebKit passa da tre avvisi su sei a zero su sei. Chrome e Firefox non hanno mostrato avvisi. Markup dei due blocchi identico e focus ripristinato dopo la chiusura del menu in 36 visite. Resta il collaudo Safari su dispositivo fisico.

Con Playwright e DSG_TEST_BASE_URL impostato sulla radice della build eseguire node .github/scripts/test-bkl050-script-preload.cjs. La prova verifica che entrambi i blocchi siano presenti all'inizio di DOMContentLoaded e invariati dopo il caricamento. Qualsiasi errore di pagina fa fallire la prova, compreso l'avviso WebKit precedentemente tollerato.


## Navigazione della Mappa del 27 dicembre 2026

A 390 per 844 pixel WebKit ha segnalato ResizeObserver prima dell'apertura manuale del menu. Il contenuto principale passava da 3721 a 4072 pixel. Nella stessa build, con lo script precedente, errore in una visita su otto senza precaricamento e tre su otto con precaricamento. Anticipando la navigazione prima della misura iniziale, zero su otto per variante. Con il percorso anche nel markup e il precaricamento attivo, altre otto visite senza errori. Nessun filtro sulle eccezioni. Il risultato non esclude ricorrenze su dispositivi fisici.

Con DSG_TEST_BASE_URL alla radice locale della build strict eseguire node .github/scripts/test-bkl050-script-preload.cjs. Superati 18 casi su sei pagine in Chrome, Firefox e WebKit. Sulla Mappa verifica percorso iniziale, destinazione Home, stabilità dei due blocchi di navigazione tra DOMContentLoaded e load, script richiesti una sola volta e interazione con menu ed Escape. [Campioni](evidence/BKL-050-MAP-LAYOUT-2026-12-27.json).


## Q3-SKY-03, fonte del campo di archivio, 31 dicembre 2026

Su Pages f4ddf83dc, Chrome con il solo script Aladin bloccato ha ricevuto da STScI un GIF 3564 per 3571, HTTP 200, per NGC 281. In una seconda visita con Aladin bloccato e risposta STScI 503 simulata, il servizio reale CDS ha restituito un JPEG 800 per 800, HTTP 200, con campo di 1,5 gradi. Il precedente ERR_BLOCKED_BY_ORB rimane intermittente e la causa non è accertata.

Difetto Minor riprodotto localmente con STScI 503 e risposta CDS trattenuta. Durante il secondo tentativo la nota attribuiva il campo a STScI con FOV di 1 grado. La correzione indica il caricamento della nuova sessione, poi pubblica la fonte e il FOV della risorsa caricata insieme al testo alternativo. Restano invariati ordine STScI, CDS, CDS secondario, parametri J2000, precedenza della vista interattiva e dati della sessione.

Regressione in test-latest-observation.cjs con risposte controllate e immagini locali. Il test copre anche il passaggio a CDS secondario, il fallimento di tutti i servizi e il ritorno alla mappa interattiva. Restano da verificare la disponibilità continuativa dei fornitori e i dispositivi fisici.


## Firefox e prima lettura della Home, 1 gennaio 2027

[Q5-UIA-START-01](BKL-050-WCAG-MATRIX-2026-12-17.md#prima-lettura-di-firefox-su-windows-1-gennaio-2027) resta aperto. Le letture UIA iniziali possono essere parziali anche quando il DOM contiene tutte le voci. Distinguere il primo annuncio dalla navigazione successiva nella verifica manuale.


## Matrice dei sei percorsi, 1 gennaio 2027

[Esiti dei 132 casi](evidence/BKL-050-BROWSER-EXTENDED-2027-01-01.json){tabindex="0"}. Build locale strict della revisione 71bcb62b3 su Windows con richieste esterne bloccate. Due esecuzioni, stessi 132 casi distinti per esecuzione. Chrome 159.0.8154.113 copre 48 casi, Edge 159.0.4402.78 ne copre 24, Firefox Playwright 153.0 ne copre 24 e WebKit 26.5 ne copre 36. I due JSON prima dei metadati hanno SHA-256 1c4f2482e5c787f4d79450c5f441ecc3272444e8fe5a9543304cb96a2940b970.

Tutte le pagine rispondono 200, con titolo e tema previsti, navigazione presente nel DOM e larghezza del documento uguale a quella della finestra. Nessun errore di pagina osservato nella finestra di misura. Q6-WK-01 resta aperto per la natura intermittente del rilievo. ADB non rileva dispositivi connessi. Restano da verificare Safari e dispositivi fisici.

Il comando completo ora controlla il risultato e termina con errore se manca un caso o un profilo non esiste. Le esecuzioni mirate restano diagnostiche. Per verificare un risultato salvato usare il secondo comando. La CI esegue il terzo comando sui dati registrati, senza simulare la presenza dei quattro browser Windows sul runner.

~~~
node .github/scripts/audit-bkl050-compatibility.cjs SITE MATRIX.json
node .github/scripts/check-bkl050-compatibility.cjs MATRIX.json
node .github/scripts/test-bkl050-compatibility.cjs
~~~

Verificati 13 casi negativi, inclusi il precedente avviso ResizeObserver, il risultato parziale di 72 casi e un duplicato a totale invariato. Verificato separatamente il rifiuto di un filtro senza browser corrispondente.


## Testata con testo al 200%, 1 gennaio 2027

Q5 e Q6. [Misure prima e dopo](evidence/BKL-050-HEADER-SCALE-2027-01-01.json){tabindex="0"}. Difetto riprodotto sul report del 14 luglio. A 320 pixel e dimensione del carattere radice da 20 a 40 pixel la pagina arrivava a 400. Il centro di Cerca era fuori schermo in Chrome, Firefox e WebKit. Le prove iniziali si fermano al primo errore. Riducendo il solo spazio orizzontale delle icone emergono due ulteriori cause di scorrimento. Gli undici intervalli della griglia Home occupano 396 pixel e il codice del percorso del manifest raggiunge 330 pixel in Chrome.

La testata ripartisce lo spazio libero fra i tre comandi. Su schermi stretti la Home usa una colonna e consente il ritorno a capo nei pulsanti. I percorsi nei report possono andare a capo entro la lista. Il test test-bkl050-header-scale.cjs controlla Home e report a 320, 390 e 400 pixel al 100% e al 200%. Superati 36 casi in tre browser, inclusi apertura di Cerca, ritorno con Escape e scorrimento della tabella a 320 pixel con carattere raddoppiato. Verifica locale aggiuntiva sui 27 report per browser a 320 pixel e testo al 200%. Nessuno scorrimento orizzontale della pagina e ultima intestazione raggiungibile con sei pressioni della freccia destra.

WebKit 26.5, audit-bkl050-report-resize.cjs e audit-bkl050-webkit-resize.cjs. Prima e dopo la correzione, dodici aperture per pagina senza avvisi sul report e sulla Home. Q6-WK-01 rimane intermittente. Le misure usano profili sintetici e non attestano Safari fisico.


## Testo al 200% nelle pagine prioritarie, 2 gennaio 2027

[Confronto delle larghezze](evidence/BKL-050-PRIORITY-SCALE-2027-01-02.json){tabindex="0"}. Build locale strict. Status, Roadmap, Analytics, Mission Control e Observation Planner in Chrome, Firefox e WebKit a 320 e 390 pixel, carattere radice normale e raddoppiato. Su 60 combinazioni lo scorrimento orizzontale della pagina passa da 3 a 0. A 320 pixel con carattere raddoppiato, Status arrivava a 330 in Chrome e il Planner a 334 in Chrome e 336 in Firefox.

Il nome del campo in Status ora va a capo. I tre filtri del Planner si adattano alla colonna. Se il contenitore del setup non supera 320 pixel, una riga di testo mostra la selezione completa e segue i cambi di opzione. La riga aggiunta ha aria-hidden per lasciare al controllo nativo nome e valore accessibili. Su colonne maggiori il test confronta la larghezza del selettore con quella naturale.

Eseguire test-bkl050-priority-scale.cjs con DSG_TEST_BASE_URL alla radice della build e DSG_ENGINE per ciascun motore. Il Planner usa la proiezione F9 del repository alla sua data di generazione. Verificati entrambi i setup e il nome accessibile del controllo. Superati anche il test del consumatore F9 e 21 controlli di precaricamento. Le prove non attestano una previsione corrente o la resa su dispositivi fisici.


## Planner e UI Automation, 2 gennaio 2027

[Notifiche Windows del Planner](BKL-050-WCAG-MATRIX-2026-12-17.md#eventi-windows-del-planner-2-gennaio-2027). Chrome ed Edge inviano un evento per transizione, Firefox due. Nessun nuovo evento al secondo errore identico. Verifica vocale ancora necessaria.
