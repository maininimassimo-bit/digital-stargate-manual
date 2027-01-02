# BKL-050 — piano operativo e avvio anticipato, 17 dicembre 2026

Stato: In Progress, fase preparatoria e interventi indipendenti autorizzati dall'Owner il 17/12/2026. Baseline di lavoro `041d76258229246e9335812bfd45d0dbebc90a30`. La [milestone approvata](BKL-050-FINAL-PORTAL-QUALITY-MILESTONE-2026-09-23.md) resta ultima per acceptance. Dipendenze BKL-046 e BKL-051 attive; BKL-043 F4 OPEN, F5 Planned con preparazione in PR #672; BKL-049 P6 accettata nei limiti. Nessuna modifica di altre milestone, Safety Authority, PixInsight o apparatus runtime.

## Stato al 2 gennaio 2027

**Fase preparatoria in corso.** La [PR #1473](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1473) conclude l'incremento 335. Il conteggio degli incrementi misura le consegne. I pacchetti hanno pesi diversi e le prove integrate dipendono dalla versione finale del portale.

| Pacchetto | Evidenza disponibile | Per completare |
|---|---|---|
| Q1 in corso | [Inventario e baseline](BKL-050-AUDIT-BASELINE-2026-12-17.md) | Aggiornare pagine, servizi e dipendenze sul candidato finale |
| Q2 in corso | [Campioni HTTP e controlli di sicurezza](BKL-050-SECURITY-ASSESSMENT-2026-12-17.md) | Proseguire il monitoraggio delle sei pagine e delle quattro fonti JSON, decidere le policy infrastrutturali e verificare gli header pubblici |
| Q3 in corso | [Dati dinamici, integrità e ripresa](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md) | Risolvere Q3-RAW-01 sui 21 file storici previa decisione Owner. Recuperare la misura meteo del 15 dicembre per Q3-WX-01. Integrare e verificare Q3-ANDROID-01 su dispositivo. Verificare persistenza, provider e trasferimenti autorizzati |
| Q4 in corso | [Misure di laboratorio e ottimizzazioni](BKL-050-PERFORMANCE-ASSESSMENT-2026-12-17.md) | Concordare obiettivi e ripetere le misure mobili e desktop. Distinguere le simulazioni dai dati reali disponibili |
| Q5 in corso | [Matrice WCAG](BKL-050-WCAG-MATRIX-2026-12-17.md), [PDF](BKL-050-PDF-ASSESSMENT-2026-12-17.md) e [perimetro EAA](BKL-050-EAA-SCOPE-2026-12-17.md) | Risolvere Q5-PDF-01 sui 33 PDF pubblici (27 di sessione, 4 LTE e 2 UPS). Completare prove manuali con lettore di schermo e valutazione EAA separata |
| Q6 in corso | [Compatibilità e percorsi utente](BKL-050-COMPATIBILITY-ASSESSMENT-2026-12-17.md) | Completare la matrice su dispositivi fisici concordati e verificare i percorsi con utenti e consenso appropriato |
| Q7 in corso | [Indicizzazione, sitemap e collegamenti](BKL-050-SEO-ASSESSMENT-2026-12-17.md) | [Consultare i riferimenti alternativi](BKL-050-SEO-ASSESSMENT-2026-12-17.md#fonti-alternative){tabindex="0"}, ricontrollare sei destinazioni ancora aperte e ripetere la scansione sul sito finale |
| Q8 in corso | [Regressioni ripetibili](BKL-050-WCAG-PROTOCOL-2026-12-17.md) e [prova di trasferimento](evidence/BKL-050-PHOTO-TRANSFER-2026-12-20.json) | Rieseguire le suite pertinenti sul candidato finale e registrare gli esiti |
| Q9 progressiva | [Review e controlli della PR #1473](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1473) | Riesaminare il candidato integrato, risolvere i difetti confermati o registrare eccezioni accettate |
| Q10 in attesa | [Condizioni di chiusura](BKL-050-FINAL-PORTAL-QUALITY-MILESTONE-2026-09-23.md) | Completare le altre milestone approvate, aggiornare la baseline, verificare entrambi i temi e ottenere l'accettazione finale dell'Owner |

### Quando aggiornare la stima

La [roadmap](../data/roadmap.json) mantiene F4 attiva e F5 pianificata. Seguire il lifecycle di F4 fino alla rimozione definitiva documentata. Dopo l'accettazione di F4 resta da completare F5. In parallelo sono attive BKL-046 riaperta e BKL-051. Aggiornare la previsione dopo le verifiche di F4 e quando saranno disponibili le date delle altre dipendenze. La data di chiusura di BKL-050 resta da definire.

## Quadro iniziale del 17 dicembre 2026

| WP | Requisiti | Deliverable | Verifica / criterio di accettazione | Stato iniziale |
|---|---|---|---|---|
| Q1 | Inventario, baseline, dipendenze | Dossier e inventario HTML/servizi | Build di produzione, evidenza statica e HTTP, tracciabilità | In corso |
| Q2 | Disponibilità, header, TLS, dipendenze e privacy | Report sicurezza e mitigazioni | HTTP campionato e storico disponibile, policy verificate, regole di accesso; separare gate infrastrutturali | In corso |
| Q3 | Provenienza, freshness, fallback e fail-closed | Mappa feed e matrice | Test corrente/scaduto/mancante, no UNKNOWN->corrente; OAT autorizzato per persistenza | Da avviare |
| Q4 | LCP, INP, CLS, peso risorse e TTFB | Report performance | Misure ripetibili mobile/desktop, real-user se disponibile, obiettivi concordati | Da avviare |
| Q5 | WCAG 2.2 A/AA, documenti, temi | Matrice criteri e difetti | Automatico più manuale, tastiera, contrasto, screen reader, zoom e PDF; EAA separato | Da avviare |
| Q6 | Browser e dispositivi, UX | Matrice e percorsi | Desktop, tablet e telefono; emulazione distinta da hardware reale, task e navigazione | Da avviare |
| Q7 | Canonical, sitemap, metadata, robots e link | Crawl e difetti | Build Pages e riscontri pubblici, no esclusioni accidentali; retest delle correzioni | In corso |
| Q8 | Regressioni riutilizzabili | Suite e istruzioni | Test esistenti riusati e nuovi test per regressioni confermate; CI applicabile | In corso |
| Q9 | Governance e review | ARB/RQ ed evidenze | CI sul candidato, ARB poi RQ separate, finding risolti, merge e verifica postmerge | Progressiva |
| Q10 | Acceptance integrata finale | Dossier conclusivo | Tutte le milestone chiuse, ripetizione baseline e test, sito pubblicato e accettazione Owner | Attesa dipendenze |

## Decisioni e rischi

D01: Owner autorizza assessment, audit, test, preparazione e correzioni indipendenti anticipati. Gli interventi compatibili possono essere consegnati con i rispettivi gate senza chiudere Q10. D02: audit locale usa `mkdocs.pages.yml`, lo stesso config della CI; misure di HTTP e latenza pubblica restano campioni espliciti. D03: le verifiche di accessibilità automatiche non attestano conformità manuale. D04: ogni correzione isolata ha test pre/post, rollback revert e review; servizi runtime e policy infrastrutturali richiedono i propri gate. Rischi: sovrapposizione con milestone scientifiche, campioni insufficienti per uptime, falsi positivi SEO/accessibilità, cambiamenti in una baseline successiva; tenere branch isolato, verificare fonti, ripetere audit dopo merge e tutte le milestone.

## Verifica e avanzamento

Audit statico preliminare con `mkdocs.yml` ha prodotto 1035 HTML ma sitemap vuota e canonical assenti perché il config non contiene site_url. Non è un difetto del portale pubblicato. La baseline di produzione deve essere ricalcolata con `mkdocs.pages.yml`. HTTP GET pubblico su homepage/status/roadmap/analytics: 200, HSTS presente, CSP, X-Frame-Options, nosniff e Referrer-Policy assenti nel campione; robots.txt al percorso progetto 404. Tempi di risposta campionati 510, 220, 213, 182 ms, rispettivamente; non storico uptime. Evidenze, triage, correzioni e test saranno aggiornati per ogni incremento. Avanzamento WP iniziale: 0/10 chiusi, Q1/Q2/Q7/Q8 avviati. Q10 rimane subordinato alle altre milestone.

## Stato operativo dopo i tre incrementi pubblicati e il quarto candidato

Q1 baseline iniziale completata; Q2 report sicurezza e audit dipendenze disponibili, mitigazioni header e storico aperti; Q3 matrice sorgenti e regressioni disponibili, persistenza/continuità runtime da completare; Q4 Lighthouse baseline/retest e risparmio byte, prestazioni finali e INP aperti; Q5 matrice 55 criteri, correzioni contrasto, nome/ruolo, lingua PDF e reflow/spaziatura, verifiche manuali e struttura PDF aperte; Q6 132 casi multi-browser e 16 task, dispositivi reali e WebKit residui; Q7 16 descrizioni, sitemap e link prioritari, crawl e indicizzazione residui; Q8 suite progressive con CI e regressioni; Q9 ARB/RQ a ogni incremento e 17/17, 15/15, 18/18 post-merge dei primi tre; Q10 attesa dipendenze e Owner. [Handover aggiornato](HANDOVER_2026-12-17-BKL050.md). Il conteggio dei pacchetti definitivamente chiusi resta 1/10; gli altri avanzano con evidenze parziali, nessuna percentuale inventata per il collaudo finale.

## Settimo incremento preparatorio

PR #679 integrata con 13/13 workflow PR. Q4 interazioni sintetiche 12/12. Q5 veraPDF UA-1 su 31 PDF dopo PR #680, nessuno conforme al profilo automatico. Solo la copia sintetica corretta supera il profilo. Q10 attende le altre milestone e l'Owner. Q1–Q10 mantengono lo stato precedente, con nuove evidenze Q4/Q5/Q8.

## Ottavo incremento preparatorio

PR #681 integrata e verificata (14/14 workflow push). Q5, prova locale sui 27 report HTML. Dopo la correzione della struttura e dei metadati, 27 copie su 27 superano veraPDF UA-1. I 31 PDF pubblicati restano invariati. Q5-PDF-01 aperto, nessuna accettazione finale. [Metodo e limiti](BKL-050-PDF-ASSESSMENT-2026-12-17.md).

## Nono incremento preparatorio

PR #683 integrata e verificata (14/14 workflow push). Q3, 186/207 file RAW identici ai manifest, 21 discrepanze storiche riproducibili con CRLF. Q5, testo in ordine logico verificato su 27 copie e resa identica su 54 pagine prima e dopo la correzione dei tag. Nessuna riscrittura dei dati o dei PDF pubblicati. [Analisi RAW](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md) e [controllo PDF](BKL-050-PDF-ASSESSMENT-2026-12-17.md). Q10 resta subordinato alle dipendenze e all’accettazione Owner.

## Decimo incremento preparatorio

PR #684 integrata e verificata (14/14 workflow push). Q5, correzione della navigazione da tastiera in Esplora. Q3, ricalcolo isolato delle tre sessioni di luglio. Nessuna differenza nelle metriche tra varianti RAW a parità di orologio. Q3-RAW-01 rimane aperto per la conservazione byte per byte. [Ricalcolo Q3](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md) e [protocollo Q5](BKL-050-WCAG-PROTOCOL-2026-12-17.md). Nessuna accettazione Q10.

## Undicesimo incremento preparatorio

PR #686 integrata e verificata (15/15 workflow push). Q4, ricerca federata con campi normalizzati riutilizzabili, token compatti e rivalidazione HTTP dell’indice documentale. Risultati e filtri invariati nel confronto locale. Prestazioni sul campo ancora da verificare. [Misure e limiti](BKL-050-PERFORMANCE-ASSESSMENT-2026-12-17.md). Q10 resta subordinato alle dipendenze e al collaudo finale.

## Dodicesimo incremento preparatorio

PR #688 integrata e verificata (14/14 workflow push). Q4, lettura iniziale della roadmap condivisa fra pagina e navigazione. In Chrome locale le richieste iniziali scendono da due a una su home, centro documentazione e roadmap. Il backlog resta a una. Refresh manuale con dati nuovi verificato. Q10 aperto.

## Tredicesimo incremento preparatorio

PR #691 integrata e verificata (15/15 workflow push). Q7 e Q8, otto descrizioni specifiche nelle sezioni Osservatorio e Scienza e Analytics. Controllo esteso da 16 a 25 pagine includendo Scientific Intelligence. Restano aperte la revisione del resto del sito e la verifica di indicizzazione. Q10 aperto.

## Quattordicesimo incremento preparatorio

PR #694 integrata e verificata (22/22 workflow push). Q7 e Q8, descrizioni generate dai titoli e dalle sezioni di 797 documenti su 900 nella build locale. Restano 102 descrizioni generiche nei due gruppi e una descrizione editoriale. Indicizzazione e Q10 aperti.

## Quindicesimo incremento preparatorio

PR #695 integrata e verificata (18/18 workflow push). Q7 e Q8, descrizioni per manuale, report e guide, con testi editoriali per pagine dinamiche e storiche. Verifica della reperibilità delle due pagine di collaudo PixInsight registrata nel report SEO. Indicizzazione effettiva e Q10 aperti.

## Sedicesimo incremento preparatorio

PR #698 integrata e verificata (14/14 workflow push). Q7 e Q8, descrizioni editoriali per 39 documenti di architettura e 63 di progetto, inclusi rinvii e handover storici. Restano separati i collaudi, la pagina 404 e gli HTML autonomi. Indicizzazione e Q10 aperti.

## Diciassettesimo incremento preparatorio

PR #699 integrata e verificata (14/14 workflow push). Q7 e Q8, descrizioni specifiche per pagina di errore, collaudi P4 e P6, dashboard storica e mappa LTE. Build locale con 1.051 descrizioni distinte su 1.052 HTML. Pagina S4 preservata, indicizzazione e Q10 aperti.

## Diciottesimo incremento preparatorio

PR #700 integrata e verificata (14/14 workflow push). Q5, Q6 e Q8, collegamento di salto per le pagine senza indice, correzione del focus nascosto e della ricerca che sottraeva il focus. Verifiche con lettori di schermo e dispositivi fisici aperte. Q10 aperto.

## Diciannovesimo incremento preparatorio, 18 dicembre 2026

PR #702 integrata e verificata (15/15 workflow push). Q5 e Q8, una sola area principale su home e roadmap, nomi accessibili nella barra compatta e navigazione nascosta esclusa dal percorso assistivo. Retest automatico locale su 12 combinazioni. Lettori di schermo e Q10 aperti.

## Ventesimo incremento preparatorio, 18 dicembre 2026

PR #704 integrata e verificata (15/15 workflow push). Q5 e Q8, ruoli dei gruppi nominati, cinque link sottolineati e contrasto su home, Stato, Analytics e piè di pagina. Test di navigazione 12/12. Restano aperti contrasto manuale, prove assistive e Q10.

## Ventunesimo incremento preparatorio, 18 dicembre 2026

PR #705 integrata e verificata (14/14 workflow push). Q5 e Q8, riesaminate 244 occorrenze escluse. Su 236 testi misurabili le segnalazioni sotto soglia scendono da 23 a zero nel campione. Otto radici prive di testo diretto. Prove manuali e Q10 aperti.

## Ventiduesimo incremento preparatorio, 18 dicembre 2026

PR #707 integrata e verificata (14/14 workflow push). Q5 e Q8, focus da tastiera su cinque pagine, due larghezze e tre motori. Su 1.232 passaggi le coperture totali scendono da 86 a zero, le parziali da 69 a zero. Verifiche manuali e Q10 aperti.

## Ventitreesimo incremento preparatorio, 18 dicembre 2026

PR #708 integrata e verificata (15/15 workflow push). Q5 e Q8, accessi rapidi della mappa ampliati e dettaglio delle 20 notti SQM disponibile anche in tabella. Verificate 9 combinazioni su tre motori, dispositivi reali e Q10 aperti.

## Ventiquattresimo incremento preparatorio, 18 dicembre 2026

PR #710 integrata e verificata (13 workflow push riusciti, Pages sostitutivo 50201047718 riuscito sullo stesso commit). Q5 e Q8, corretta la selezione delle notti SQM vicine. Su 5.940 campioni, associazioni errate da 227 a zero. 180 attivazioni verificate. Dispositivi reali e Q10 aperti.

## Venticinquesimo incremento preparatorio, 18 dicembre 2026

PR #711 integrata e verificata (14/14 workflow push). Q3, Q5 e Q8, pausa e ripresa della verifica automatica in Confronto sessioni, ripristino del focus e della tabella. Sei combinazioni con orologio simulato, inclusi errori e risposta tardiva. Prove assistive e Q10 aperti.

## Ventiseiesimo incremento preparatorio, 18 dicembre 2026

PR #712 integrata e verificata (15/15 workflow push). Q3, Q5 e Q8, pausa del catalogo, aggiornamento manuale da tastiera e conservazione della sessione attiva. Sei prove con timer simulato, inclusi errore e recupero. Dispositivi reali e Q10 aperti.

## Ventisettesimo incremento preparatorio, 18 dicembre 2026

PR #713 integrata e verificata (15/15 workflow push). Q3, Q5 e Q8, pausa e ripristino di ricerca, filtro, focus, serie e sezioni nella pagina Qualità scientifica. Sei combinazioni con timer simulato. Prove assistive e Q10 aperte.

## Ventottesimo incremento preparatorio, 18 dicembre 2026

PR #714 integrata e verificata (17/17 workflow push). Q3, Q5 e Q8, Planner F9 con pausa, scadenza attiva e ripristino di filtro e focus anche durante una richiesta. Tre motori con dati simulati. Q10 aperta.

## Ventinovesimo incremento preparatorio, 18 dicembre 2026

PR #715 integrata e verificata (17/17 workflow push). Q3, Q5 e Q8, dashboard con pausa e ripristino di ricerca, selezione, focus e sezioni aperte. Tre motori verificati con aggiornamenti simulati. Q10 aperta.

## Trentesimo incremento preparatorio, 18 dicembre 2026

PR #716 integrata e verificata (14/14 workflow push). Q3, Q5 e Q8, dettaglio sessione con pausa delle verifiche e correzione di sei testi a basso contrasto. Tre motori e 15 test Node superati. Q10 aperta.

## Trentunesimo incremento preparatorio, 18 dicembre 2026

PR #717 integrata e verificata (16/16 workflow push). Q3, Q5 e Q8, Mission Control con pausa e ripristino del focus sulla stessa sessione. Tre motori e 15 test Node superati. Q10 aperta.

## Trentaduesimo incremento preparatorio, 18 dicembre 2026

PR #718 integrata e verificata (14/14 workflow push). Q3, Q5 e Q8, pausa comune per riepilogo e vista astronomica della home con aggiornamenti manuali distinti. Verifiche su tre motori. Q10 aperta.

## Trentatreesimo incremento preparatorio, 18 dicembre 2026

PR #719 integrata e verificata (14/14 workflow push). Q3, Q5 e Q8, pagina Stato con scadenza locale della telemetria anche in pausa e punteggio EAGLE vincolato ai cinque segnali correnti. Tre motori con risposte simulate. Q10 aperta.

Q5 e Q8, ricerca. Nel primo workflow della PR #720 la chiusura con Esc è fallita. Su Chrome, Firefox e WebKit il callback a 80 ms spostava il focus dopo la chiusura. Ora il campo si inizializza subito. La prova test-immersive-search-escape.cjs con orologio simulato controlla il ritorno al pulsante e il testo digitato prima degli 80 ms.

## Trentaquattresimo incremento preparatorio, 18 dicembre 2026

PR #720 integrata e verificata (15/15 workflow push). Q3 e Q8, pagina Stato con valori mancanti distinti dagli zeri nelle tabelle meteo, EAGLE e ultima sessione. Otto casi su tre motori con risposte simulate. Q10 aperta.

### Q3-NUM-01 — verifica riproducibile

Eseguire node .github/scripts/test-immersive-status-numbers.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Le risposte delle tre fonti sono simulate nella scheda, le altre origini sono bloccate. Provare anche test-immersive-instruments.cjs, test-immersive-status-expiry.cjs e node --test .github/scripts/test-eagle-health-portal-failure-injection.mjs.

Prima della correzione, null appariva come 0,00 mm/h di pioggia, 0 B di memoria disponibile e 0 frame. Ora il trattino distingue i valori mancanti, mantenendo lo zero, le temperature negative e la capacità nota anche quando manca lo spazio libero. Otto casi per motore superati. Verifiche strumentazione e scadenza superate in Chrome e 8/8 prove Node.

[Prove prima e dopo](evidence/BKL-050-STATUS-NUMBERS-2026-12-18.json)

## Trentacinquesimo incremento preparatorio, 18 dicembre 2026

PR #721 integrata e verificata (13 workflow push riusciti, rilascio sostituito da AllSky 34a5174e8 con 2/2 workflow riusciti). Q3 e Q8, coerenza tra riepilogo, vista astronomica e Stato. Tre motori verificati. Q10 aperta.

### Q3-NUM-02 — verifica riproducibile

Eseguire node .github/scripts/test-immersive-latest-consistency.cjs con Playwright, DSG_TEST_BASE_URL locale e DSG_ENGINE chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. La validazione del portale esegue il confronto sulle PR pertinenti e su avvio manuale. Test sintetici complementari in test-home-snapshot.cjs, test-latest-observation.cjs e test-immersive-status-numbers.cjs.

Con RA booleana, declinazione +91° ed epoca assente la home indicava coordinate J2000. Ora le segnala indisponibili. Se tutti i conteggi sono ignoti non li dichiara zero. Verificati anche gli zeri espliciti, dati parziali, frame frazionari, numeri negativi e recupero dal catalogo della stessa sessione. Per il 16–17 ottobre 2026 la proiezione e le tre viste concordano su 3,67 h, 22 light e RMS 0,973″ nei tre motori.

[Prove prima e dopo](evidence/BKL-050-LATEST-CONSISTENCY-2026-12-18.json)

## Trentaseiesimo incremento preparatorio, 18 dicembre 2026

PR #722 integrata e verificata (14/14 workflow push). Q3 e Q8, conservazione delle misure assenti nel generatore e controllo in sola lettura dopo il rilascio Pages. Q10 aperta.

### Q3-NUM-03 — ultima osservazione dopo il rilascio

Eseguire python dsg-analytics/tests/test_latest_observation.py e python dsg-analytics/reporter/refresh_latest_observation.py --repo-root . --check. Prima della correzione le nuove prove rilevavano conversioni a zero e troncamenti. Dopo la correzione 9/9 test superati. Confrontando selezione e contenuti con il commit df1c7526b, escluse le date di generazione, 27/27 sessioni storiche invariate.

Il workflow BKL-050 published observation consistency segue il completamento positivo del deploy sul ramo main del repository e accetta avvio manuale su main. Ricostruisce la proiezione nel checkout isolato del commit. Verifica la data di generazione senza imporre che due build avvengano allo stesso istante. Confronta il restante JSON, il catalogo e i tre script con quelli pubblicati. Controlla in Chromium sessione, ore, frame e RMS nel riepilogo, nella vista astronomica e nella pagina Stato, incluso il recupero dei campi mancanti dal catalogo nel riepilogo.

Per ripetere la verifica impostare DSG_VERIFY_DEPLOYED=1 e DSG_TEST_BASE_URL alla radice Pages con barra finale. Eseguire node .github/scripts/test-immersive-latest-consistency.cjs con Playwright. Una copia locale con un frame in più è stata respinta. Il controllo non pubblica dati e non contatta il relay.

[Prove prima e dopo](evidence/BKL-050-PUBLISHED-OBSERVATION-2026-12-18.json)

## Trentasettesimo incremento preparatorio, 18 dicembre 2026

PR #723 integrata e verificata (16/16 workflow push e verifica automatica Pages riuscita). Q4 e Q8, riduzione dei rientri HTML della navigazione primaria. Confronto di 1.054 pagine e 36 prove da tastiera. Q10 aperta.

## Trentottesimo incremento preparatorio, 18 dicembre 2026

PR #724 integrata e verificata (14/14 workflow push e confronto Pages riuscito). Q4-LH-01, rettifica delle otto etichette desktop dei report storici Lighthouse e nuova serie di 24 misure sintetiche con profili verificati. Q10 aperta.

## Trentanovesimo incremento preparatorio, 18 dicembre 2026

PR #726 integrata e verificata (14/14 workflow push e confronto Pages riuscito). Q4 e Q8, 33 misure home mobile, di cui 12 incomplete. Rinviata la modifica al caricamento degli script per risultati discordanti. Test di ricerca e inizializzazione aggiunto alla CI. Q10 aperta.

## Quarantesimo incremento preparatorio, 18 dicembre 2026

PR #729 integrata e verificata (14/14 workflow push e confronto Pages riuscito). Q3, Q4 e Q8. Riepilogo home generato dal catalogo, sette campi per 27 sessioni verificati nei tre browser. Q10 aperta.

## Quarantunesimo incremento preparatorio, 18 dicembre 2026

PR #731 integrata e verificata (20/20 workflow push e confronto Pages riuscito). Q3, Q4 e Q8. Uniformati schema e tipo di identificativo della sessione sui tre componenti. Otto prove locali sul tempo del riepilogo. Q10 aperta.

## Quarantaduesimo incremento preparatorio, 18 dicembre 2026

PR #733 integrata e verificata (14/14 workflow push e confronto Pages riuscito). Q3, Q5 e Q8. Rafforzato il confronto dei 27 report con dati normalizzati e manifest. Indice con alternativa HTML esplicita. Q10 aperta.

## Quarantatreesimo incremento preparatorio, 18 dicembre 2026

PR #735 integrata e verificata (14/14 workflow push e confronto Pages riuscito). Q5, Q6 e Q8. Scorrimento da tastiera dell’indice e nomi accessibili delle tabelle. Verificati 27 report in Chrome. Q10 aperta.

## Quarantaquattresimo incremento preparatorio, 18 dicembre 2026

PR #738 integrata e verificata (15/15 workflow push e confronto Pages riuscito). Q4, Q6 e Q8. Corretto aggiornamento della ricerca senza tasti e stabilizzata intestazione mobile. Q6-WK-01 resta aperto sui report. Q10 aperta.

## Quarantacinquesimo incremento preparatorio, 18 dicembre 2026

PR #743 integrata, pubblicazione verificata su #745. Q5, Q6 e Q8. Percorso pagina statico sui 27 report HTML, senza il simbolo del permalink. Q6-WK-01 in monitoraggio. Sul report del 14 luglio avvisi WebKit a 320 px da 12/12 a 0/12 in due serie locali. Q10 aperta.

## Quarantaseiesimo incremento preparatorio, 18 dicembre 2026

PR #747 integrata e verificata su Pages. Q5 e Q8. Corretto il titolo nel percorso dinamico, conservando il link permanente nel titolo originale. Confronto su due pagine in Chrome, Firefox e WebKit. Q10 aperta.

## Quarantasettesimo incremento preparatorio, 18 dicembre 2026

PR #749 integrata e verificata su Pages. Q5 e Q8. Tabelle HTML per i 19 profili LTE, 1539 campioni e 12474 celle verificati. Prove da tastiera 57/57 in tre motori a 320 px. Q5-PDF-01 Major e Q10 aperti.

## Quarantottesimo incremento preparatorio, 18 dicembre 2026

PR #751 integrata e verificata su Pages dopo aggiornamento previsioni. Q5 e Q8. Tre trascrizioni storiche LTE, 15 pagine, 18 tabelle, 58 collegamenti e 54 prove di scorrimento. Q5-PDF-01 Major e Q10 aperti.

## Quarantanovesimo incremento preparatorio, 18 dicembre 2026

PR #753 integrata e verificata su Pages. Q5 e Q8. Quattro prototipi LTE locali superano il profilo automatico PDF/UA-1. Verificati ordine logico, 60 link e resa di 72 pagine. Originali pubblicati invariati. Q5-PDF-01 Major e Q10 aperti.

## Cinquantesimo incremento preparatorio, 18 dicembre 2026

PR #755 integrata e verificata su Pages. Q5 e Q8. Nei 31 prototipi locali aggiunti e verificati 217 segnalibri su 126 pagine. Controllo automatico PDF/UA-1 riuscito su 31 copie. Q5-PDF-01 Major e Q10 aperti.

## Cinquantunesimo incremento preparatorio, 18 dicembre 2026

PR #757 integrata e verificata su Pages. Q5 e Q8. Scorrimento da tastiera delle tabelle standard che superano lo spazio disponibile. Verificate 38 tabelle su otto pagine LTE, 16 larghe a 320 px. Q10 aperta.

## Cinquantaduesimo incremento preparatorio, 18 dicembre 2026

PR #761 integrata e verificata su Pages. Q5 e Q8. Tabelle operative LTE con 38 nomi, 191 intestazioni di riga e 150 di colonna. Contenuto delle 875 celle verificato. Q10 aperta.

## Cinquantatreesimo incremento preparatorio, 18 dicembre 2026

PR #762 integrata e verificata su Pages. Q3 e Q8. Campo visivo coerente fra pannello e visualizzatore, recupero dopo errore durante un cambio di sessione. Q10 aperta.

## Cinquantaquattresimo incremento preparatorio, 18 dicembre 2026

PR #763 integrata e verificata su Pages. Q5, Q6 e Q8. Nomi accessibili e navigazione da tastiera delle proiezioni Aladin. Q10 aperta.

## Cinquantacinquesimo incremento preparatorio, 18 dicembre 2026

PR #766 integrata e verificata su Pages. Q2 e Q8. Disattivato il log facoltativo di avvio di Aladin per ridurre i dati inviati a terzi. Q10 aperta.

## Cinquantaseiesimo incremento preparatorio, 18 dicembre 2026

PR #769 integrata e verificata su Pages. Q4 e Q8. Avvio rapido del visore senza scaricare il campo di riserva STScI. In caso di errore il ripiego parte subito, dopo quattro secondi se il caricamento è ancora in corso. Q10 aperta.

## Cinquantasettesimo incremento preparatorio, 18 dicembre 2026

PR #770 integrata e verificata su Pages. Q4 e Q6. Confermato il caricamento attuale dell’indice dopo confronto mobile. Il rinvio alla prima ricerca ha rallentato i risultati. Q10 aperta.

## Cinquantottesimo incremento preparatorio, 18 dicembre 2026

PR #772 integrata e verificata su Pages. Q3, Q6 e Q8. Corretto il riconoscimento delle sezioni per i percorsi relativi MkDocs. Il pannello indica il numero di risultati mostrati. Q10 aperta.

## Cinquantanovesimo incremento preparatorio, 18 dicembre 2026

PR #773 integrata e verificata su Pages. Q5, Q6 e Q8. Search Center navigabile oltre i primi 50 risultati. Ripristinati focus e collegamenti alla pagina selezionata. Q10 aperta.

## Sessantesimo incremento preparatorio, 18 dicembre 2026

PR #775 integrata e verificata su Pages. Q3 e Q8. Esportazione e condivisione del Search Center vincolate ai risultati aggiornati. Q10 aperta.

## Sessantunesimo incremento preparatorio, 18 dicembre 2026

PR #777 integrata e verificata su Pages. Q2, Q7 e Q8. Controllo CI dei frammenti HTML interni e nuovo campione HTTP. Q10 aperta.

## Verifica del recupero indoor, 19 dicembre 2026

Integrazione del 19 dicembre 2026. Q3 e Q8. Il test indoor attende ogni risposta simulata prima di avanzare il tempo. Q10 aperta.

## Sessantaduesimo incremento preparatorio, 19 dicembre 2026

PR #780 integrata e verificata su Pages. Q2 e Q8. Identità e completezza di quattro pagine HTML verificate dopo il deploy. Q10 aperta.

## Sessantatreesimo incremento preparatorio, 19 dicembre 2026

PR #782 integrata e verificata su Pages. Q3, Q5 e Q8. Esteso il confronto dei rapporti ai testi e alle alternative HTML di tutti i 31 PDF storici. Q10 aperta.

## Sessantaquattresimo incremento preparatorio, 19 dicembre 2026

PR #783 integrata e verificata su Pages. Q5 e Q8. Le sette scorciatoie globali di Material si possono disattivare a fondo pagina. Prove locali superate su Chrome, Firefox e WebKit. Q10 aperta.

## Sessantacinquesimo incremento preparatorio, 19 dicembre 2026

PR #784 integrata e verificata su Pages. Q5 e Q8. Preferenza delle scorciatoie sincronizzata tra schede aperte e al ritorno nella cronologia. Prove locali superate su Chrome, Firefox e WebKit. Q10 aperta.

## Sessantaseiesimo incremento preparatorio, 19 dicembre 2026

PR #785 integrata e verificata su Pages. Q5, Q6 e Q8. Scorciatoie coerenti in 8 ritorni su 8. Quattro ripristini da cache in Chrome ed Edge e quattro caricamenti ordinari in Firefox e WebKit. Q10 aperta.

## Sessantasettesimo incremento preparatorio, 19 dicembre 2026

PR #786 integrata e verificata su Pages. Q3 e Q8. Qualità complessiva assente o non riconosciuta in Observatory Status. Stati osservati e punteggio EAGLE ora indisponibili in entrambi i casi sintetici su tre motori. Q10 aperta.

## Sessantottesimo incremento preparatorio, 19 dicembre 2026

PR #787 integrata e verificata su Pages. Q3 e Q8. Observatory Status scarta scadenze non valide e risposte superate da un aggiornamento successivo. Prove sintetiche su tre motori. Q10 aperta.

## Sessantanovesimo incremento preparatorio, 19 dicembre 2026

PR #788 integrata e verificata su Pages. Q3 e Q8. Controllo dell’orario aggregato di osservatorio ed EAGLE per pagina e canale. Recupero e indipendenza verificati su tre motori con dati simulati. Q10 aperta.

## Settantesimo incremento preparatorio, 19 dicembre 2026

PR #789 integrata e verificata su Pages. Q3 e Q8. Orari dei singoli segnali verificati separatamente. Prove simulate di cupola, CPU, temperatura indipendente e recupero su tre motori. Q10 aperta.

## Settantunesimo incremento preparatorio, 19 dicembre 2026

PR #790 integrata e verificata su Pages. Q3 e Q8. Escluso il punteggio EAGLE incoerente in sette casi simulati su tre motori. Verificati recupero e zero reale. Q10 aperta.

## Settantaduesimo incremento preparatorio, 19 dicembre 2026

PR #791 integrata e verificata su Pages. Q3 e Q8. Esportazione EAGLE offline verificata su PowerShell 5.1 e 7.6.9 in 14 scenari per versione. Distribuzione sul sistema sorgente e Q10 aperte.

## Settantatreesimo incremento preparatorio, 19 dicembre 2026

PR #792 integrata e verificata su Pages. Q3 e Q8. Finestra EAGLE a coppie temporizzate, nove casi simulati su PowerShell 5.1 e 7.6.9. Distribuzione e Q10 aperte.

## Settantaquattresimo incremento preparatorio, 19 dicembre 2026

PR #793 integrata e verificata su Pages. Q3 e Q8. Guasti simulati delle cinque sonde EAGLE, 17 passaggi dal raccoglitore alla proiezione per versione PowerShell. Distribuzione e Q10 aperte.

## Settantacinquesimo incremento preparatorio, 19 dicembre 2026

PR #794 integrata e verificata su Pages. Q3 e Q8. Validazione offline prima della pubblicazione EAGLE, 17 proiezioni e sei casi temporali per versione PowerShell. Distribuzione e Q10 aperte.

## Settantaseiesimo incremento preparatorio, 19 dicembre 2026

PR #795 integrata e verificata su Pages. Q3 e Q8. Limiti e scadenza dei tentativi di pubblicazione EAGLE e Observatory Status verificati offline in 32 prove. Distribuzione e Q10 aperte.

## Settantasettesimo incremento preparatorio, 19 dicembre 2026

PR #796 integrata e verificata su Pages. Q3 e Q8. Ricevute di pubblicazione verificate con 68 casi simulati e 12 prove HTTP locali. Distribuzione e Q10 aperte.

## Settantottesimo incremento preparatorio, 19 dicembre 2026

PR #797 integrata e verificata su Pages. Q3 e Q8. Dodici invii e riletture locali con il relay del repository, verifica di isolamento e scadenza. Distribuzione e Q10 aperte.

## Settantanovesimo incremento preparatorio, 19 dicembre 2026

PR #798 integrata e verificata su Pages. Q3 e Q8. Il relay locale conserva il campione più recente anche con invii concorrenti. Restano aperte la verifica in ambiente operativo e Q10.

## Ottantesimo incremento preparatorio, 19 dicembre 2026

PR #799 integrata e verificata su Pages. Q3 e Q8. Il relay locale distingue i reinvii identici dai conflitti sul campione corrente. Verifica operativa e Q10 aperte.

## Ottantunesimo incremento preparatorio, 19 dicembre 2026

PR #800 integrata e verificata su Pages. Q4 e Q8. Confrontate 40 visite mobili sintetiche. Template invariato. Core Web Vitals reali e Q10 aperti.

## Ottantaduesimo incremento preparatorio, 19 dicembre 2026

PR #801 integrata e verificata su Pages. Q4 e Q8. Su desktop la colonna principale delle pagine immersive riserva la larghezza finale prima del caricamento della scena. Q10 aperta.

## Ottantatreesimo incremento preparatorio, 19 dicembre 2026

PR #802 integrata e verificata su Pages. Q4 e Q8. La home ora presenta il testo prima di Allsky per evitare il salto della scena durante il caricamento. Q10 aperta.

## Ottantaquattresimo incremento preparatorio, 19 dicembre 2026

PR #803 integrata e verificata su Pages. Q5 e Q8. La pausa Allsky conserva il fotogramma visualizzato e ignora le risposte tardive su home e stato osservatorio. Q10 aperta.

## Ottantacinquesimo incremento preparatorio, 19 dicembre 2026

PR #805 integrata e verificata su Pages. Q5, Q6 e Q8. Percorso da tastiera della home verificato nei due sensi in 12 combinazioni. Safari reale e Q10 aperti.

## Ottantaseiesimo incremento preparatorio, 19 dicembre 2026

PR #806 integrata e verificata su Pages. Q3 e Q8. La testata segue il pacchetto aggiornato dalla home. Rifiutati identificativi incoerenti e percentuali fuori intervallo. Q10 aperta.

## Ottantasettesimo incremento preparatorio, 19 dicembre 2026

PR #808 integrata e verificata su Pages. Q3 e Q8. Il riepilogo della roadmap viene confrontato con gli stati delle singole voci. Q10 aperta.

## Ottantottesimo incremento preparatorio, 19 dicembre 2026

PR #810 integrata e verificata su Pages. Q5 e Q8. Numerazione verificata su 126 pagine di 31 copie PDF locali. Originali invariati, Q5-PDF-01 e Q10 aperte.

## Ottantanovesimo incremento preparatorio, 19 dicembre 2026

PR #812 integrata e verificata su Pages. Q5 e Q8. Ordine logico verificato su 31 PDF numerati locali. Resta la prova con lettore di schermo. Q5-PDF-01 e Q10 aperte.

## Novantesimo incremento preparatorio, 19 dicembre 2026

PR #814 integrata e verificata su Pages. Q5 e Q8. Chrome espone 64 tabelle nelle 31 alternative HTML pubblicate e nessun ruolo tabella nei 31 PDF locali numerati. Aggiunte indicazioni nel dossier LTE. Q5-PDF-01 e Q10 aperte.

## Novantunesimo incremento preparatorio, 19 dicembre 2026

PR #816 integrata e verificata su Pages. Q5 e Q8. Firefox conserva i livelli dei 217 titoli nei prototipi PDF. Le 2.409 intestazioni di riga sono riconosciute come tali solo nelle alternative HTML. Q5-PDF-01 e Q10 aperte.

## Novantaduesimo incremento preparatorio, 19 dicembre 2026

PR #817 integrata e verificata su Pages. Q5 e Q8. In Firefox verificati 60 link LTE con Tab e 56 passaggi inversi nelle copie PDF locali. Restano aperte le verifiche con lettori di schermo e Q10.

## Novantatreesimo incremento preparatorio, 19 dicembre 2026

PR #818 integrata e verificata su Pages. Q5 e Q8. Firefox in modalità grafica ha raggiunto 60 collegamenti LTE nelle alternative HTML sia a 390 sia a 1.280 pixel. Prove vocali e Q10 aperte.

## Novantaquattresimo incremento preparatorio, 19 dicembre 2026

PR #819 integrata e verificata su Pages. Q4, Q5 e Q8. Il tema usa i caratteri locali e il titolo mobile si adatta anche prima degli script. Q10 aperta.

## Novantacinquesimo incremento preparatorio, 19 dicembre 2026

PR #820 integrata e verificata su Pages. Q4 e Q8. La home genera 1.976 nodi di soli spazi in meno nel menu primario. Q10 aperta.


Q5, 19 dicembre. Dopo #822–824 la verifica CI ha rilevato due tabelle TerB senza nome e intestazioni di riga. Aggiunte le associazioni per cronologia SMS e consumi SIM2 senza cambiare i valori. Su otto pagine LTE, 40 tabelle controllate per motore in Chrome, Firefox e WebKit. TerB ha quattro tabelle, otto intestazioni di colonna e sedici di riga. Dopo #825 è stata aggiunta la quinta tabella TerB sui cicli SIM. Il generatore riconosce le colonne anche quando cambia l’orario del backup. Controllate ora 41 tabelle per motore, 12 intestazioni di colonna e 18 di riga su TerB. Ripetere test-bkl050-table-scroll.cjs sulla build Pages. Q10 aperta.


## Novantaseiesimo incremento preparatorio, 19 dicembre 2026

PR #821 integrata e verificata su Pages. Q5 e Q8. Esteso il controllo LTE a 84 tabelle in 15 pagine. Percorso e collegamenti LTE disponibili prima degli script. Preferenza delle scorciatoie verificata sui tre motori. Q10 aperta.


## Novantasettesimo incremento preparatorio, 19 dicembre 2026

PR #827 integrata e verificata su Pages. Q5 e Q8. Verificate 86 tabelle LTE in 16 pagine, comprese le due di H-A. Aggiunti nomi e intestazioni alle tre tabelle della dashboard anche dopo aggiornamento. Q10 aperta.


## Novantottesimo incremento preparatorio, 19 dicembre 2026

PR #829 integrata e verificata su Pages. Q3 e Q8. La dashboard conserva i dati visibili se un aggiornamento fallisce i controlli strutturali. Verificati nove casi negativi, stati vuoti espliciti e recupero. Q10 aperta.


## Novantanovesimo incremento preparatorio, 19 dicembre 2026

PR #831 integrata e verificata su Pages. Q3 e Q8. Riconciliati 21 indicatori su 27 sessioni e 696 immagini. Un frame iniziato prima del termine e salvato dopo spiega lo scarto di 600 s. Q10 aperta.


## Centesimo incremento preparatorio, 19 dicembre 2026

PR #833 integrata e verificata su Pages. Q3, Q5 e Q8. La dashboard mostra le sessioni con dati per completamento e RMS e spiega la finestra dei salvataggi. Valori invariati. Q10 aperta.


## Centunesimo incremento preparatorio, 19 dicembre 2026

PR #834 integrata e verificata su Pages. Q3, Q5 e Q8. Le schede mensili espongono ore e sessioni per mese e una percentuale leggibile. Riconciliati quattro mesi con i CSV. Q10 aperta.


## Centoduesimo incremento preparatorio, 19 dicembre 2026

PR #835 integrata e verificata su Pages. Q8 e Q9. Analytics Center evita una seconda pubblicazione su push quando le viste sono allineate. Conservati invio dopo un nuovo commit e avvio manuale. Q10 aperta.


## Incremento preparatorio 103, 19 dicembre 2026

PR #836 integrata e verificata su Pages. Q3 e Q8. Controllo di regressione sui 207 RAW storici e sui nuovi ingressi. Restano 21 file difformi rispetto ai manifest. Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 104, 19 dicembre 2026

PR #837 integrata e verificata su Pages. Q3 e Q8. Due checkout storici condividono lo stesso archivio Git. Entrambi contengono 21 copie su 21 conformi ai manifest su disco. Provenienza indipendente non dimostrata. Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 105, 19 dicembre 2026

PR #838 integrata e verificata su Pages. Q3 e Q8. Prova di recupero in repository temporaneo con 207 riscontri su 207 e rollback esatto. Su HEAD restano 21 scarti. Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 106, 19 dicembre 2026

PR #839 integrata e verificata su Pages. Q5 e Q8. Segnalibri e profili lunghi a capo nei nuovi PDF di sessione. Confrontate 54 pagine in laboratorio. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 107, 20 dicembre 2026

PR #840 integrata e verificata su Pages. Q5 e Q8. Controllate le note metodologiche di 27 coppie PDF e Markdown e la lettura dei profili su righe e pagine successive. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 108, 20 dicembre 2026

PR #841 integrata e verificata su Pages. Q4 e Q8. Sulla sola home le richieste di script locali passano da 38 a 15. DOMContentLoaded anticipato in laboratorio, nessun miglioramento dimostrato per LCP. Q10 aperta.


## Incremento preparatorio 109, 20 dicembre 2026

PR #842 integrata e verificata su Pages. Q4 e Q8. La home evita quattro fogli di stile di sezione, con 24 confronti a larghezza fissa e prove interattive su tre motori. Q10 aperta.


## Incremento preparatorio 110, 20 dicembre 2026

PR #843 integrata e verificata su Pages. Q5, Q6 e Q8. Tab raggiunge i link dei percorsi di sezione anche in WebKit nella build candidata. 6432 controlli di focus sulla home espansa. Q10 aperta.


## Incremento preparatorio 111, 20 dicembre 2026

PR #844 integrata e verificata su Pages. Q5, Q6 e Q8. Percorso da tastiera sui 54 link HTML e PDF dei report in tre motori, in entrambe le direzioni. Q5-PDF-01, Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 112, 20 dicembre 2026

PR #845 integrata e verificata su Pages. Q5, Q6 e Q8. Percorso da tastiera sui 17 link della tabella degli allegati LTE in tre motori. Q5-PDF-01, Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 113, 20 dicembre 2026

PR #846 integrata e verificata su Pages. Q5, Q6 e Q8. Percorso da tastiera sui 67 link delle quattro alternative HTML LTE in tre motori. Q5-PDF-01, Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 114, 20 dicembre 2026

PR #847 integrata e verificata su Pages. Q7 e Q8. Confronto di 1063 URL nelle due sitemap con i canonical delle pagine generate. Cinque eccezioni HTML esplicite. Q10 aperta.


## Incremento preparatorio 115, 20 dicembre 2026

PR #848 integrata e verificata su Pages. Q7 e Q8. Rimosse dalle sitemap le date di build non verificate come modifiche dei contenuti. Invariati i 1063 indirizzi e il loro ordine. Q10 aperta.


## Incremento preparatorio 116, 20 dicembre 2026

PR #849 integrata e verificata su Pages. Q7 e Q8. La ricerca interna viene confrontata con pagine canoniche e ancore HTML. Tre esclusioni LTE documentate. Q10 aperta.


## Incremento preparatorio 117, 20 dicembre 2026

PR #850 integrata e verificata su Pages. Q6, Q7 e Q8. Su 24 ricerche sintetiche la pagina attesa sale da 15 a 23 primi posti in tre motori. Q10 aperta.


## Incremento preparatorio 118, 20 dicembre 2026

PR #851 integrata e verificata su Pages. Q6, Q7 e Q8. Titoli di telemetria più descrittivi su Status, ancore invariate. Su 40 query sintetiche la pagina attesa passa da 33 a 36 primi posti per motore. Q10 aperta.


## Incremento preparatorio 119, 20 dicembre 2026

PR #852 integrata e verificata su Pages. Q4 e Q8. La home passa da 15 a 8 script locali. DOMContentLoaded anticipato in laboratorio, nessun miglioramento stabile dimostrato per LCP. Q10 aperta.


## Incremento preparatorio 120, 20 dicembre 2026

PR #853 integrata e verificata su Pages. Q4, Q5, Q6 e Q8. Ripristinata la ricerca mobile a piena altezza sotto 960 px. Dopo cinque secondi di attesa compare un collegamento alla mappa. Q10 aperta.


## Incremento preparatorio 121, 20 dicembre 2026

PR #854 integrata e verificata su Pages. Q5, Q6 e Q8. Dopo Esc la ricerca mobile restituisce il focus al pulsante Cerca. Tab salta i risultati nascosti. Q10 aperta.


## Incremento preparatorio 122, 20 dicembre 2026

PR #855 integrata e verificata su Pages. Q5, Q6 e Q8. La ricerca scorre fino al titolo del risultato selezionato con le frecce. Verificata la navigazione da tastiera al capitolo 18. Q10 aperta.


## Incremento preparatorio 123, 20 dicembre 2026

PR #856 integrata e verificata su Pages. Q2 e Q8. Su 30 esecuzioni, 27 hanno raccolto 108 risposte valide e tre sono state saltate. Ora si controlla anche il testo del titolo principale delle quattro pagine. Q10 aperta.


## Incremento preparatorio 124, 20 dicembre 2026

PR #857 integrata e verificata su Pages. Q7. Verificati 139 riferimenti GitHub distinti in 119 pagine, comprese 26 citazioni di commenti. Restano le destinazioni esterne di altri fornitori. Q10 aperta.


## Incremento preparatorio 125, 20 dicembre 2026

PR #858 integrata e verificata su Pages. Q7. Inventariate 290 destinazioni esterne, 272 controllate, 264 con risposta 200 dopo verifica dei rinvii. Otto esiti da chiarire e 18 esclusioni. Q10 aperta.


## Incremento preparatorio 126, 20 dicembre 2026

PR #859 integrata e verificata su Pages. Q7. Corretto il collegamento al Mask Editor nel capitolo 27. Verificati quattro riferimenti GitLab tramite API e documentata la rettifica alla riga 88. Q10 aperta.


## Incremento preparatorio 127, 20 dicembre 2026

PR #860 integrata e verificata su Pages. Q3, Q5 e Q8. Avviso sulle impronte RAW nei tre report HTML di luglio anche con accesso diretto. Originali invariati. Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 128, 20 dicembre 2026

PR #861 integrata e verificata su Pages. Q5, Q6 e Q8. Scorrimento da tastiera senza JavaScript per le tabelle dell’indice dei report e di dodici pagine LTE. Q10 aperta.


## Incremento preparatorio 129, 20 dicembre 2026

PR #862 integrata e verificata su Pages. Q5, Q6 e Q8. I 44 capitoli rientrano a 320 px con e senza JavaScript. Scorrimento interno per 41 tabelle larghe. Q10 aperta.


## Incremento preparatorio 130, 20 dicembre 2026

PR #863 integrata e verificata su Pages. Q5, Q6 e Q8. A 320 px senza script, controllo locale di 1068 pagine HTML in Chrome. Corrette le eccedenze delle pagine documentali e della dashboard autonoma. Q10 aperta.


## Incremento preparatorio 131, 20 dicembre 2026

PR #864 integrata e verificata su Pages. Q3, Q5 e Q8. Dashboard Analytics v3.0 identificata come archivio, collegamento alla vista corrente e valori mensili in testo. Q10 aperta.


## Incremento preparatorio 132, 20 dicembre 2026

PR #865 integrata e verificata su Pages. Q3 e Q8. Ricalcolo di luglio documentato nella dashboard, con distinzione fra durata storica e finestre di acquisizione. Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 133, 20 dicembre 2026

PR #866 integrata e verificata su Pages. Q3 e Q8. Provenienza delle durate verificata per 27 sessioni, con 20 intervalli SQM e 7 convenzionali. Indicatori invariati. Q10 aperta.


## Incremento preparatorio 134, 20 dicembre 2026

PR #867 integrata e verificata su Pages. Q3, Q5 e Q8. Aggiornamenti Analytics con percentuali incoerenti o nota sulla durata assente respinti. Q10 aperta.


## Incremento preparatorio 135, 20 dicembre 2026

PR #868 integrata e verificata su Pages. Q5 e Q8. Inventario offline dei media, diretta MJPEG e immagini Allsky. Applicabilità WCAG da confermare in esercizio. Q10 aperta.


## Incremento preparatorio 136, 20 dicembre 2026

PR #869 integrata e verificata su Pages. Q5 e Q8. Nove prove browser con immagini simulate e cinque casi di audio non valido per motore. Servizi reali e Q10 aperti.


## Incremento preparatorio 137, 20 dicembre 2026

PR #870 integrata e verificata su Pages. Q5 e Q8. Corretto il taglio delle voci di navigazione con testo al 200%. Nove prove sintetiche sulla roadmap. Q10 aperta.


## Incremento preparatorio 138, 20 dicembre 2026

PR #871 integrata e verificata su Pages. Q5 e Q8. Zoom nativo Chromium al 200%, 300% e 400% su sei pagine. Altri motori e Q10 aperti.


## Incremento preparatorio 139, 20 dicembre 2026

PR #873 integrata e verificata su Pages. Q5 e Q8. Nome completo del portale nella testata mobile e controllo dei quattro comandi a zoom elevato. Q10 aperta.


## Incremento preparatorio 140, 20 dicembre 2026

PR #874 integrata e verificata su Pages. Q5 e Q8. Titolo contestuale completo disponibile su richiesta quando abbreviato. Q10 aperta.


## Incremento preparatorio 141, 20 dicembre 2026

PR #875 integrata e verificata su Pages. Q3, Q5 e Q8. Chat di consultazione con stato accessibile, protezione dagli invii duplicati e conservazione della bozza. Q10 aperta.


## Incremento preparatorio 142, 20 dicembre 2026

PR #876 integrata e verificata su Pages. Q5 e Q8. Errori dei tre file fotografici associati ai campi e controlli prima del calcolo delle impronte. Q10 aperta.


## Incremento preparatorio 143, 20 dicembre 2026

PR #877 integrata e verificata su Pages. Q5 e Q8. Errori di provenienza, titolo e sessioni associati ai campi prima delle impronte. Q10 aperta.


## Incremento preparatorio 144, 20 dicembre 2026

PR #878 integrata e verificata su Pages. Q3, Q5 e Q8. Revisione fotografica con conferma dei diritti legata ai campi selezionati e rimozione della vista precedente. Q10 aperta.


## Incremento preparatorio 145, 20 dicembre 2026

PR #879 integrata e verificata su Pages. Q3, Q5 e Q8. Dopo un conflitto il modulo fotografico annulla la conferma e richiede di riaprire la revisione. Q10 aperta.


## Incremento preparatorio 146, 20 dicembre 2026

PR #880 integrata e verificata su Pages. Q3, Q5 e Q8. Dopo una risposta 403 il modulo fotografico rimuove i dati privati dalla vista e richiede un nuovo accesso. Q10 aperta.


## Incremento preparatorio 147, 20 dicembre 2026

PR #881 integrata e verificata su Pages. Q3, Q5 e Q8. Avviso e blocco della vista fotografica alla scadenza locale, anche al ritorno sulla pagina. Q10 aperta.


## Incremento preparatorio 148, 20 dicembre 2026

PR #882 integrata e verificata su Pages. Q3, Q5 e Q8. Il modulo fotografico gestisce il nuovo accesso richiesto durante un trasferimento o salvataggio. Q10 aperta.


## Incremento preparatorio 149, 20 dicembre 2026

PR #884 integrata e verificata su Pages. Quadro Q1-Q10 aggiornato nel piano operativo. Q1-Q8 in corso, Q9 progressiva e Q10 in attesa delle dipendenze. Restano aperti Q3-RAW-01 e Q5-PDF-01.


## Incremento preparatorio 150, 21 dicembre 2026

PR #885 integrata e verificata su Pages. Q2 e Q8. Storico di 148 GET su quattro pagine con mediana, percentile 95 e intervallo massimo fra campioni. Q10 aperta.


## Incremento preparatorio 151, 21 dicembre 2026

PR #888 integrata e verificata su Pages. Q2, Q3 e Q8. Esiti separati per i tre JSON della home e analisi del 503 del 18 dicembre. Q10 aperta.


## Incremento preparatorio 152, 21 dicembre 2026

PR #889 integrata e verificata su Pages. Q3 e Q8. Guasti isolati fra roadmap e dati scientifici nel riepilogo della home. Q10 aperta.


## Incremento preparatorio 153, 21 dicembre 2026

PR #901 integrata e verificata su Pages. Q3 e Q8. Date e ordine degli identificativi di sessione controllati in home, vista astronomica e stato. Q10 aperta.


## Incremento preparatorio 154, 21 dicembre 2026

PR #909 integrata e verificata su Pages. Q5 e Q8. Controllate le associazioni di 12.017 celle in 102 tabelle dei 31 prototipi PDF. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 155, 21 dicembre 2026

PR #912 integrata e verificata su Pages. Q5, Q6 e Q8. Windows UI Automation ha confermato valori e intestazioni di 12.017 celle nelle 31 alternative HTML. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 156, 21 dicembre 2026

PR #914 integrata e verificata su Pages. Q5, Q6 e Q8. Corretto il collegamento tra priorità e azione in Firefox. Verifica Windows su 31 alternative HTML in Chrome, Edge e Firefox. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 157, 21 dicembre 2026

PR #920 integrata e verificata su Pages. Q5, Q6 e Q8. Intestazioni esplicite per 31 celle nella dashboard e nella pagina di audit del router. Verificate 300 celle su tre browser Windows. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 158, 21 dicembre 2026

PR #923 integrata e verificata su Pages. Q5, Q6 e Q8. Isolata la doppia attivazione nel test della dashboard. Verificato il focus su 33 pagine e 78 tabelle per browser in Chrome, Firefox e WebKit. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 159, 21 dicembre 2026

PR #926 integrata e verificata su Pages. Q2 e Q8. Ricostruite 148 richieste HTML e 87 JSON del 21 dicembre, tutte HTTP 200. Otto esecuzioni saltate. Disponibilità continua non misurata. Q10 aperta.


## Incremento preparatorio 160, 21 dicembre 2026

PR #927 integrata e verificata su Pages. Q3, Q5, Q6 e Q8. La dashboard conserva i dati precedenti se le intestazioni dei target sono incoerenti. Verificato il caricamento del menu in nove combinazioni. Q10 aperta.


## Incremento preparatorio 161, 21 dicembre 2026

PR #931 integrata e verificata su Pages. Q5, Q6 e Q8. Focus conservato su Cerca durante il caricamento degli stili. Verificate 36 combinazioni su tre browser. Q10 aperta.


## Incremento preparatorio 162, 21 dicembre 2026

PR #932 integrata e verificata su Pages. Q5, Q6 e Q8. Focus conservato su Cerca durante il ridimensionamento. Nove passaggi per browser con ricerca chiusa, più regressione dei 36 casi di caricamento. Q10 aperta.


## Incremento preparatorio 163, 21 dicembre 2026

PR #934 integrata e verificata su Pages. Q4 e Q8. In 24 aperture locali con indice completo la ricerca attende soprattutto la preparazione del motore. Timeout storico di 20 secondi non riprodotto. Q10 aperta.


## Incremento preparatorio 164, 21 dicembre 2026

PR #936 integrata e verificata su Pages. Q4, Q7 e Q8. Avvio della ricerca ottimizzato su versione Material verificata. Indice e risposte equivalenti nelle prove locali su tre browser. Q10 aperta.


## Incremento preparatorio 165, 21 dicembre 2026

PR #938 integrata. Su Pages Material 9.8.3 ha conservato il worker originale. Q2, Q4, Q7 e Q8. Estesa la verifica a Material 9.8.3. HTTP 503 del riepilogo seguito da 200 in una verifica separata. Q10 aperta.


## Incremento preparatorio 166, 21 dicembre 2026

PR #940 integrata e verificata su Pages. Q2 e Q8. Storico esteso a 68 GET HTML e 51 JSON aggiuntivi, incluso un HTTP 503. Il rapporto conserva i successi e segnala il fallimento. Q10 aperta.


## Incremento preparatorio 167, 21 dicembre 2026

PR #942 integrata. Documenti verificati su Pages. Q2 e Q8. HTTP 503 sulla home alle 15:00 UTC e 200 nel controllo separato delle 15:02. Storico esteso a errori HTTP e controlli di identità HTML. Q10 aperta.


## Incremento preparatorio 168, 21 dicembre 2026

PR #944 integrata e verificata su Pages. Q2 e Q8. Diagnostica HTTP per HTML e JSON. Sette risposte pubbliche 200. Causa dei precedenti 503 ancora indeterminata. Q10 aperta.


## Incremento preparatorio 169, 21 dicembre 2026

PR #946 integrata e verificata su Pages. Q7 e Q8. Esteso il controllo ai riferimenti assoluti del progetto. Le build di verifica generano anche il riepilogo AllSky come Pages. Q10 aperta.


## Incremento preparatorio 170, 21 dicembre 2026

PR #948 integrata e verificata su Pages. Q3 e Q8. Q3-WX-01 Major. Ricalcolate le notti AllSky del 14 agosto e 7 settembre. Riepilogo del 15 dicembre escluso in attesa di dati validi. Verifica EAGLE residua. Q10 aperta.


## Incremento preparatorio 171, 21 dicembre 2026

PR #949 integrata. Catalogo verificato su Pages, 282 notti. Q3 e Q8. Recupero offline provato sul 14 agosto. Q3-WX-01 Major aperto in attesa della sorgente del 15 dicembre e delle prove EAGLE e Android. Q10 aperta.


## Incremento preparatorio 172, 21 dicembre 2026

PR #951 integrata e verificata su Pages. Q3 e Q8. Finestra AllSky dalle 19 incluse alle 06 escluse. Quattro notti riallineate, 278 invariate. Q3-WX-01 e Q10 aperte.


## Incremento preparatorio 173, 21 dicembre 2026

PR #952 integrata e verificata su Pages. Q5 e Q8. Inventario aggiornato a 33 PDF e 99 pagine. Alternativa HTML per le notifiche SMS collegata da tre capitoli. Q5-PDF-01 Major e Q10 aperte.


## Incremento preparatorio 174, 21 dicembre 2026

PR #956 integrata e verificata su Pages. Q5 e Q8. Alternativa HTML PowerWalker e VEVOR con verbale testuale scaricabile. Link sottolineati nelle due trascrizioni. Q5-PDF-01 Major e Q10 aperte.


## Incremento preparatorio 175, 21 dicembre 2026

PR #960 integrata e verificata su Pages. Q5 e Q8. Contrasto minimo dell’indice attivo scuro da 4,43 a 7,34 nelle pagine UPS. Q5-PDF-01 Major e Q10 aperte.


## Incremento preparatorio 176, 21 dicembre 2026

PR #961 integrata e verificata su Pages. Q5 e Q8. Nove tabelle UPS, 107 celle incluse 60 vuote verificate tramite Windows UI Automation. Grafia originale delle intestazioni ripristinata. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 177, 22 dicembre 2026

PR #963 integrata e verificata su Pages. Q5 e Q8. Due prototipi UPS locali superano il controllo automatico PDF/UA-1. Originali invariati. Q5-PDF-01 Major e Q10 aperte.


## Incremento preparatorio 178, 22 dicembre 2026

PR #965 integrata e verificata su Pages. Q5 e Q8. Lettori Chrome e Firefox confrontati su 33 prototipi PDF e 137 pagine. Mantenere le alternative HTML per le tabelle. Q5-PDF-01 Major e Q10 aperte.


## Incremento preparatorio 179, 22 dicembre 2026

PR #967 integrata e verificata su Pages. Q4 e Q8. Spazio sopra la navigazione riservato prima della scena su 19 pagine. Tre motori verificati. Q10 aperta.


## Incremento preparatorio 180, 22 dicembre 2026

PR #969 integrata e verificata su Pages. Q7 e Q8. Quattro descrizioni LTE nella build, 1069 descrizioni distinte su 1070 pagine. Laboratorio BKL-051 invariato. Q10 aperta.


## Incremento preparatorio 181, 22 dicembre 2026

PR #971 integrata e verificata su Pages. Q4 e Q8. CSS della home incorporato nella build, LCP mediano inferiore in tre serie locali. Misure sul campo e Q10 aperte.


## Incremento preparatorio 182, 22 dicembre 2026

PR #972 integrata e verificata su Pages. Q4 e Q8. Confronto di tre fogli di stile su HTTP/1.1 e HTTP/2. Si mantengono le richieste separate. Q10 aperta.


## Incremento preparatorio 183, 22 dicembre 2026

PR #973 integrata e verificata su Pages. Q2 e Q8. Storico esteso a timeout, letture interrotte e risposte HTML non decodificabili. Otto esecuzioni riuscite su 11, tre saltate. Q10 aperta.


## Incremento preparatorio 184, 22 dicembre 2026

PR #975 integrata e verificata su Pages. Q2, Q3 e Q8. La sonda dei tre feed rifiuta UTF-8 danneggiato. Controllate 27 sessioni su Pages. Q10 aperta.


## Incremento preparatorio 185, 22 dicembre 2026

PR #976 integrata e verificata su Pages. Q2, Q3 e Q8. Identificazione dei singoli feed prima del confronto fra le 27 sessioni. Verificati 16 scenari locali. Q10 aperta.


## Incremento preparatorio 186, 22 dicembre 2026

PR #977 integrata e verificata su Pages. Q3, Q6 e Q8. Lettura UTF-8 rigorosa dei dati scientifici su home e Stato. Verificato il recupero su tre motori. Q10 aperta.


## Incremento preparatorio 187, 22 dicembre 2026

PR #979 integrata e verificata su Pages. Q3, Q6 e Q8. Lettura UTF-8 rigorosa della roadmap su cinque pagine e tre motori, con verifica del recupero. Q10 aperta.


## Incremento preparatorio 188, 22 dicembre 2026

PR #981 integrata e verificata su Pages. Q3, Q6 e Q8. Lettura UTF-8 rigorosa su Stato per telemetria ed EAGLE. Verificati isolamento e recupero dei canali simulati su tre motori. Q10 aperta.


## Incremento preparatorio 189, 22 dicembre 2026

PR #985 integrata e verificata su Pages. Q3, Q6 e Q8. Dettaglio sessione con coordinate e RMS mancanti distinti dagli zeri reali. Q10 aperta.


## Incremento preparatorio 190, 22 dicembre 2026

PR #988 integrata e verificata su Pages. Q3, Q6 e Q8. Il catalogo controlla codifica, profilo e identificativi prima di creare gli indici. Recupero verificato su tre motori. Q10 aperta.


## Incremento preparatorio 191, 22 dicembre 2026

PR #989 integrata e verificata su Pages. Q3, Q6 e Q8. Dettaglio sessione e Mission Control verificano le date anche a ogni aggiornamento. Q10 aperta.


## Incremento preparatorio 192, 22 dicembre 2026

PR #991 integrata e verificata su Pages. Q5, Q6, Q7 e Q8. Ricontrollati otto riferimenti esterni. Aggiornata la guida LCD nella versione HTML del collaudo UPS. Q10 aperta.


## Incremento preparatorio 193, 22 dicembre 2026

PR #994 integrata e verificata su Pages. Q1, Q2, Q5 e Q8. Su 33 PDF pubblicati, 33 corrispondenze con gli originali e 33 privi di struttura. Roadmap HTTP 503 alle 04:32 UTC e 200 alle 04:39 UTC. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 194, 22 dicembre 2026

PR #1001 integrata e verificata su Pages. Q5, Q6 e Q8. Revisione 3 SMS e collaudo UPS. Verificate 113 celle HTML su tre browser e due prototipi PDF/UA-1 locali. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 195, 22 dicembre 2026

PR #1011 integrata e verificata su Pages. Q2, Q5 e Q8. Corretto un falso positivo nel confronto HTTP dei PDF. Verificate 33 copie su 33 con il controllo aggiornato. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 196, 22 dicembre 2026

PR #1014 integrata e verificata su Pages. Q5, Q6, Q7 e Q8. Tabelle del registro incidenti e della scheda EAGLE3 con intestazioni verificate su 33 celle. Descrizione specifica del registro. Q10 aperta.


## Incremento preparatorio 197, 22 dicembre 2026

PR #1016 integrata e verificata su Pages. Q3, Q6 e Q8. La pagina Stato verifica origine e versione delle proiezioni prima di mostrare le misure. Q10 aperta.


## Incremento preparatorio 198, 22 dicembre 2026

PR #1017 integrata e verificata su Pages. Q3, Q6 e Q8. La pagina Stato scarta i riepiloghi EAGLE con motivazione incoerente e verifica la fonte di riserva. Q10 aperta.


## Incremento preparatorio 199, 22 dicembre 2026

PR #1020 integrata e verificata su Pages. Q3, Q6 e Q8. Il punteggio storico richiede sette domini distinti e comparabili alla data di archivio. Q10 aperta.


## Incremento preparatorio 200, 23 dicembre 2026

PR #1024 integrata e verificata su Pages. Q5, Q7 e Q8. Descrizioni specifiche per 38 documenti ZTF e DECam. Controllati i collegamenti interni e la larghezza di 44 pagine. Q10 aperta.


## Incremento preparatorio 201, 23 dicembre 2026

PR #1041 integrata e verificata su Pages. Q7 e Q8. Corretti cinque collegamenti IRSA nella build. SIMBAD ha restituito 404 per due riferimenti a M20. Q10 aperta.


## Incremento preparatorio 202, 23 dicembre 2026

PR #1042 integrata e verificata su Pages. Q2 e Q7. Verifiche successive al 503 della roadmap, 180 letture HTML e 135 JSON riuscite. EUR-Lex raggiungibile, nove destinazioni esterne da riesaminare. Q10 aperta.


## Incremento preparatorio 203, 23 dicembre 2026

PR #1044 integrata e verificata su Pages. Q3 e Q8. Il controllo RAW verifica anche date, orari e posizione dei manifest. Restano 21 difformità storiche su 207 file. Q3-RAW-01 e Q10 aperte.


## Incremento preparatorio 204, 23 dicembre 2026

PR #1047 integrata e verificata su Pages. Q3, Q6 e Q8. La proiezione riconosce i separatori Windows dei manifest. Verificati 23 pacchetti su 27, tre incompleti e uno non valido. Q3-RAW-01 e Q10 aperte.


## Incremento preparatorio 205, 23 dicembre 2026

PR #1049 integrata e verificata su Pages. Q3, Q6 e Q8. Il catalogo distingue i manifest non validi dai pacchetti incompleti e scarta le ricevute incoerenti. Q3-RAW-01 e Q10 aperte.


## Incremento preparatorio 206, 23 dicembre 2026

PR #1050 integrata e verificata su Pages. Q2, Q3 e Q8. Il monitor confronta le ricevute pubblicate con quelle ricostruite dal commit del rilascio. Q3-RAW-01 e Q10 aperte.


## Incremento preparatorio 207, 23 dicembre 2026

PR #1051 integrata e verificata su Pages. Q5, Q6 e Q8. Durante la pausa del catalogo un errore automatico tardivo conserva le schede e il focus. Gli errori manuali restano visibili. Q10 aperta.


## Incremento preparatorio 208, 23 dicembre 2026

PR #1053 integrata e verificata su Pages. Q5, Q6 e Q8. Il planner F9 conserva il focus sul titolo al ritorno delle previsioni senza spostarlo dai controlli scelti nel frattempo. Q10 aperta.


## Incremento preparatorio 209, 23 dicembre 2026

PR #1054 integrata e verificata su Pages. Q3, Q6 e Q8. Il planner F9 ritira i risultati se la risposta contiene byte UTF-8 non validi e recupera alla successiva risposta valida. Q10 aperta.


## Incremento preparatorio 210, 23 dicembre 2026

PR #1055 integrata e verificata su Pages. Q3, Q6 e Q8. La pagina Qualità scientifica verifica la codifica delle tre fonti prima di mostrare punteggi e grafico. Rettifica della base di prova F9 nel rapporto di compatibilità. Q10 aperta.


## Incremento preparatorio 211, 23 dicembre 2026

PR #1056 integrata e verificata su Pages. Q7 e Q8. Corretti due link AAVSO nella build. Discussione ZWO raggiunta. Sette destinazioni ancora aperte e nuova verifica EUR-Lex necessaria. Q10 aperta.


## Incremento preparatorio 212, 23 dicembre 2026

PR #1058 integrata e verificata su Pages. Q2, Q3 e Q8. Il monitor verifica la data di ogni sessione del catalogo. Prima della modifica, 84 letture HTML e 73 JSON riuscite nel nuovo intervallo. Q10 aperta.


## Incremento preparatorio 213, 23 dicembre 2026

PR #1060 integrata e verificata su Pages. Q5, Q6 e Q8. Verbale SMS in testo semplice da compilare in locale, con sette prove della revisione 3.1. PDF pubblici invariati. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 214, 23 dicembre 2026

PR #1061 integrata e verificata su Pages. Q5, Q6 e Q8. Firefox raggiunge 69 link nei PDF originali. Un taglio parziale nel PDF SMS, 90 controlli superati nelle due alternative HTML. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 215, 23 dicembre 2026

PR #1062 integrata e verificata su Pages. Q5, Q6 e Q8. Ripristinato il passaggio da tastiera fra PDF e alternative HTML nei capitoli 4, 22 e 35. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 216, 23 dicembre 2026

PR #1063 integrata e verificata su Pages. Q5 e Q8. La validazione della documentazione controlla gli accessi indipendenti alle alternative HTML dei PDF. Quattordici prove sintetiche superate. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 217, 23 dicembre 2026

PR #1065 integrata e verificata su Pages. Q4, Q5 e Q8. La home mobile rinvia il layout dei sottomenu chiusi. LCP mediano in laboratorio da 3152 a 2492 ms su rete lenta simulata. Primo accesso alle sezioni più lento. Q10 aperta.


## Incremento preparatorio 218, 23 dicembre 2026

PR #1066 integrata e verificata su Pages. Q5, Q6 e Q8. Menu mobile da tastiera, ritorno dalla sezione e indice della pagina attiva. Q10 aperta.


## Incremento preparatorio 219, 23 dicembre 2026

PR #1068 integrata e verificata su Pages. Q5, Q6 e Q8. Corretto il ritorno del focus durante il cambio di layout del menu. Q10 aperta.


## Incremento preparatorio 220, 23 dicembre 2026

PR #1071 integrata e verificata su Pages. Q7 e Q8. Ripristinato il riferimento IAU nel modello di epoca, senza modificare il documento storico. Sei destinazioni ed EUR-Lex da ricontrollare. Q10 aperta.


## Incremento preparatorio 221, 23 dicembre 2026

PR #1073 integrata e verificata su Pages. Q2 e Q8. Recuperata la diagnostica della cache per le ricevute nello storico. Riuscite 76 letture HTML e 76 JSON. Q10 aperta.


## Incremento preparatorio 222, 23 dicembre 2026

PR #1074 integrata e verificata su Pages. Q3 e Q8. Controllo dei singoli campioni CloudWatcher prima delle medie e validazione delle notti prima della scrittura. Catalogo invariato, Q3-WX-01 e Q10 aperti.


## Incremento preparatorio 223, 23 dicembre 2026

PR #1079 integrata e verificata su Pages. Q3, Q6 e Q8. Q3-ANDROID-01 Major aperto. Dati meteo obsoleti offline nella copia Android 0.2.14. Candidato isolato verificato su JVM, da integrare e provare su dispositivo. Q10 aperta.


## Incremento preparatorio 224, 23 dicembre 2026

PR #1080 integrata e verificata su Pages. Q3, Q6 e Q8. Dieci scenari meteo superati due volte su emulatore Android 15. Q3-ANDROID-01 resta aperto per integrazione e prova fisica. Q10 aperta.


## Incremento preparatorio 225, 23 dicembre 2026

PR #1082 integrata e verificata su Pages. Q3, Q5, Q6 e Q8. Storico Android verificato su 12 schermate. Il candidato consente di raggiungere le notti mancanti con i pulsanti. Q3-ANDROID-01 e Q10 aperti.


## Incremento preparatorio 226, 23 dicembre 2026

PR #1084 integrata e verificata su Pages. Q3, Q6 e Q8. Lettura HTTPS reale e persistenza delle 282 notti verificate sul candidato isolato in emulatore Android 15. Q3-ANDROID-01 e Q10 aperti.


## Incremento preparatorio 227, 23 dicembre 2026

PR #1085 integrata e verificata su Pages dopo il deploy successivo. Q3, Q6 e Q8. Meteo Android 0.2.15 anomalo nei pacchetti locali. Candidato isolato conforme su 33 notti in APK e AAB. Q3-ANDROID-01 e Q10 aperti.


## Incremento preparatorio 228, 23 dicembre 2026

PR #1091 integrata e verificata su Pages dopo il deploy successivo. Q3 e Q8. Riprodotta la divergenza tra inventario e ricevuta con metriche e report. Copia del 31 agosto verificata su sette RAW. Restano 23 ricevute verificate su 27, revisione AP-014 e Q10 aperte.


## Incremento preparatorio 229, 24 dicembre 2026

PR #1093 integrata e verificata su Pages. Q3 e Q8. Il controllo di regressione rileva nuove voci fuori da raw/ nei manifest. Preservata la dichiarazione storica del 31 agosto. AP-014, Q3-RAW-01 e Q10 aperti.


## Incremento preparatorio 230, 24 dicembre 2026

PR #1095 integrata e verificata su Pages. Q2 e Q8. Storico del 23 dicembre con 92 letture HTML e 92 JSON valide. Una cancellazione documentata prima delle sonde. Disponibilà continua non dimostrata. Q10 aperta.


## Incremento preparatorio 231, 24 dicembre 2026

PR #1097 integrata e verificata su Pages. Q2 e Q8. Letture HTML anticipate rispetto al browser, storico compatibile con le cancellazioni precedenti e con esiti HTML parzialmente disponibili. Q10 aperta.


## Incremento preparatorio 232, 24 dicembre 2026

PR #1098 integrata e verificata su Pages. Q4, Q5 e Q6. Layout mobile rinviato per i soli sottomenu chiusi su Roadmap, Analytics e Stato. Prove comparative locali e nove verifiche da tastiera. INP reale e Q10 aperti.


## Incremento preparatorio 233, 24 dicembre 2026

PR #1099 integrata e verificata su Pages. Q5, Q6 e Q8. Corretto il ritorno del focus fuori schermo nel menu mobile. Superate 27 prove automatiche e aggiunti nove casi Chromium alla CI. Q10 aperta.


## Incremento preparatorio 234, 24 dicembre 2026

PR #1102 integrata e verificata su Pages dopo il deploy successivo. Q5, Q6 e Q8. Focus del menu mobile sincronizzato anche con il puntatore. Nove prove miste e 27 da tastiera superate. Q10 aperta.


## Incremento preparatorio 235, 24 dicembre 2026

PR #1104 integrata e verificata su Pages. Q5 e Q8. Confrontati testo e destinazioni dei link delle 11 pagine dei prototipi UPS con le trascrizioni HTML. Originali invariati. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 236, 24 dicembre 2026

PR #1106 integrata e verificata su Pages. Q3, Q5 e Q8. Rigenerati in laboratorio 27 report con i tre avvisi RAW di luglio. Confronto con HTML pubblico e tastiera Firefox superati. Originali invariati, Q3-RAW-01 e Q5-PDF-01 aperti.


## Incremento preparatorio 237, 24 dicembre 2026

PR #1108 integrata e verificata su Pages. Q5 e Q8. Controllate 12.474 celle dei profili LTE e 60 collegamenti nelle quattro copie di laboratorio. Verifica automatica PDF/UA-1 positiva sui 33 prototipi. Originali invariati, Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 238, 24 dicembre 2026

PR #1109 integrata e verificata su Pages. Q7. Verificati 11 collegamenti in sei pagine pubbliche. Sei destinazioni ancora aperte ed EUR-Lex intermittente. Riferimenti di recupero nel rapporto SEO. Q10 aperta.


## Incremento preparatorio 239, 24 dicembre 2026

PR #1110 integrata e verificata su Pages. Q3 e Q8. Il generatore meteo respinge quattro casi ambigui o fuori scala. Catalogo invariato su 283 notti. Q3-WX-01, Q3-ANDROID-01 e Q10 aperti.


## Incremento preparatorio 240, 24 dicembre 2026

PR #1113 integrata e verificata su Pages. Q4, Q6 e Q8. Precaricamento di 39 script su Stato, Analytics e Roadmap. DOMContentLoaded medio sotto 4,7 s nel laboratorio mobile. Avviso WebKit preesistente su Analytics. Q10 aperta.


## Incremento preparatorio 241, 24 dicembre 2026

PR #1118 integrata e verificata su Pages. Q6 e Q8. Anticipati percorso e navigazione su Analytics. Tre avvisi WebKit prima e zero dopo in 36 visite comparative. Q10 aperta.


## Incremento preparatorio 242, 24 dicembre 2026

PR #1121 integrata e verificata su Pages. Q5 e Q8. Corretti due trattini nella lettura dei prototipi UPS e LTE. Testo verificato su 137 pagine. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 243, 24 dicembre 2026

PR #1123 integrata e verificata su Pages. Q3 e Q8. Controllo comune degli input CloudWatcher per generazione e recupero. Otto righe ambigue respinte da entrambi i percorsi. Invariate 283 notti. Q3-WX-01 e Q10 aperte.


## Incremento preparatorio 244, 24 dicembre 2026

PR #1125 integrata e verificata su Pages dopo un 503 su latest-observation.js. Q2 e Q8. Storico esteso agli incidenti degli script, con esiti distinti per tre risorse. Causa del 503 aperta. Q10 aperta.


## Incremento preparatorio 245, 24 dicembre 2026

PR #1126 integrata e verificata su Pages. Q1, Q7 e Q8. Su 1117 HTML la build candidata distingue tre coppie di titoli e una coppia di descrizioni. Laboratorio isolato escluso dalla copertura delle descrizioni. Q10 aperta.


## Incremento preparatorio 246, 24 dicembre 2026

PR #1129 integrata e verificata su Pages. Q5, Q6 e Q8. Mappa BTS di Manciano con elenco testuale dei 19 collegamenti e nomi accessibili per i 20 marcatori. Prova con lettore di schermo e Q10 aperte.


## Incremento preparatorio 247, 24 dicembre 2026

PR #1131 integrata e verificata su Pages. Q5 e Q8. Tabulazione della mappa BTS in Chrome a 320 e 1280 pixel, 47 passaggi per direzione. Lettore di schermo e Q10 aperti.


## Incremento preparatorio 248, 27 dicembre 2026

PR #1133 integrata e verificata su Pages. Q7 e Q8. La build locale porta Stato dal 16° al 2° posto per telemetria AllSky. Restano aperti il ritardo intermittente in Firefox, la ricerca EAGLE Health e Q10.


## Incremento preparatorio 249, 27 dicembre 2026

PR #1174 integrata e verificata su Pages. Q5 e Q8. Le copie PDF r4 di laboratorio distinguono 2449 intestazioni di riga e 639 di colonna in Firefox. Chrome non espone tabelle. PDF ufficiali invariati, Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 250, 27 dicembre 2026

PR #1177 integrata e verificata su Pages. Q7. Testo italiano della direttiva 2019/882 verificato tramite Ufficio delle pubblicazioni UE. Restano da verificare la pagina EUR-Lex e sei destinazioni tecniche. Screening EAA e Q10 aperti.


## Incremento preparatorio 251, 27 dicembre 2026

PR #1178 integrata e verificata su Pages. Q4 e Q8. Precaricamento di 39 script su AllSky e Pianificatore. Mappa esclusa dopo errore WebKit nella variante sperimentale. Misure reali e Q10 aperte.


## Incremento preparatorio 252, 27 dicembre 2026

PR #1180 integrata e verificata su Pages. Q4 e Q8. Il Pianificatore dichiara quattro moduli ES nel documento iniziale oltre ai 39 script classici. Verificati HTML e DOM su tre motori. Mappa e Q10 aperte.


## Incremento preparatorio 253, 27 dicembre 2026

PR #1181 integrata e verificata su Pages. Q4, Q6 e Q8. Mappa con percorso HTML e navigazione anticipata. Nessun errore WebKit nelle otto visite finali. Q10 aperta.


## Incremento preparatorio 254, 27 dicembre 2026

PR #1184 integrata e verificata su Pages. Q3 e Q8. Recupero offline con verifica di date, pioggia e chiavi JSON duplicate. Catalogo di 286 notti invariato. Q3-WX-01 e Q10 aperte.


## Incremento preparatorio 255, 27 dicembre 2026

PR #1186 integrata e verificata su Pages. Q2 e Q8. Su 134 controlli eseguiti un timeout della home dopo risposte valide. Diagnostica browser aggiunta. Causa aperta e Q10 in attesa.


## Incremento preparatorio 256, 30 dicembre 2026

PR #1188 integrata e verificata su Pages. Q5 e Q8. Lotto di laboratorio r5 con trascrizione SMS revisione 3.2. Le altre 32 copie sono invariate. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 257, 30 dicembre 2026

PR #1301 integrata e verificata su Pages. Q5 e Q8. Chrome non espone tabelle nei PDF r5. Le 33 alternative HTML espongono 2449 intestazioni di riga e 12130 celle dati. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 258, 30 dicembre 2026

PR #1303 integrata e verificata su Pages. Q3 e Q8. Meteo Android, 33 notti discordanti nei due pacchetti locali della build 17 e zero nel candidato isolato. Q3-ANDROID-01 e Q10 aperte.


## Incremento preparatorio 259, 30 dicembre 2026

PR #1309 integrata e verificata su Pages. Q3 e Q8. Copertura meteo completa verificata con il fuso Europe/Rome. Catalogo invariato su 288 notti. Q3-WX-01 e Q10 aperte.


## Incremento preparatorio 260, 30 dicembre 2026

PR #1310 integrata e verificata su Pages. Q7. Su 1117 pagine nessun bersaglio interno mancante nel campione statico. Verificate 200 destinazioni GitHub del repository. Sette controlli esterni inconcludenti. Q10 aperta.


## Incremento preparatorio 261, 30 dicembre 2026

PR #1312 integrata e verificata su Pages. Q2 e Q8. Timeout home ricorrente, causa aperta. Recupero manuale se manca il modulo principale verificato su quattro browser. Q2-HOME-01 e Q10 aperte.


## Incremento preparatorio 262, 30 dicembre 2026

PR #1315 integrata e verificata su Pages. Q5 e Q8. Corrette otto intestazioni LTE nel lotto esterno r6. Verificate 12130 celle dati in Firefox. PDF pubblici invariati. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 263, 30 dicembre 2026

PR #1316 integrata e verificata su Pages. Q5 e Q8. Confronto parziale di 33 originali con r6, incluse 10935 quote LTE e 30 osservazioni di sessione. Restano 27 righe UPS da esaminare. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 264, 30 dicembre 2026

PR #1319 integrata e verificata su Pages. Q5 e Q8. Esaminate le 27 righe UPS segnalate nel lotto r6. Otto download dei verbali da tastiera verificati. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 265, 30 dicembre 2026

PR #1321 integrata e verificata su Pages. Q5 e Q8. Chrome espone 73 tabelle nelle 33 alternative HTML e nessuna nei PDF r6. Indice disponibile nel rapporto PDF. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 266, 30 dicembre 2026

PR #1322 integrata e verificata su Pages. Q4, Q7 e Q8. Rimossa la richiesta 404 della foto durante il caricamento della vista astronomica. Recupero senza coordinate verificato in quattro browser. Q10 aperta.


## Incremento preparatorio 267, 30 dicembre 2026

PR #1325 integrata e verificata su Pages. Q4 e Q8. Precaricamento dei nove script locali della homepage. Su mobile simulato il riepilogo passa da 6,78 a 5,26 s (mediane). Q10 aperta.


## Incremento preparatorio 268, 30 dicembre 2026

PR #1329 integrata e verificata su Pages. Q4 e Q8. Q4-SKY-02. Interruzione del download DSS2 quando la mappa interattiva sostituisce il ripiego. Verifiche su quattro browser. Q10 aperta.


## Incremento preparatorio 269, 31 dicembre 2026

PR #1330 integrata e verificata su Pages. Q4, Q5, Q6 e Q8. Durante la preparazione della ricerca completa si possono aprire fino a tre titoli del menu. Mappa sempre disponibile nel messaggio di attesa. Q10 aperta.


## Incremento preparatorio 270, 31 dicembre 2026

PR #1331 integrata e verificata su Pages. Q3, Q5 e Q8. Fonte e campo visivo del ripiego DSS2 dichiarati solo a immagine disponibile. Q10 aperta.


## Incremento preparatorio 271, 31 dicembre 2026

PR #1333 integrata e verificata su Pages. Q3 e Q8. Controllo della durata delle notti meteo parziali anche al cambio di ora. Catalogo invariato, 288 notti. Il 15 dicembre resta escluso senza CSV. Q10 aperta.


## Incremento preparatorio 272, 31 dicembre 2026

PR #1337 integrata e verificata su Pages. Q3 e Q8. Campioni CloudWatcher al cambio di ora verificati in Python e nei due calcoli PowerShell offline. Restano 288 notti invariate. Nessuna installazione su EAGLE. Q10 aperta.


## Incremento preparatorio 273, 31 dicembre 2026

PR #1338 integrata e verificata su Pages. Q5 e Q8. Lotto locale con 33 alternative HTML offline e 33 PDF r6. Originali pubblicati invariati. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 274, 31 dicembre 2026

PR #1339 integrata e verificata su Pages. Q5 e Q8. Windows UI Automation su 33 alternative HTML offline. Valori e intestazioni verificati per 12130 celle in Chrome, Edge e Firefox. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 275, 31 dicembre 2026

PR #1342 integrata e verificata su Pages. Q7. Verificati 11 riferimenti su sei pagine. Sei risorse identificate via web, tre con riscontro solo storico. EUR-Lex verificato anche con Chrome. Restano sei accessi diretti da confermare, incluso SIMBAD. Q10 aperta.


## Incremento preparatorio 276, 31 dicembre 2026

PR #1343 integrata e verificata su Pages. Q2 e Q8. Aggiunto controllo preliminare del modulo principale della home. Dopo il timeout 41 verifiche riuscite al primo tentativo e tre saltate nella finestra osservata. Q2-HOME-01 e Q10 aperti.


## Incremento preparatorio 277, 31 dicembre 2026

PR #1346 integrata e verificata su Pages. Q2 e Q8. Storico con tentativi separati. Su 45 esecuzioni, 41 successi iniziali, tre saltate e un timeout seguito da recupero. Q2-HOME-01 e Q10 aperti.


## Incremento preparatorio 278, 31 dicembre 2026

PR #1349 integrata e verificata su Pages. Q1 e Q7. Inventario su 1117 HTML, 1112 URL in sitemap con canonical coerente, cinque esclusioni e nessuna descrizione duplicata. Ripetere sul candidato finale. Q10 aperta.


## Incremento preparatorio 279, 31 dicembre 2026

PR #1350 integrata e verificata su Pages. Q3 e Q8. Status limita ogni lettura a sei secondi. Passaggio alla riserva verificato sui due canali in tre browser con relay sospeso. Q10 aperta.


## Incremento preparatorio 280, 31 dicembre 2026

PR #1351 integrata e verificata su Pages. Q3, Q5 e Q8. Status distingue fonte e validità per canale. Due campioni con relay attivo e snapshot_unavailable su entrambi i canali. Ripresa dei dati correnti e Q10 da verificare.


## Incremento preparatorio 281, 31 dicembre 2026

PR #1354 integrata e verificata su Pages. Q3 e Q8. Status scarta raccolte di segnali malformate prima di accettare gli orari. Sei scenari sintetici su due canali. Q3-RELAY-01 e Q10 aperti.


## Incremento preparatorio 282, 31 dicembre 2026

PR #1357 integrata e verificata su Pages. Q5 e Q8. Su Pages 33 PDF identici agli originali e 33 alternative HTML coerenti con il pacchetto di revisione. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 283, 31 dicembre 2026

PR #1360 integrata e verificata su Pages. Q5 e Q8. La build confronta 66 documenti con le copie revisionate e segnala le differenze per la revisione editoriale. Q5-PDF-01 e Q10 aperti.


## Incremento preparatorio 284, 31 dicembre 2026

PR #1362 integrata e verificata su Pages. Q3, Q4 e Q8. La home mostra roadmap e riepilogo scientifico appena ciascuna sezione supera i controlli. Le due fonti scientifiche restano vincolate. Q10 aperta.


## Incremento preparatorio 285, 31 dicembre 2026

PR #1363 integrata e verificata su Pages. Q3 e Q8. Il generatore meteo controlla entrambe le date del CSV rispetto alla sessione. Catalogo di 288 notti invariato. Q3-WX-01 e Q10 aperti.


## Incremento preparatorio 286, 31 dicembre 2026

PR #1365 integrata e verificata su Pages. Q7. Quattro riferimenti alternativi verificati per identificare tre prodotti e M20. Restano da verificare i sei accessi originali. Q10 aperta.


## Incremento preparatorio 287, 31 dicembre 2026

PR #1366 integrata e verificata su Pages. Q5 e Q8. Titoli sotto la barra fissa e quattro riferimenti raggiungibili con Tab su tre browser a due larghezze. Q10 aperta.


## Incremento preparatorio 288, 31 dicembre 2026

PR #1367 integrata e verificata su Pages. Q2, Q8 e Q10. Verifica preliminare su main con tre proiezioni pubblicate coerenti, quattro dipendenze aperte e 21 file RAW difformi. Nessuna accettazione.


## Verifica preliminare del candidato, 31 dicembre 2026

Per la procedura aggiornata consultare [Verifica dei pacchetti](#verifica-pacchetti). Il primo campione seguente documenta la versione precedente.

[Esito su f0cc00269](evidence/BKL-050-PREFLIGHT-2026-12-31.json). La roadmap indica 45 voci completate su 50 per l'intero programma. Questo conteggio non misura la percentuale di BKL-050. Restano attive BKL-046, BKL-043 e BKL-051. BKL-043-F5 resta pianificata. Il controllo include automaticamente eventuali nuove voci non completate.

Da un checkout pulito di main, con Git, Node, Python e requests, salvare l'output fuori dal repository. Il comando non cambia la roadmap.

~~~text
python .github/scripts/test-bkl050-preflight.py
python .github/scripts/audit-bkl050-preflight.py > ../preflight.json
~~~

Quattro prove sintetiche superate. Il controllo confronta main prima e dopo la raccolta, esegue i tre generatori in modalità di verifica e confronta i JSON di roadmap, stato della piattaforma scientifica e trasferimenti con Pages. Esegue anche l'audit RAW esatto, senza usare il confronto di regressione come prova di integrità.

- Codice 2 per raccolta incompleta o revisione cambiata. Ripetere sulla stessa versione pubblicata e verificata.
- Codice 1 per dipendenze aperte, differenze RAW o proiezioni pubbliche discordanti. Esito osservato per le prime due cause. Tutte le proiezioni coincidono. Su 207 RAW, 186 corrispondenze e 21 differenze riproducibili con CRLF. Resta separata una dichiarazione esterna alla cartella RAW.
- Codice 0 per assenza di rilievi nei soli controlli elencati. Il comando non interpreta eccezioni formali e non concede l'accettazione.

Prima del collaudo riprendere la matrice Q1-Q9 in apertura. Verificare anche la disponibilità della telemetria corrente per Q3-RELAY-01. Restano necessari i riscontri sui difetti, le prove sui due temi e sui dispositivi concordati, la verifica assistita, le review del candidato integrato e la decisione finale dell'Owner.


## Incremento preparatorio 289, 31 dicembre 2026

PR #1368 integrata e verificata su Pages. Q3, Q8 e Q10. Verifica preliminare in checkout pulito. Quattro JSON pubblicati coerenti, 23 pacchetti verificati su 27. Q10 in attesa.


## Verifica dei pacchetti {#verifica-pacchetti}

[Secondo campione del 31 dicembre](evidence/BKL-050-PREFLIGHT-PACKAGES-2026-12-31.json) su 798a97320. Ripetere i due comandi della verifica preliminare con Python 3.11 o successivo, requests, Node e Git. I codici 0 e 2 conservano il significato precedente. Il codice 1 comprende ora anche session_packages quando una o più ricevute non risultano verificate.

La prima versione richiedeva una proiezione locale dei trasferimenti prodotta dalla build e ignorata da Git. In un checkout nuovo la raccolta terminava con codice 2. La versione aggiornata usa in memoria lo stesso generatore di Pages, verifica roadmap e stato scientifico e confronta anche il catalogo con Pages. Non richiede una build precedente. Sette test locali superati, compresa la verifica con file mancante e poi obsoleto.

Sul checkout nuovo, senza scrivere il file dei trasferimenti, i quattro JSON pubblicati coincidono. Le ricevute del catalogo sono 23 VERIFIED, tre INCOMPLETE e una INVALID. Il perimetro di 27 sessioni con report differisce dalle 33 sessioni dell'audit RAW. Le tre ricevute di luglio e i 21 RAW difformi riguardano le stesse sessioni. Evitare il doppio conteggio. Il 31 agosto richiede una revisione distinta della dichiarazione esterna a raw/. Restano aperte le dipendenze della roadmap. Il risultato del controllo non costituisce accettazione.


## Incremento preparatorio 290, 31 dicembre 2026

PR #1370 integrata e verificata su Pages. Q3 e Q8. Promozione Git locale della copia del 31 agosto con sette RAW verificati, ripetizione e ripristino esatto. Originale INVALID, revisione AP-014 e Q10 aperte.


## Incremento preparatorio 291, 31 dicembre 2026

PR #1371 integrata e verificata su Pages. Q3 e Q8. Dichiarazione storica conservata nella copia. La promozione locale riesce ma la regressione RAW respinge lo spostamento. AP-014 e Q10 aperte.


## Incremento preparatorio 292, 31 dicembre 2026

PR #1373 integrata e verificata su Pages. Q3 e Q8. Migrazione AP-014 del 31 agosto autorizzata. Dichiarazione storica verificata, sette RAW su sette integri e 24 pacchetti verificati su 27 nella proiezione locale. Restano aperti i tre pacchetti di luglio e Q10.


## Incremento preparatorio 293, 31 dicembre 2026

PR #1374 integrata. Analytics ha rigenerato il PDF e aggiornato solo data e hash del manifest nelle metriche del 31 agosto. Verificati entrambi i riferimenti AP-014 e 594 campi. Restano aperti i tre pacchetti di luglio e Q10.


## Incremento preparatorio 294, 31 dicembre 2026

PR #1376 integrata e verificata su Pages. Q5 e Q8. PDF del 31 agosto rigenerato da Analytics, testo e resa a 144 dpi invariati su entrambe le pagine. Inventario aggiornato dopo verifica. Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 295, 31 dicembre 2026

PR #1377 integrata e verificata su Pages. Q3 e Q8. Riscontrate 6.997 righe di esposizione nei 27 log NINA di origine e verificati 31 gruppi di riepilogo. Q3-RAW-01 e Q10 aperte.


## Incremento preparatorio 296, 31 dicembre 2026

PR #1379 integrata e verificata su Pages. Q3 e Q8. Verificati 7.887 salvataggi su 46 log NINA. Tutte le 890 esclusioni sono spiegate. Q3-RAW-01 e Q10 aperte.


## Incremento preparatorio 297, 31 dicembre 2026

PR #1381 integrata e verificata su Pages. Q5, Q6 e Q8. La ricerca nella dashboard indica quante sessioni sono visibili e come recuperare una ricerca vuota. Prova vocale e Q10 aperte.


## Incremento preparatorio 298, 31 dicembre 2026

PR #1384 integrata e verificata su Pages. Q5, Q6 e Q8. Windows UI Automation riceve i tre esiti della ricerca in Chrome, Edge e Firefox. Firefox emette anche notifiche ripetute. Prova vocale e Q10 aperte.


## Incremento preparatorio 299, 1 gennaio 2027

PR #1385 integrata e verificata su Pages. Q5, Q6 e Q8. La ricerca delle sessioni verifica ogni cella separatamente per evitare corrispondenze tra colonne adiacenti. Prova vocale e Q10 aperte.


## Incremento preparatorio 300, 1 gennaio 2027

PR #1387 integrata e verificata su Pages. Q2 e Q8. Cento letture riuscite per ciascuna categoria HTML, JSON e JavaScript. Riepilogo per script con esclusione dei retry. Q2-HOME-01 e Q10 aperte.


## Incremento preparatorio 301, 1 gennaio 2027

PR #1388 integrata e verificata su Pages. Q2 e Q8. Il monitor della home distingue gli errori prima e dopo gli header e i trasferimenti completati. Q2-HOME-01 e Q10 aperte.


## Incremento preparatorio 302, 1 gennaio 2027

PR #1391 integrata e verificata su Pages. Q4 e Q8. La pagina Stato passa da 39 a 16 script precaricati. Verifiche su tre motori superate. Misure sul campo e Q10 aperte.


## Incremento preparatorio 303, 1 gennaio 2027

PR #1394 integrata e verificata su Pages. Q4 e Q8. Stato, identificativo della sessione disponibile 704 ms prima in mediana su 16 visite simulate. LCP inconcludente. Misure sul campo e Q10 aperte.


## Incremento preparatorio 304, 1 gennaio 2027

PR #1399 integrata e verificata su Pages. Q4 e Q8. Analytics, Roadmap, AllSky, Observation Planner e Mappa passano da 39 a 16 script precaricati per pagina. Misure sul campo e Q10 aperte.


## Incremento preparatorio 305, 1 gennaio 2027

PR #1400 integrata e verificata su Pages. Q7 e Q8. Cinque pagine offrono un percorso alle fonti alternative. Sei accessi diretti e Q10 aperti.


## Incremento preparatorio 306, 1 gennaio 2027

PR #1402 integrata e verificata su Pages. Q3, Q5 e Q8. Il preflight verifica anche la struttura dei PDF pubblicati e il contratto dei manifest. Q5-PDF-01 e Q10 aperte.


### Estensione del controllo preliminare

Su main pulito e aggiornato usare Python con requests e pypdf, Git e Node. Eseguire python .github/scripts/audit-bkl050-preflight.py e conservare il JSON fuori dal checkout. Le prove sintetiche si eseguono con python .github/scripts/test-bkl050-preflight.py.

Il controllo precedente segnalava dipendenze aperte, differenze RAW e tre pacchetti incompleti. Ora distingue anche le anomalie di perimetro del manifest, le copie PDF pubbliche non verificabili e gli indicatori strutturali da riesaminare. Una variazione dell'inventario PDF richiede la revisione del perimetro e produce codice 2. Il codice 1 identifica rilievi, il codice 0 indica solo l'assenza di rilievi automatici. Restano separati i difetti meteo, Android e della home, le prove manuali, i dispositivi fisici e l'accettazione Owner.


## Incremento preparatorio 307, 1 gennaio 2027

PR #1405 integrata e verificata su Pages. Q3 e Q8. Il preflight confronta anche le 288 notti pubblicate e segnala separatamente la mancanza del CSV del 15 dicembre. Q3-WX-01 e Q10 aperte.


## Incremento preparatorio 308, 1 gennaio 2027

PR #1406 integrata e verificata su Pages. Q4 e Q8. Analytics include il percorso di navigazione nel primo HTML. Resta da verificare la variazione di altezza del menu desktop. Q10 aperta.


## Incremento preparatorio 309, 1 gennaio 2027

PR #1408 integrata e verificata su Pages. Q4 e Q8. Altezza del menu stabile in 18 prove su Analytics. Superati nove percorsi di ricerca con tastiera. Restano le misure sul campo e Q10.


## Incremento preparatorio 310, 1 gennaio 2027

PR #1411 integrata e verificata su Pages. Q5 e Q8. Le schede native conservano il focus durante il caricamento del menu. Superate 75 prove sintetiche. Restano le prove manuali e Q10.


## Incremento preparatorio 311, 1 gennaio 2027

PR #1414 integrata e verificata su Pages. Q5 e Q8. Le sei voci del menu avanzato sono raggiungibili con Tab e Maiusc+Tab senza sovrapposizioni in 96 prove su Analytics. Restano le prove manuali e Q10.


## Incremento preparatorio 312, 1 gennaio 2027

PR #1416 integrata e verificata su Pages. Q5 e Q8. Il menu distingue la sezione attiva dalla pagina corrente. Superate 21 prove in tre browser. Restano le prove manuali e Q10.


## Incremento preparatorio 313, 1 gennaio 2027

PR #1419 integrata e verificata su Pages. Q5 e Q8. Windows UI Automation conferma nomi, focus e stato di 900 osservazioni di collegamenti. Firefox su Home ha richiesto una seconda lettura. Restano ascolto vocale e Q10.


## Incremento preparatorio 314, 1 gennaio 2027

PR #1421 integrata e verificata su Pages. Q5, Q6 e Q8. Su Firefox 14 prime letture UIA incomplete in 30 avvii. Tutte le seconde letture concordano con il DOM. Verificare il primo annuncio vocale. Q10 aperta.


## Incremento preparatorio 315, 1 gennaio 2027

PR #1422 integrata e verificata su Pages. Q5 e Q8. La copia LTE r7 risolve otto associazioni mancanti in Firefox su Windows. Verificate 12.130 celle nei 33 PDF di laboratorio. Originali invariati, Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 316, 1 gennaio 2027

PR #1425 integrata e verificata su Pages. Q5 e Q8. La copia LTE r8 conserva le otto azioni e corregge il nome accessibile della colonna delle priorità in Firefox e Windows. Originali invariati, Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 317, 1 gennaio 2027

PR #1427 integrata e verificata su Pages. Q5 e Q8. Le copie LTE r9 correggono gli spazi nei nomi accessibili. Verificate 12.130 celle in Firefox e Windows. Originali invariati, Q5-PDF-01 e Q10 aperte.


## Incremento preparatorio 318, 1 gennaio 2027

PR #1430 integrata e verificata su Pages. Q5 e Q8. Il pacchetto offline r9 v2 corregge le due etichette LTE e verifica 33 versioni su tre browser. Ascolto, distribuzione e Q10 aperti.


## Incremento preparatorio 319, 1 gennaio 2027

PR #1432 integrata e verificata su Pages. Q3 e Q8. Il generatore meteo verifica anno e mese dei CSV e accetta solo date JSON in cifre ASCII. Invariate 288 notti. Q3-WX-01 e Q10 aperte.


## Incremento preparatorio 320, 1 gennaio 2027

PR #1434 integrata e verificata su Pages. Q3 e Q8. La simulazione di luglio verifica 27 pacchetti su 27 e ripristina i 24 pubblici senza variazioni meteo. Q3-RAW-01 e Q10 aperte.


## Incremento preparatorio 321, 1 gennaio 2027

PR #1437 integrata e verificata su Pages. Q7 e Q8. La guida delle fonti aggiunge la scheda NASA per identificare M20 quando NED mostra solo il modulo. Restano sei verifiche dirette e Q10.


## Incremento preparatorio 322, 1 gennaio 2027

PR #1438 integrata e verificata su Pages. Q6 e Q8. Due esecuzioni complete della matrice browser superano 132 casi ciascuna. Restano le prove fisiche, Q6-WK-01 e Q10.


## Incremento preparatorio 323, 1 gennaio 2027

PR #1440 integrata e verificata su Pages. Q5, Q6 e Q8. La testata mantiene visibile Cerca con testo al 200%. Verificati 36 casi e lo scorrimento delle tabelle nei 27 report su tre browser. Prove fisiche e Q10 aperte.


## Incremento preparatorio 324, 2 gennaio 2027

PR #1443 integrata e verificata su Pages. Q5, Q6 e Q8. Status e Planner restano entro 320 pixel al 200%. Verificati 60 casi su cinque pagine. Prove fisiche e Q10 aperte.


## Incremento preparatorio 325, 2 gennaio 2027

PR #1445 integrata e verificata su Pages. Q3 e Q8. Il Planner ricalcola il campione più vicino anche se la previsione non cambia. Verificati filtri, pausa e scadenza su tre browser. Q10 aperta.


## Incremento preparatorio 326, 2 gennaio 2027

PR #1447 integrata e verificata su Pages. Q3 e Q8. La pausa del Planner blocca anche i campioni in arrivo. Verificate ripresa rapida e rimozione dei dati scaduti su tre browser. Q10 aperta.


## Incremento preparatorio 327, 2 gennaio 2027

PR #1449 integrata e verificata su Pages. Q4 e Q8. Quattro serie Lighthouse sui sei percorsi, 47 esiti completi su 48. Priorità mobili su Mission Control e Planner. Misure sul campo e Q10 aperte.


## Incremento preparatorio 328, 2 gennaio 2027

PR #1452 integrata e verificata su Pages. Q4 e Q8. Il marcatore statico riduce il blocco mediano mobile sui sei percorsi in laboratorio. LCP desktop in aumento di 19-46 ms. Q4-MOBILE-01 e collaudo sul campo aperti.


## Incremento preparatorio 329, 2 gennaio 2027

PR #1456 integrata e verificata su Pages. Q4 e Q8. Planner mobile con sottomenu chiusi. TBT mediano da 2826 a 1843 ms in laboratorio. Q4-MOBILE-01 e collaudo sul campo aperti.


## Incremento preparatorio 330, 2 gennaio 2027

PR #1458 integrata e verificata su Pages. Q4 e Q8. Mission Control mobile con sottomenu chiusi. TBT mediano da 1517 a 588 ms in laboratorio. Q4-MOBILE-01 e collaudo sul campo aperti.


## Incremento preparatorio 331, 2 gennaio 2027

PR #1461 integrata e verificata su Pages. Q3, Q5 e Q8. Il Planner comunica disponibilità e ripristino della previsione nella regione di stato. Lettura assistita e Q10 aperti.


## Incremento preparatorio 332, 2 gennaio 2027

PR #1465 integrata e verificata su Pages. Q5, Q6 e Q8. Nove prove Windows UIA del Planner su Chrome, Edge e Firefox. Doppio evento Firefox al ripristino. Lettura vocale e Q10 aperti.


## Incremento preparatorio 333, 2 gennaio 2027

PR #1467 integrata e verificata su Pages. Q2 e Q8. Monitoraggio HTML esteso a Mission Control e Planner. Due serie di sei pagine superate. Q2-HOME-01 e Q10 aperte.


## Incremento preparatorio 334, 2 gennaio 2027

PR #1469 integrata e verificata su Pages. Q3 e Q8. Il monitor del Planner distingue previsione corrente, scadenza gestita ed errore di verifica. Fornitura meteo e Q10 da verificare.


## Incremento preparatorio 335, 2 gennaio 2027

PR #1470 integrata e verificata su Pages. Q3 e Q8. Diagnosi delle ore mancanti per variabile F9. Il 2 gennaio manca il campione CLCT delle 15 UTC. Fornitura meteo e Q10 aperte.


## Incremento preparatorio 336, 2 gennaio 2027

PR #1473 integrata e verificata su Pages. Q3 e Q8. Pioggia oraria F9 calcolata su estremi distanti esattamente un’ora. Intervalli senza riferimento esclusi. Fornitura meteo e Q10 aperte.
