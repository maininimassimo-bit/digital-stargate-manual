# BKL-050 Q7 — indicizzazione e integrità dei collegamenti

Baseline successiva al secondo incremento: 1041 HTML e 1038 sitemap URL univoci; 0 titoli mancanti, 589 titoli oltre 60 caratteri come indicatore, 1021 pagine con descrizioni duplicate, 2 senza descrizione, 3 senza canonical. Nessuna immagine priva dell'attributo alt, nessuna pagina priva di lang. L'audit tiene distinta la semantica dei contenuti dalla presenza degli attributi.

## Metadati prioritari

Il primo incremento introduce descrizioni specifiche per Status, Analytics e Roadmap. Il quarto candidato aggiunge nove descrizioni a Mission Control, Observation Planner, Operations Center, Portal Map, Scientific Image Gallery, Scientific Platform, Scientific Session Catalog, Session Comparison e Session Reports. Il test permanente `test-bkl050-metadata.py` ora verifica 16 pagine, comprese home, AllSky, Documentation Center e Architecture Center, che avevano già descrizioni distinte. Build Pages strict e test metadata PASS nella prova locale. Revisionare progressivamente altre pagine e non dedurre ranking o indicizzazione dalla sola presenza di metadata.

## Canonical, sitemap e robots

- 404.html: pagina di errore esclusa dal sitemap; non richiede canonical verso una pagina valida.
- analytics/dashboard.html: HTML legacy generato da `dsg-analytics/dashboard/build_dashboard.py` del 22/07/2026, escluso dal sitemap e superato dalla dashboard dinamica autorevole; l'alias `dashboard-integrated/` esplicita la transizione. Trattare come artefatto storico, verificare politica di indicizzazione legacy senza cambiare dati storici o assegnare canonical improprio a contenuti diversi.
- scientific-transients-lab/index.html: pagina di collaudo operativo S4 BKL-051, esclusa dal sitemap; la policy di indicizzazione e qualsiasi modifica vanno coordinate con la milestone attiva. Non sono state eseguite interazioni con la pagina.
- robots.txt: risposta 404 sia all'origine github.io sia nel percorso del progetto, quindi nessuna direttiva robots osservata. L'origine è condivisa; verificare la governance prima di pubblicare una policy origin-wide. Non è stato osservato un blocco all'indicizzazione tramite robots.

## Link esterni prioritari

Estrazione degli anchor assoluti HTTP(S) dalle 16 pagine prioritarie e deduplicazione per URL senza frammento. Richieste HEAD, 7/7 HTTP 200: AllSky e sezioni pubbliche, app AllSky Pocket e documentazione Material. Nessun API, form o stream multimediale invocato. [Evidenza](evidence/BKL-050-EXTERNAL-LINKS-2026-12-17.json). Un HEAD 200 prova raggiungibilità campionata, non qualità del contenuto o disponibilità storica. Crawl locale degli anchor/asset con `verify-published-site.py` e inventario HTML con `audit-bkl050-static.py`; risultati finali da registrare dopo esecuzione.

La verifica finale deve ripetersi sulla baseline integrata, includendo link esterni sull'intero sito, metadata residui e visibilità degli URL nei motori di ricerca quando siano disponibili strumenti e autorizzazioni pertinenti.

## Inventario esteso, baseline 8e5a57219

Estrazione statica da 1.052 HTML, esclusi commenti, script e stili. Gli anchor HTTP(S) assoluti o relativi al protocollo fuori dal percorso del progetto producono 1.556 occorrenze, 367 destinazioni senza frammento su 93 host. Su 80 URL HTTPS senza query selezionati su domini di documentazione pubblica, 72 HEAD hanno restituito 200 e otto richieste GET di verifica hanno raggiunto HTTP 200 dopo sei redirect iniziali e due 404 su HEAD. Le due risposte 404 di Google Help non sono quindi classificate come link interrotti. Le altre 287 destinazioni non sono coperte da questo campione. Nessuna conclusione sulla pertinenza, sui frammenti o sulla continuità del servizio.

## Descrizioni delle pagine scientifiche

Baseline pubblica cdf018bfa. Otto GET HTTP 200, una sola descrizione distinta, identica a site_description. Difetto Q7 Minor. Le pagine interessate sono PixInsight e IA, analisi scientifiche private, dettaglio sessione, qualità dei dati, chat AI, assistente di post-elaborazione, anomalie e tendenze, prestazioni della strumentazione. Le modifiche riguardano il front matter. Scientific Intelligence aveva già un testo specifico.

Il test esteso fallisce sulla build precedente per la descrizione generica di pixinsight-pilot. Per ripetere il confronto, generare il sito con mkdocs.pages.yml ed eseguire `python .github/scripts/test-bkl050-metadata.py --site site`. Il campione di 25 pagine richiede un solo tag per pagina, descrizioni valorizzate, distinte e diverse dalla descrizione globale. Il controllo riguarda il markup. Gli snippet visualizzati dai motori, il ranking e la copertura complessiva restano da verificare separatamente.

Riscontro locale prima del riallineamento alla PR #692. Build strict e prova su 25 pagine superate. Gli otto testi coincidono con quelli previsti e i corpi Markdown sono invariati. In due build locali di 1.052 HTML, prima e dopo la modifica, la descrizione più frequente ricorre rispettivamente 1.022 e 1.014 volte. Conteggio indicativo limitato al formato standard di MkDocs nei primi 16.384 caratteri di ogni file. Tre HTML per build non corrispondono a quel formato e richiedono un controllo distinto. Il test negativo su dati sintetici respinge descrizioni mancanti, duplicate fra pagine o ripetute nella stessa pagina.

## Descrizioni dei documenti di architettura e progetto

Su 900 pagine dei due gruppi, la build di confronto del tredicesimo incremento contiene 899 descrizioni generiche e una editoriale. Nella build locale su d299f64c8 con il nuovo hook, 572 descrizioni in architecture e 225 in project sono distinte e coerenti con le intestazioni HTML. Restano 102 descrizioni generiche e una editoriale. Il conteggio riguarda queste due cartelle. Non misura ranking, snippet effettivi o copertura dell'intero portale.

Il modulo hooks/document_metadata.py opera durante la generazione MkDocs. Conserva ogni campo description esistente, anche vuoto, ed esclude le altre cartelle. Per i documenti idonei usa il titolo H1 e due o tre H2 dell'indice della pagina. La soglia locale di 170 caratteri evita il taglio di singoli titoli. I filtri scartano, fra gli altri, indirizzi web, email, indirizzi IPv4, sequenze esadecimali lunghe e markup. Non sono un controllo di riservatezza. I titoli devono già essere adatti alla pubblicazione. Nessuna deduzione automatica su approvazione o stato operativo.

Dopo la build Pages strict, eseguire `python .github/scripts/test-bkl050-document-metadata.py site` e `python .github/scripts/test-bkl050-metadata.py --site site`. Il primo controlla gli esempi sintetici, la corrispondenza con gli H1 e H2 resi, l'unicità fra descrizioni generate, la lunghezza e due pagine campione. Il secondo protegge le 25 pagine prioritarie. In caso di regressione rimuovere l'hook con un revert dell'incremento e ricostruire il sito. I documenti storici usati come sorgente restano invariati.

## Manuale, report di sessione e guide

Baseline locale su 7e337e749. In 1.052 HTML, 217 pagine usano la descrizione generale. Tre HTML autonomi non hanno un tag description (dashboard legacy, laboratorio dei transienti e mappa LTE). La build candidata riduce le descrizioni generiche a 105. Sono 102 documenti di progetto o architettura, due pagine di collaudo e la pagina 404.

L'estensione usa H1 e H2 per altri 100 documenti (43 capitoli, 27 report di sessione, 10 guide di sviluppo, 7 pagine operative, 8 note di rilascio e 5 pagine di interfaccia). Il numero di sezione decimale viene rimosso solo nei capitoli. Dodici testi editoriali in hooks/document_metadata.py coprono le altre viste selezionate, incluso lo studio LTE. Il front matter ha precedenza. Le misure delle sessioni e i dati dinamici non alimentano questi testi. Il test delle intestazioni verifica anche i percorsi editoriali e le otto cartelle. Per l'inventario complessivo eseguire `python .github/scripts/audit-bkl050-static.py --site site --output audit.json`.

### Reperibilità delle pagine di collaudo

GET pubblici su pixinsight-pilot-check/ e pixinsight-pilot-p6-check/ con HTTP 200. Entrambi gli URL risultano nella sitemap pubblicata. Nessun meta robots o header X-Robots-Tag rilevato sul campione. La direttiva not_in_nav riguarda il menu. L'indicizzazione effettiva rimane ignota. Nessuna richiesta ai servizi di prova. Per P4 la pagina descrive una verifica riservata al proprietario, per P6 documenta il collaudo concluso. Preservata la configurazione corrente in attesa di chiarire se le due pagine debbano comparire nelle ricerche. Un'eventuale esclusione dai motori non sostituisce il controllo degli accessi.

## Descrizioni delle decisioni, delle revisioni e degli handover

Baseline del quindicesimo incremento su 1.052 pagine. Fra le 105 descrizioni generiche, 39 riguardano architecture e 63 project. I 102 testi editoriali in hooks/archive_descriptions.json distinguono le pagine di rinvio dalle revisioni originali e descrivono i passaggi di consegne nel loro contesto storico. Non aggiornano lo stato operativo dei componenti citati.

L'hook usa prima il campo description del documento, poi le descrizioni editoriali e infine le sezioni idonee. Le associazioni storiche sono limitate alle due cartelle. La regressione test-bkl050-document-metadata.py verifica percorsi e testi HTML, unicità, precedenza del front matter e rifiuto di voci duplicate o non idonee. Per riprodurre il conteggio generale usare audit-bkl050-static.py dopo la build Pages strict. Verificare a parte le pagine 404 e di collaudo, la dashboard storica, il laboratorio e la mappa LTE. Il controllo dei metadati non misura la presenza nei risultati di ricerca.

Riscontro locale del sedicesimo incremento. La build strict contiene 900 descrizioni distinte su 900 documenti nelle due cartelle. Confrontando i 1.052 HTML con la baseline precedente cambiano 102 descrizioni e restano invariati titoli, lingua, canonical, numero di H1 e indicatore noindex. Tre pagine usano il testo generale (404 e due collaudi PixInsight) e tre HTML autonomi sono privi di descrizione. La verifica dei metadati non costituisce un collaudo di accessibilità o indicizzazione.

## Pagina di errore, collaudi e HTML autonomi

Riscontro sulla baseline d704312b3. La richiesta di una pagina inesistente restituisce HTTP 404 e la descrizione generale, come il documento 404.html. Anche i due collaudi P4 e P6 usano quel testo. La dashboard storica, la mappa LTE e il laboratorio S4 non hanno una descrizione.

La build sostituisce la descrizione della pagina 404 e assegna testi editoriali alle due pagine di collaudo. Per dashboard e mappa aggiunge un tag alle copie in memoria senza riscrivere sorgenti o generatori. Il test test-bkl050-document-metadata.py verifica che rimuovendo quel tag si riottengano i byte originali e che il laboratorio S4 sia identico alla fonte. Il controllo fallisce sulla dashboard della build precedente e passa su quella candidata.

Confronto con audit-bkl050-static.py su 1.052 HTML. Cambiano cinque descrizioni. Sono presenti 1.051 testi distinti, nessuna duplicazione e una sola assenza, scientific-transients-lab/index.html. Titoli, lingua, numero di H1, canonical e indicatore noindex invariati. Restano quattro pagine senza canonical, inclusa la pagina di errore. Nessuna modifica alla sitemap o ai criteri di reperibilità. Il risultato non dimostra l’indicizzazione nei motori di ricerca.

## Q7-FRAG-01, 18 dicembre 2026

Build strict con mkdocs.pages.yml su e14775eec. Inventario di 1.066 HTML e 35.366 occorrenze con destinazione univoca. Nessun frammento mancante o ambiguo nel perimetro misurato. Il conteggio include ripetizioni, sommari e link alla pagina stessa.

Eseguire `python .github/scripts/test-bkl050-fragments.py` e, dopo la build, `python .github/scripts/verify-published-site.py --site site --base-path /digital-stargate-manual/ --fragment-report fragments.json`. La CI esegue entrambe le prove nella validazione del portale. Sono inclusi href di a e area, id e ancore storiche con name, decodifica UTF-8 e confronto sensibile alle maiuscole. Esclusi frammenti vuoti, top, direttive testuali, siti esterni e contenuti creati da script. I file fuori inventario HTML sono segnalati separatamente. [Evidenza](evidence/BKL-050-FRAGMENTS-2026-12-18.json).

## Q2-HTTP-01, 19 dicembre 2026

La verifica successiva alla pubblicazione controlla un solo canonical, coincidente con la destinazione richiesta, e un solo attributo data-dsg-page coerente con il percorso. Copre home, status, roadmap e analytics. [Campione pubblico](evidence/BKL-050-PAGE-IDENTITY-2026-12-19.json).


## Q7, incremento 114 del 20 dicembre 2026

Il controllo precedente accettava una sitemap con almeno una voce, anche senza loc. La validazione del portale ora richiede XML e gzip, un solo loc per voce, URL univoci e corrispondenza con gli indirizzi attesi dai percorsi HTML. Richiede un singolo canonical nel documento, in head. Un collegamento canonical nel corpo non sostituisce quello in head. La verifica generale senza opzione mantiene il comportamento precedente.

Su 1068 pagine della build esaminata, 1063 URL attesi, presenti anche nelle due sitemap pubblicate. Fuori inventario canonical la pagina di errore, la dashboard storica, il laboratorio BKL-051 e due HTML LTE indipendenti, FA-demo e Mappa-BTS-Manciano. Nessuna modifica a questi file. Le eccezioni si applicano solo in assenza di canonical. Il controllo non dimostra l'inclusione nei risultati dei motori di ricerca.

Dopo una build Pages strict, eseguire python .github/scripts/test-bkl050-sitemap.py e python .github/scripts/verify-published-site.py --site site --base-path /digital-stargate-manual/ --sitemap-report sitemap-report.json. Per il confronto pubblico leggere sitemap.xml e sitemap.xml.gz su Pages, decomprimere la seconda e confrontare le liste loc con la build. Nessuna richiesta alle pagine di laboratorio.

[Inventario e risultati](evidence/BKL-050-SITEMAP-2026-12-20.json)


## Q7, incremento 115 del 20 dicembre 2026

Difetto Minore di accuratezza. Sulla revisione a44035590 tutti i 1063 indirizzi avevano lastmod 2026-12-20. MkDocs 1.6.1 inizializza Page.update_date con get_build_date(). Per esempio il sorgente docs/chapters/01-introduzione.md risultava modificato il 16 novembre. Anche la sola cronologia del Markdown sarebbe insufficiente per le pagine con dati incorporati.

Il [protocollo Sitemap](https://www.sitemaps.org/protocol.html) rende il campo facoltativo. [Google Search Central](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap) richiede date accurate e verificabili. Il modello overrides/sitemap.xml omette il campo. La CI del portale segnala ogni ricomparsa fino alla revisione della politica. Nessuna modifica alle date nei documenti, alla selezione degli URL o alle regole dei motori.

Ripetere i comandi Q7-114. Confrontare in ordine tutti i loc delle due versioni XML e gzip prima e dopo e contare gli elementi lastmod. La build strict conserva tutti i 1063 loc e rimuove 1063 date da ciascuna versione. Nessuna conclusione sul ranking.

[Confronto delle sitemap](evidence/BKL-050-SITEMAP-DATES-2026-12-20.json)


## Q7, incremento 116 del 20 dicembre 2026

Sulla revisione 85acc83f0 la ricerca interna ha 11867 voci, di cui 1060 pagine e 10807 sezioni. La build Pages strict e il file search/search_index.json pubblicato hanno le stesse coppie di titolo e destinazione. Entrambi gli indici sono stati confrontati con le ancore HTML della build. Le tre trascrizioni LTE audit-v11, relazione-v10 e riepilogo-v10 dichiarano search.exclude nei sorgenti. Restano nella sitemap pubblica. Il conteggio cambia con i nuovi titoli di sezione.

La CI verifica il titolo non vuoto, una voce principale per ciascuna pagina attesa, nessuna duplicazione e la presenza di un bersaglio univoco per ciascuna sezione. La destinazione vuota indica la home. Il controllo non attiva servizi esterni e non misura la pertinenza delle risposte alle query.

Eseguire python .github/scripts/test-bkl050-search-index.py e, sulla build Pages, python .github/scripts/verify-published-site.py --site site --base-path /digital-stargate-manual/ --sitemap-report sitemap.json --search-report search.json. Ripetere il confronto su Pages dopo ogni modifica rilevante.

[Evidenza prima della nuova sezione](evidence/BKL-050-SEARCH-INDEX-2026-12-20.json)


## Q7, incremento 117 del 20 dicembre 2026

Difetto di reperibilità Minore. Prima della modifica, emergenze, stato osservatorio e pianificazione osservazioni non mostravano la destinazione prevista nel primo gruppo di risultati. Le parole chiave Material su cinque documenti conservano testo, titolo e percorso delle 11871 voci del confronto prima degli aggiornamenti documentali. Nessuna modifica alle procedure operative.

Eseguire node .github/scripts/test-bkl050-search-relevance.cjs con DSG_TEST_BASE_URL e DSG_ENGINE chromium, firefox o webkit. Per Chrome usare DSG_BROWSER_CHANNEL=chrome. Per raccogliere la baseline su a6ed9e808 impostare DSG_SEARCH_BASELINE=1 solo sulla build precedente. Il test usa la ricerca da home a 1440 per 900 px e azzera i risultati tra le query. Conta le pagine distinte nel primo gruppo, ignorando evidenziazione e frammento. Una posizione nulla segnala assenza nel gruppo osservato. Nessun risultato viene aperto.

Su ciascuno dei tre motori, 10 primi posti su 16 diventano 16. In otto formulazioni esplorative si passa da 5 a 7. Planner osservativo ha motivato una seconda modifica dei metadati. Telemetria colloca Status quinto e Allsky primo. La CI richiede il primo posto nei 16 casi principali. Il campione ha guidato le modifiche, quindi non consente stime sulle ricerche reali o sui motori esterni.

[Query e posizioni prima e dopo](evidence/BKL-050-SEARCH-RELEVANCE-2026-12-20.json)


## Q7, incremento 118 del 20 dicembre 2026

Difetto Minore di reperibilità. Espanso a 40 il campione di Q7-117, includendo controlli sulle ricerche tecniche. Il confronto usa la versione Pages 5c2abca72 e la build strict candidata. Ripetere i comandi Q7-117. Con le sole etichette generiche di telemetria la pagina Status precedeva anche i riferimenti tecnici a BKL-043 e relay. Preferiti tre titoli descrittivi con gli stessi identificatori HTML. Nessuna modifica a segnali, soglie, contratti o autorità operativa.

Chrome, Firefox e WebKit concordano. Status passa da quinto a secondo per telemetria, da quinto a primo per telemetria cupola e da nono a primo per telemetria montatura. Telemetria EAGLE e telemetria meteo entrano nel primo gruppo, rispettivamente in prima e terza posizione. In CI le tre query sui dispositivi devono portare a Status al primo posto, le query generica e meteo nei primi tre. Le richieste tecniche su BKL-043, architettura e relay mantengono il primo risultato nella prova. Il campione sintetico comprende anche richieste ambigue e non rappresenta dati di utilizzo reale.

[Posizioni prima e dopo](evidence/BKL-050-TELEMETRY-SEARCH-2026-12-20.json)


## Collegamenti al repository, incremento 124

Build Pages strict del commit 6564665cef302df89fdf7effd361cb91bf45fb90. Su 1068 documenti HTML, 119 contengono 194 collegamenti al repository pubblico. Due estrazioni indipendenti degli href, una con HTMLParser, concordano sulle destinazioni e sulle occorrenze per pagina. [Inventario, revisioni e risultati](evidence/BKL-050-REPOSITORY-LINKS-2026-12-20.json).

Tutte le 139 destinazioni distinte risultano coerenti. Per ripetere la verifica confrontare base e target concatenati con pullRequest.url GraphQL per 71 PR, con html_url REST per 26 commenti (issues/comments/ID, incluso il frammento), 18 esecuzioni (actions/runs/ID) e un commit (commits/SHA). Per 18 file e cinque cartelle verificare con git ls-remote i due rami e con git cat-file -t SHA:percorso il tipo blob o tree alla revisione indicata. Le 16 citazioni di file sul ramo storico sono state mantenute. Nessun accesso a servizi operativi.

La verifica riguarda oggetti e indirizzi del repository, non la consultazione anonima o la disponibilita degli allegati. Non sommare questi conteggi ai campioni esterni del 17 dicembre, basati su una revisione diversa. Restano da qualificare gli altri domini.


## Riferimenti esterni, incremento 125

Build Pages strict 6564665cef302df89fdf7effd361cb91bf45fb90, la stessa del controllo sul repository. Due estrazioni concordi su 1068 pagine HTML. In 1064 pagine si trovano 1486 occorrenze di 290 indirizzi distinti esterni al sito e al repository. Per riprodurre, estrarre gli href assoluti HTTP e HTTPS dai tag a con HTMLParser, escludere i prefissi del sito e del repository, mantenere query e frammento e calcolare SHA-256 dei byte UTF-8 senza normalizzazioni ulteriori. Confrontare con [il campione per indirizzo](evidence/BKL-050-THIRD-PARTY-LINKS-2026-12-20.json).

Il 20 dicembre, GET senza credenziali con User-Agent Digital-StarGate-Docs-LinkCheck/1.0, lettura iniziale limitata a 32768 byte, timeout 12 secondi, senza esecuzione di script. Dei 272 indirizzi provati, 263 hanno restituito 200 e il rinvio Photutils ha portato alla pagina calc_total_error 2.3.0 con 200 dopo verifica separata. Il codice 200 non prova che il contenuto sia corretto. Esclusi 18 indirizzi per perimetro operativo, mappe, download, sessioni o parametri da riesaminare. Non applicare richieste automatiche indiscriminate.

Otto casi aperti. EUR-Lex ha restituito 202, IAU Archive un errore di verifica del certificato e PS1 un timeout TLS. AAVSO ha restituito 404, poi 403 e 404. Un indirizzo alternativo su mintaka.aavso.org ha restituito 403 e non viene adottato. eBay, Galaxus e TME hanno restituito 403. Il forum ZWO rinvia a un altro host e la destinazione finale resta da verificare. Nessuna modifica alle fonti storiche.

Tredici frammenti. Sei ancore HTML trovate per id o name e due richiami a pagina 10 verificati su PDF di 15 pagine ciascuno. I quattro riferimenti a righe GitLab e il titolo GitHub della guida Allsky non risultano nel markup statico. Verificarli nella vista dinamica prima di classificarli come interrotti.


## Verifica dei cinque frammenti dinamici, incremento 126

Nel [capitolo 27](../chapters/27-sistema-allsky.md) il vecchio frammento della guida Allsky apriva il file senza raggiungere la sezione. GitHub incorpora nel permalink anche gli attributi del titolo Markdown. Conservato il tag v2026.10.01_01. In Chrome a 1440 x 900 la nuova destinazione mostra The Mask Editor nella finestra. Per ripetere, seguire il collegamento alle indicazioni ufficiali sulle maschere e verificare titolo e posizione a caricamento concluso.

La vista web GitLab ha restituito HTTP 403 per i quattro riferimenti. Riscontro indipendente tramite GET pubblico /api/v4/projects/{progetto}/repository/files/{percorso}/raw?ref={commit} con progetto e percorso codificati. Le tre impronte PJSR coincidono con source-registry.json. Per XISF.h manca una voce nel registro consultato. Riscontrato XISFFileSignature alla riga 727, accanto al riferimento 728. In BPP-Processing.js la voce initialProcessing compare alla riga 196. Il riferimento del generatore MSVC alla riga 316 ricade nella sezione citata.

Rettifica per [l'addendum storico](../architecture/assessments/BKL-049-F0-Evidence-Addendum.md). La riga 87 di SigningKeysGUI.js alla revisione indicata risulta vuota. Usare [la riga 88](https://gitlab.com/pixinsight/PJSR/-/blob/76e4f38c461320f07a0010bcc973fe26133f303a/src/scripts/SigningKeys/SigningKeysGUI.js#L88) per il primo riferimento pertinente vicino alla citazione. Il riscontro del file non dimostra lo scorrimento automatico nella vista GitLab. Nessun avvio PixInsight e nessuna modifica alle fonti storiche. [Evidenza](evidence/BKL-050-DYNAMIC-FRAGMENTS-2026-12-20.json).


## Collegamenti assoluti del progetto

Il 21 dicembre 2026 la build strict di b03e1b292 con mkdocs.pages.yml comprendeva 1068 HTML. Una seconda lettura con lxml degli attributi href e src ha contato 1080 riferimenti assoluti a percorsi del progetto, 1063 su link e 17 su a. Sono occorrenze ripetibili, non destinazioni distinte.

Due riferimenti assoluti in allsky-pocket-android-native puntano a data/realtime/allsky-night-weather.json. Il file manca nella build senza generazione preventiva. La risposta pubblica 200 corrisponde al JSON generato per 283 notti. Le verifiche docs e portal eseguono ora lo stesso generatore del deploy prima della build.

Per ripetere la verifica da un checkout dedicato eseguire python .github/scripts/generate-allsky-night-weather.py, poi mkdocs build --strict --config-file mkdocs.pages.yml e il comando del rapporto frammenti indicato sopra. Il controllo dei file considera gli URL del progetto con host esplicito, incluse le porte predefinite, e i collegamenti area. Non segue redirect o risorse esterne. Il test test-bkl050-fragments.py dimostra il precedente falso negativo con pagina, immagine e area mancanti e verifica il frammento su host maiuscolo con porta HTTPS 443. Restano distinti i test della sitemap e della ricerca.


## Metadati delle trascrizioni LTE e della demo

Il 22 dicembre 2026 la build strict locale precedente alla correzione dei metadati comprendeva 1070 HTML, 1065 URL unici nel sitemap e 37140 riferimenti a frammenti risolti con verify-published-site.py. Con audit-bkl050-static.py risultavano tre descrizioni generiche uguali nelle trascrizioni LTE e due pagine prive di descrizione.

La seconda build aggiunge descrizioni specifiche per audit v1.1, relazione e riepilogo v1.0 e per la demo offline con dati sintetici. Il confronto di head/meta con lxml su tutti i percorsi ha rilevato soltanto queste quattro differenze nelle descrizioni. Sono presenti 1069 testi distinti. La pagina scientific-transients-lab resta invariata e senza descrizione, in attesa del coordinamento BKL-051.

Eseguire python .github/scripts/test-bkl050-document-metadata.py site dopo la build. Il test confronta le tre descrizioni editoriali con le copie generate e, rimosso il solo tag della demo, esige identità byte per byte con il file originale. Restano invariati i PDF e le esclusioni dalla ricerca.


## Riesame dei riferimenti esterni del 22 dicembre

Estrazione sulla build strict locale dell'incremento 191 prima degli aggiornamenti editoriali. Stesso metodo dell'incremento 125. Su 1070 documenti HTML, 1066 contengono 1508 occorrenze di 303 indirizzi esterni distinti. I conteggi descrivono il campione prima della correzione. Il confronto con i 290 indirizzi precedenti mostra 14 aggiunte e una rimozione. Il controllo HTTP riguarda un sottoinsieme.

Degli otto casi aperti il [server PS1](https://ps1images.stsci.edu/ps1image.html) ha restituito 200 con titolo ps1image. Restano sette riferimenti originali da qualificare. EUR-Lex ha restituito 202 senza corpo, IAU un errore di certificato, eBay, Galaxus e TME hanno restituito 403. ZWO ha rinviato al secondo host che ha rinviato a sua volta al percorso originale, con due risposte 302. AAVSO ha restituito 404. La [guida AAVSO alternativa](https://archive.aavso.org/how-report-new-variable-star-discoveries/) ha risposto due volte con 200 e il titolo atteso. I documenti storici BKL-051 restano invariati.

Tra le aggiunte sono state provate undici destinazioni. Otto hanno restituito 200, incluso il DOI dopo il rinvio a Zenodo. RS e Phoenix Contact hanno risposto 403. Il vecchio indirizzo PowerWalker non si risolveva dalla rete di prova. Restano fuori da questa prova la richiesta API LCO e i due frammenti di codice GitHub e GitLab. Un errore di rete o un accesso negato non dimostra la rimozione di una pagina.

La [scheda del produttore](https://powerwalker.com/de/produkt/10122180/) contiene la guida inglese in 12 pagine. Verificati titolo e sezione LCD a pagina 7. Il [collaudo HTML](../operations/collaudo-powerwalker-vevor.md) punta a questa pagina. Il PDF originale resta invariato. [Evidenza e impronta della guida](evidence/BKL-050-EXTERNAL-GUIDES-2026-12-22.json). Ripetere i GET pubblici agli indirizzi riportati con timeout di 12 secondi e lettura iniziale di 32768 byte. Controllare separatamente i rinvii fra domini e verificare il documento completo prima di sostituire un riferimento.


## Descrizione del registro incidenti

Il 22 dicembre il registro ereditava la descrizione della home. La build ora indica data, stato documentato, azioni previste e schede di diagnosi. Verificata la descrizione specifica con python .github/scripts/test-bkl050-document-metadata.py site dopo la build strict. La scheda EAGLE3 conserva la descrizione derivata dai titoli.


## Dossier ZTF e DECam

Il 23 dicembre la build strict locale presenta 1.115 descrizioni distinte su 1.116 file HTML. Il laboratorio isolato resta identico al sorgente senza descrizione. La pagina API di BKL-051 mantiene il testo generico. Le 38 descrizioni aggiunte nel catalogo editoriale distinguono le analisi storiche dalle verifiche alle coordinate catalogate di M20. Nessun originale scientifico modificato.

Eseguire test-bkl050-document-metadata.py e audit-bkl050-dossier-links.py da .github/scripts con Python e la directory della build. Il secondo cerca il tag standard nei primi 32.000 caratteri e controlla i collegamenti negli articoli dei due dossier. Le 22.502 occorrenze locali includono la navigazione ripetuta e 234 riferimenti a sezioni HTML. Nessuna destinazione locale mancante. Escluse 49 occorrenze esterne. La prova negativa su due pagine temporanee ha segnalato due file e due identificatori assenti. [Evidenza](evidence/BKL-050-DOSSIERS-2026-12-23.json).


## Destinazioni esterne dei dossier

Il 23 dicembre sono state esaminate 49 occorrenze esterne nelle 44 pagine ZTF e DECam. I 33 URL iniziali corrispondono a 30 risorse senza frammento. GET pubblico con esito 200 per 29 risorse, compresa la guida NOIRLab al secondo tentativo dopo un 403. Verificate le pagine richieste nei quattro PDF e il profilo F606W nel VOTable SVO. Il conteggio misura la raggiungibilita al momento della prova.

La pagina IRSA API contiene il titolo Cutouts senza identificatore. Tre collegamenti ora aprono la pagina. La documentazione DR6 usa gli identificatori 8 per i prodotti e 10 per le unita. Le cinque rettifiche nella sola build portano gli URL distinti a 32. I sorgenti storici restano invariati. Il test test-bkl050-document-metadata.py verifica gli indirizzi in HTML e conserva gli esempi di codice e le altre pagine. Il confronto delle coppie pagina e indirizzo ha rilevato esattamente cinque sostituzioni.

Resta aperta la verifica di SIMBAD per M20. Due collegamenti alla stessa risorsa hanno restituito la pagina di indisponibilita CDS con stato 404 anche al secondo tentativo. Conservare il riferimento originale e riprovare al prossimo controllo Q7. Per riprodurre le verifiche usare gli URL nell'[inventario](evidence/BKL-050-EXTERNAL-DOSSIERS-2026-12-23.json), effettuare GET senza frammento e controllare separatamente gli identificatori HTML e i numeri di pagina PDF.


## Riferimenti da riesaminare il 23 dicembre

Il [controllo mirato](evidence/BKL-050-EXTERNAL-RECHECK-2026-12-23.json) comprende dieci destinazioni, con ulteriori richieste di confronto e conferma. EUR-Lex ha restituito due volte 200 e il titolo della direttiva 2019/882. Il riscontro riguarda il collegamento. Restano nove destinazioni da riesaminare.

- eBay, TME, RS e Phoenix Contact rispondono 403. Galaxus supera due volte il timeout di 12 secondi. IAU risponde 502.
- I due indirizzi del forum ZWO si rinviano a vicenda con 302. Verificare la discussione prima di sostituire il riferimento.
- Il vecchio percorso AAVSO risponde 404, mentre la [guida alternativa](https://archive.aavso.org/how-report-new-variable-star-discoveries/) risponde 200 con il titolo atteso. Gli originali storici restano invariati.
- SIMBAD restituisce la stessa pagina CDS di indisponibilità con 404 sia per M20 sia per la pagina iniziale. Il campione non dimostra che l'identificativo M20 sia errato.

Ripetere le verifiche di accesso nel prossimo ciclo Q7. Mantenere separate le risposte negate, le indisponibilità temporanee e le destinazioni da sostituire.


## Ripristino AAVSO e verifica ZWO

Il 23 dicembre alle 08:22 UTC la vecchia guida AAVSO restituiva ancora 404. La [guida in archivio](https://archive.aavso.org/how-report-new-variable-star-discoveries/) rispondeva 200 con il titolo atteso. Difetto Minor corretto nelle due pagine pubblicate tramite hooks/document_metadata.py. Sorgenti e prove storiche invariati.

Nelle build strict locali prima degli aggiornamenti documentali, 1.116 HTML per versione e 2.983 occorrenze di href assoluti HTTP(S) fra doppi apici per versione. Confrontando pagina, URL e numero di occorrenze cambiano soltanto i due link AAVSO. Eseguire python .github/scripts/test-bkl050-document-metadata.py seguito dalla directory HTML. Il test fallisce sulla build precedente e passa su quella corretta.

La discussione ZWO 9937 risponde 200 dopo due 302. Ora il secondo rinvio include bbs_original=1. Dei nove casi precedenti restano aperti quattro accessi negati (eBay, TME, RS e Phoenix Contact), il timeout Galaxus, IAU 502 e SIMBAD 404 anche sulla pagina iniziale. Separatamente, EUR-Lex ha restituito due volte 202 senza titolo verificabile dopo i precedenti 200. Ripetere il controllo senza inferire la rimozione della direttiva. [Richieste e confronto HTML](evidence/BKL-050-LINK-RECOVERY-2026-12-23.json).


## Definizione IAU nel modello di epoca

Il 23 dicembre alle 15:05 UTC la pagina IAU in archivio restituiva ancora 502. La [risoluzione B2 del 2012 (PDF, 105 KiB)](https://syrte.obspm.fr/IAU_resolutions/Res_IAU2012_B2.pdf) risponde 200. La prima raccomandazione a pagina 1 fissa 149597870700 m, equivalenti ai 149597870.7 km del modello. Correzione Minor nella sola resa HTML tramite hooks/document_metadata.py. Il testo storico e le misure restano invariati. Il PDF esterno non entra nell'inventario dei documenti ospitati.

Dopo la build strict eseguire python .github/scripts/test-bkl050-document-metadata.py seguito dalla directory HTML. Il controllo fallisce sulla versione precedente. Verifica la nuova destinazione, il formato dichiarato, il valore e la conservazione dei riferimenti fuori ambito.

Restano sei destinazioni da ricontrollare. SIMBAD risponde 404 anche sulla pagina iniziale, Galaxus supera 15 secondi e quattro siti commerciali rispondono 403. EUR-Lex resta separato con 202 senza titolo verificabile. Nessuno di questi esiti prova la rimozione della risorsa. [Esiti HTTP e impronta della risoluzione](evidence/BKL-050-IAU-REFERENCE-2026-12-23.json).


## Recupero dei riferimenti esterni

Il 24 dicembre 2026 abbiamo verificato undici collegamenti nei sei articoli pubblicati. Il [registro dei controlli](evidence/BKL-050-REFERENCE-COVERAGE-2026-12-24.json) associa ogni etichetta alla pagina e alla destinazione. Se il sito esterno non risponde, cercare il riferimento nella colonna centrale.

| Dove compare | Riferimento da cercare | Esito del campione |
| --- | --- | --- |
| LTE, indice e relazione v10, pagina 4 | eBay, inserzione 407403143173 | 403 |
| LTE, indice e relazione v10, pagina 4 | Galaxus, Poynting XPOL, articolo 66676073 | Timeout in lettura |
| LTE, indice e relazione v10, pagina 5 | TME, DEHN 929039, DGA G SMA | 403 |
| Avvisi UPS, componente K1 | RS Italia, articolo 3588294 | 503 con titolo Access Denied |
| Avvisi UPS, schema dei morsetti | Phoenix Contact, PLC-RSC-230UC/21AU, codice 2966294 | 403 |
| Audit ZTF campo 282 e coordinate 2019 | SIMBAD, oggetto M20 | 404 anche sulla pagina iniziale CDS |
| Screening EAA | EUR-Lex, direttiva (UE) 2019/882 | 200 con titolo coerente, poi 202 senza testo visibile |

Prezzi e disponibilità delle offerte sono storici. Le risposte non dimostrano che le risorse siano state rimosse. Per chiudere ogni verifica occorre riscontrare il contenuto atteso, compresi modello o identificativo e contesto. Per EUR-Lex verificare il testo della direttiva. Un titolo coerente da solo non basta. Mantenere separata la valutazione EAA.


## Q7, titoli delle schede del browser del 24 dicembre 2026

Q7-TITLE-01, Minor. Nel pacchetto Pages 51594243845 tre coppie di documenti diversi hanno lo stesso titolo. La guida alla dashboard, il verbale BKL-031 e la chiusura del 19 settembre BKL-036 ricevono un titolo specifico nel template. Il titolo esplicito nei metadati mantiene la precedenza. La scheda API di BKL-051 riceve una descrizione editoriale. Percorsi e sorgenti storiche invariati.

Confronto automatico del primo title e della meta description sulle stesse 1117 pagine. Da 1114 a 1117 titoli distinti e da 1115 a 1116 descrizioni non vuote distinte. Il laboratorio isolato resta senza descrizione. I titoli oltre 60 caratteri passano da 635 a 636, indicatore editoriale da riesaminare. Nessuna variazione nei conteggi H1 per pagina, in lang o nelle immagini prive di alt. Questo confronto non misura il posizionamento nei motori di ricerca.

La build strict locale supera test-bkl050-document-metadata.py sul sito generato. Il controllo aggiunto fallisce sul pacchetto precedente per la dashboard. Evidenza in evidence/BKL-050-PAGE-TITLES-2026-12-24.json.


## Ricerca interna della telemetria del 27 dicembre 2026

Q7-STATUS-01, Minor. La pagina Stato distingue anteprima AllSky e misura meteo e riceve peso 2 nella ricerca interna. I risultati visibili inizialmente possono essere solo una parte delle corrispondenze. Il nuovo controllo fallisce sulla versione precedente per telemetria AllSky. Nella build strict locale 38 destinazioni su 40 sono prime, contro 36 nella prova precedente su Pages. Chrome, Firefox e WebKit concordano su tutte le posizioni. Le ricerche delle guide specialistiche mantengono il primo posto. EAGLE Health passa da 21 a 16 e rimane poco visibile. Un peso superiore penalizzava la ricerca del relay nella simulazione. Nessuna modifica ai dati o alla Safety Authority.

Eseguire node .github/scripts/test-bkl050-search-relevance.cjs con DSG_TEST_BASE_URL alla radice del sito e DSG_ENGINE per ciascun motore. Con DSG_SEARCH_FULL_RANK=1 il test osserva anche le risposte raggruppate del worker Material e confronta le prime destinazioni con il DOM. Le soglie restano sui risultati visualizzati. Il controllo dei tempi parte dopo l'inserimento della query.

Nel campione del 26 dicembre Firefox ha superato i 15 secondi per la prima ricerca avvio osservatorio dopo il download dell'indice HTTP 200. Tre ripetizioni il 27 dicembre hanno restituito il primo risultato in 6737, 318 e 5535 ms. Causa non determinata. Nessun aumento della soglia o retry automatico. Evidenza in evidence/BKL-050-STATUS-SEARCH-2026-12-27.json.


## Fonte italiana della direttiva e controlli del 27 dicembre 2026

Il collegamento EUR-Lex ha restituito HTTP 202 senza corpo. Lo screening EAA conserva il riferimento e offre anche il testo italiano presso l'Ufficio delle pubblicazioni UE. Verificati in HTTPS senza rinvii titolo, data, articolo 2 a pagina 14 e ultima pagina della Gazzetta ufficiale L 151/115. Il riscontro riguarda il testo originale. Restano aperte la verifica della pagina EUR-Lex, la qualificazione EAA e la verifica di accessibilità del documento esterno.

SIMBAD restituisce una pagina di indisponibilità CDS con stato 404. Galaxus supera 22 secondi di attesa in lettura. eBay, TME e Phoenix Contact rispondono 403, RS Italia 503 con accesso negato. Conservare i riferimenti storici e controllare modello, inserzione o oggetto alla prossima verifica del contenuto. [Risposte e impronta del PDF](evidence/BKL-050-EXTERNAL-2026-12-27.json).


## Q7, controllo del pacchetto Pages del 30 dicembre 2026

[Inventario e risultati](evidence/BKL-050-LINKS-2026-12-30.json) sul TAR github-pages della [pubblicazione 52783355761](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/52783355761). Su 2209 file e 1117 HTML risultano 635421 riferimenti interni, inclusi 19847 con frammento. Nessun file mancante, frammento HTML irrisolto o ID duplicato.

Per ripetere il conteggio, leggere gli HTML UTF-8 con lxml. Per pagina deduplicare i valori letterali href di a, area e link, src di img, script, iframe, source, video e audio e poster di video. Risolvere rispetto alla pagina e al primo base, ignorare la query interna e decodificare percorso e frammento. Cercare anche index.html nelle directory. Per gli HTML verificare id e a con name, esclusi top e il selettore testuale dopo :~:text=. Restano fuori collegamenti creati da script, CSS, srcset e destinazioni interne ai PDF.

Dei 592 URL HTTP(S) fuori dalla radice del progetto, il confronto specifico riguarda 200 destinazioni distinte dei link assoluti al repository, 61 in più del censimento precedente. Tutte confermate con i seguenti controlli.

| Tipo | Numero | Controllo |
| --- | ---: | --- |
| Pull request | 105 | Uguaglianza con pullRequest.url via GraphQL |
| Commenti | 28 | html_url REST issues/comments con numero PR e frammento |
| Esecuzioni | 36 | html_url REST actions/runs |
| Commit | 2 | html_url REST commits |
| File e directory | 23 e 6 | git cat-file -t sul riferimento risolto e percorso, separando il frammento. Riga 17 presente su 66 alla revisione d5fea142 |

I controlli API autenticati e Git locale non provano la visibilità anonima o la disponibilità degli allegati. Per le sette destinazioni esterne in sospeso, GET HTTPS con verifica TLS, senza redirect e con timeout in lettura di 25 secondi. RS passa da 503 a 403. Anche eBay, TME e Phoenix Contact rispondono 403. Galaxus supera il timeout, SIMBAD restituisce 404 con pagina di indisponibilità CDS ed EUR-Lex 202 con corpo vuoto. Conservare i riferimenti e verificare manualmente il contenuto prima dell'accettazione. Nessuna conclusione sulle altre destinazioni esterne.


## Riferimento dinamico Q4-SKY-01 del 30 dicembre 2026

Il controllo statico dei collegamenti non vedeva la richiesta 404 introdotta dal CSS generato da JavaScript nella vista astronomica. Rimossa la regola iniziale superflua. Il controllo browser in Immersive portal validation copre ora anche il percorso sotto la radice del progetto. [Misure sulla home](BKL-050-PERFORMANCE-ASSESSMENT-2026-12-17.md).


## Riscontro delle sette destinazioni esterne, 31 dicembre 2026

[URL, pagine di origine ed esiti](evidence/BKL-050-EXTERNAL-2026-12-31.json). Undici collegamenti nei corpi di sei articoli pubblicati portano agli indirizzi registrati il 30 dicembre. Il controllo HTTPS locale senza rinvii ha riprodotto i sette problemi di accesso. Una verifica separata tramite il servizio di ricerca web ha consentito di distinguere contenuti consultabili, copie indicizzate e riferimenti ancora da identificare.

| Destinazione | GET locale | Riscontro separato |
| --- | --- | --- |
| [EUR-Lex](https://eur-lex.europa.eu/eli/dir/2019/882/oj) | 202 vuoto | Testo della direttiva 2019/882 in inglese, articolo 2 ed elenco dei prodotti. Nessuna valutazione di applicabilità |
| [Galaxus](https://www.galaxus.it/it/s1/product/poynting-xpol-2-5g-3g-4g-5g-gsm-antenna-wifi-66676073) | Timeout | Poynting XPOL-2-5G, numero 66676073 nell'URL |
| [TME](https://www.tme.eu/it/details/dehn-929039/limitatori-di-sovracorrente/dehn/dga-g-sma/) | 403 | Modello DGA G SMA e codice DEHN-929039 |
| [eBay](https://www.ebay.it/itm/407403143173) | 403 | Copia indicizzata con numero 407403143173 e modello A-XPOL-0002-V3-01. L'apertura web rimanda a una scheda prodotto generica |
| [RS Italia](https://it.rs-online.com/web/p/rele-elettromeccanici-di-interfaccia/3588294) | 403 | Copia indicizzata con codice RS 358-8294 e produttore Phoenix Contact 2966294 |
| [Phoenix Contact](https://www.phoenixcontact.com/en-us/products/relay-module-plc-rsc-230uc21au-2966294?type=pdf) | 403 | PDF indicizzato del modulo PLC-RSC-230UC/21AU, articolo 2966294, con schema |
| [SIMBAD](https://simbad.cds.unistra.fr/simbad/sim-id?Ident=M20) | 404 CDS | Nessun riscontro del contenuto all'indirizzo esatto. La variante indicizzata con spazio nel nome non dimostra l'accesso originale |

Chrome 159 con profilo temporaneo, richiesta di navigazione limitata alla stessa origine e risorse secondarie bloccate. EUR-Lex ha restituito 200. Quattro risposte 403 e il 404 CDS sono confermati. In una seconda apertura ordinaria, EUR-Lex ha restituito 200 con testo leggibile dell'articolo 2 e del primo paragrafo. Galaxus ha dato ERR_HTTP2_PROTOCOL_ERROR. La verifica del contenuto EUR-Lex nel browser supera il precedente controllo limitato al titolo. Rimane il 202 nel client Python.

Tre contenuti consultati via web e tre identificazioni solo storiche. Restano sei accessi diretti da confermare. Conservare i riferimenti originali, senza assumere prezzi, disponibilità o raggiungibilità attuali. Per il collaudo ripetere l'apertura diretta da un browser utente e verificare la destinazione finale, in particolare l'inserzione eBay e l'oggetto SIMBAD.


## Fonti alternative {#fonti-alternative}

Verifica del 31 dicembre 2026 dopo la PR #1365. Per ritrovare gli identificativi quando un collegamento storico non risponde, usare le fonti seguenti. Gli indirizzi originari rimangono nel [registro delle verifiche](evidence/BKL-050-EXTERNAL-2026-12-31.json){tabindex="0"}.

- **Galaxus ed eBay**

    Nella [scheda Poynting XPOL-2-5G](https://poynting.tech/antennas/xpol-2-5g/){tabindex="0"} aprire **Specs & Variants** e cercare A-XPOL-0002-V3-01. La famiglia comprende varianti diverse. Confermare il suffisso nella singola offerta.

- **TME**

    Nel [catalogo DEHN](https://www.dehn-international.com/en-INT/store/f/295366/dehngate-spd){tabindex="0"} cercare 929039 e controllare la sigla DGA G SMA. Identificazione del modello. Prezzo e disponibilità da riconfermare.

- **RS Italia e Phoenix Contact**

    La [scheda storica Phoenix Contact su DigiKey (PDF, 7 pagine)](https://media.digikey.com/pdf/Data%20Sheets/Phoenix%20Contact%20PDFs/2966294.pdf){tabindex="0"} riporta a pagina 1 il codice 2966294 e il modello PLC-RSC-230UC/21AU. Documento del 24 marzo 2010. Per la revisione tecnica occorre l'edizione vigente.

- **SIMBAD**

    Nella [scheda NASA della Nebulosa Trifida](https://science.nasa.gov/photojournal/trifid-nebula/){tabindex="0"} cercare Messier 20 e NGC 6514. Nel [catalogo NASA/IPAC NED](https://ned.ipac.caltech.edu/byname?objname=NGC%206514){tabindex="0"} verificare che compaia il risultato MESSIER 020. Il solo modulo di ricerca non conferma l’identificazione. Riscontro dell'identità. Per riprodurre le query ZTF conservare le coordinate dell'[audit originale](bkl046-ztf-m20-catalogue-coordinate-2019-20261208/README.md){tabindex="0"}.

Il 31 dicembre 2026 NED mostrava 270,675451 e −22,971902 gradi. Le coordinate della query 2019 sono 270,675 e −22,9716666667 gradi. Questa differenza impedisce di usare il collegamento come sostituto della query storica. Nessuna modifica alle evidenze scientifiche.

Chrome ha restituito HTTP 200 e mostrato gli identificativi nelle tre pagine HTML. Il PDF ha restituito HTTP 200 con tipo application/pdf. Testo estratto con pypdf, SHA-256 52d832e7a856e233653757e4a8dad7195b8a00529a416310c9cbc095d339577e. Il solo codice nella pagina di rifiuto HTTP 403 di Phoenix Contact Italia compare anche nell'URL e non prova l'accesso alla scheda.

Nuovo GET diretto senza reindirizzamenti sulle sei destinazioni originarie. Timeout di lettura dopo 18 secondi per Galaxus, HTTP 403 per eBay, TME, RS Italia e Phoenix Contact, HTTP 404 per SIMBAD. Nessuna chiusura dei sei riscontri diretti. Le fonti alternative non attestano le condizioni commerciali storiche.


## Percorsi dalle pagine di origine

PR #1400 integrata e verificata su Pages. Q7 e Q8. Cinque pagine offrono un percorso alle fonti alternative. Sei accessi diretti e Q10 aperti.

[Nuovo controllo diretto del 1 gennaio](evidence/BKL-050-EXTERNAL-2027-01-01.json). Persistono il timeout di lettura Galaxus, quattro HTTP 403 e il 404 SIMBAD. Nessuno di questi esiti prova la cessazione di un servizio. Il portale offre ora un collegamento alle [fonti alternative](#fonti-alternative) nelle due pagine LTE, nella guida UPS e nei due audit ZTF. La navigazione aggiunta dal modello conserva il contenuto originale dei documenti e le coordinate storiche.

Verifica con python .github/scripts/test-bkl050-source-guides.py SITE. I cinque collegamenti conducono alla stessa sezione, i riferimenti originari mantengono le occorrenze inventariate. Chrome a 320 pixel con tastiera ha raggiunto il titolo della sezione da tutte le pagine. Il confronto della build strict con le 66 risorse di riferimento non ha rilevato variazioni.


## Riscontro delle fonti del 1 gennaio 2027

[Controllo serale dei collegamenti](evidence/BKL-050-SOURCE-IDENTITY-2027-01-01.json){tabindex="0"}. I sei indirizzi originari restano da verificare direttamente. Le copie indicizzate identificano la famiglia XPOL-2-5G su Galaxus, il modello DGA G SMA su TME e il codice 2966294 su RS e nella scheda Phoenix Contact dell'8 novembre 2026. Per eBay il risultato rimanda a una pagina di prodotto, insufficiente a verificare la singola offerta.

Chrome 159 ha mostrato il suffisso V3-01 dopo l'apertura della scheda delle varianti Poynting e il codice 929039 su DEHN. Il PDF storico ha conservato la stessa impronta. NED ha caricato il modulo senza mostrare MESSIER 020 entro 25 secondi. La pagina NASA rende visibili entrambe le denominazioni a 320 e 1.280 pixel. Questi controlli riguardano il riconoscimento delle fonti. Le coordinate storiche e i dati commerciali restano invariati.

Il test da tastiera test-bkl050-skip.cjs ora controlla tutte e cinque le destinazioni in ordine. Con la tabella, in WebKit a 390 pixel il primo rigo del collegamento DigiKey si trovava a 1.015 pixel dal bordo superiore su una finestra alta 900. Dopo la conversione in elenco, focus visibile sui cinque collegamenti a 390 e 1.440 pixel in Chrome, Firefox e in due esecuzioni complete di WebKit. Il test usa finestre emulate con richieste esterne bloccate. Resta la prova su dispositivo fisico.
