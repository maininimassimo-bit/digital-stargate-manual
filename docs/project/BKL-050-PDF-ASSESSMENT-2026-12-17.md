# BKL-050 — accessibilità dei PDF scientifici

## Versioni HTML dei 33 documenti

Se nel PDF il lettore di schermo non annuncia le intestazioni di riga e colonna, apri la versione HTML. Nei profili LTE, seleziona il nome del sito e premi Invio per mostrare la tabella. I due articoli UPS includono anche il verbale in testo semplice da compilare in locale.

### Studio LTE di Manciano

- [Audit del router e prova Dual SIM, versione 1.1](../operations/lte-manciano-2026-12-17/audit-v11.md)
- [Profili altimetrici e zone di Fresnel, 19 siti](../operations/lte-manciano-2026-12-17/profili.md)
- [Relazione tecnica LTE, versione 1.0](../operations/lte-manciano-2026-12-17/relazione-v10.md)
- [Riepilogo tecnico LTE, versione 1.0](../operations/lte-manciano-2026-12-17/riepilogo-v10.md)

### Collaudo e notifiche UPS

- [Collaudo PowerWalker e VEVOR con verbale](../operations/collaudo-powerwalker-vevor.md)
- [Continuità UPS e avvisi SMS con verbale](../operations/continuita-ups-avvisi-sms.md)

### Sessioni di ottobre 2026

- [Sessione del 17 e 18 ottobre 2026](../session-reports/2026/10/2026-10-17_2026-10-18/report-sessione.md)
- [Sessione del 16 e 17 ottobre 2026](../session-reports/2026/10/2026-10-16_2026-10-17/report-sessione.md)
- [Sessione del 15 e 16 ottobre 2026](../session-reports/2026/10/2026-10-15_2026-10-16/report-sessione.md)
- [Sessione del 14 e 15 ottobre 2026](../session-reports/2026/10/2026-10-14_2026-10-15/report-sessione.md)
- [Sessione del 13 e 14 ottobre 2026](../session-reports/2026/10/2026-10-13_2026-10-14/report-sessione.md)

### Sessioni di settembre 2026

- [Sessione del 22 e 23 settembre 2026](../session-reports/2026/09/2026-09-22_2026-09-23/report-sessione.md)
- [Sessione del 21 e 22 settembre 2026](../session-reports/2026/09/2026-09-21_2026-09-22/report-sessione.md)
- [Sessione del 19 e 20 settembre 2026](../session-reports/2026/09/2026-09-19_2026-09-20/report-sessione.md)
- [Sessione del 15 e 16 settembre 2026](../session-reports/2026/09/2026-09-15_2026-09-16/report-sessione.md)
- [Sessione del 14 e 15 settembre 2026](../session-reports/2026/09/2026-09-14_2026-09-15/report-sessione.md)
- [Sessione del 13 e 14 settembre 2026](../session-reports/2026/09/2026-09-13_2026-09-14/report-sessione.md)
- [Sessione del 12 e 13 settembre 2026](../session-reports/2026/09/2026-09-12_2026-09-13/report-sessione.md)
- [Sessione del 7 e 8 settembre 2026](../session-reports/2026/09/2026-09-07_2026-09-08/report-sessione.md)
- [Sessione del 6 e 7 settembre 2026](../session-reports/2026/09/2026-09-06_2026-09-07/report-sessione.md)
- [Sessione del 5 e 6 settembre 2026](../session-reports/2026/09/2026-09-05_2026-09-06/report-sessione.md)
- [Sessione del 4 e 5 settembre 2026](../session-reports/2026/09/2026-09-04_2026-09-05/report-sessione.md)
- [Sessione del 3 e 4 settembre 2026](../session-reports/2026/09/2026-09-03_2026-09-04/report-sessione.md)
- [Sessione del 2 e 3 settembre 2026](../session-reports/2026/09/2026-09-02_2026-09-03/report-sessione.md)
- [Sessione del 1 e 2 settembre 2026](../session-reports/2026/09/2026-09-01_2026-09-02/report-sessione.md)

### Sessioni di agosto 2026

- [Sessione del 31 agosto e 1 settembre 2026](../session-reports/2026/08/2026-08-31_2026-09-01/report-sessione.md)
- [Sessione del 26 e 27 agosto 2026](../session-reports/2026/08/2026-08-26_2026-08-27/report-sessione.md)
- [Sessione del 15 e 16 agosto 2026](../session-reports/2026/08/2026-08-15_2026-08-16/report-sessione.md)
- [Sessione del 14 e 15 agosto 2026](../session-reports/2026/08/2026-08-14_2026-08-15/report-sessione.md)
- [Sessione del 10 e 11 agosto 2026](../session-reports/2026/08/2026-08-10_2026-08-11/report-sessione.md)

### Sessioni di luglio 2026

- [Sessione del 16 e 17 luglio 2026](../session-reports/2026/07/2026-07-16_2026-07-17/report-sessione.md)
- [Sessione del 15 e 16 luglio 2026](../session-reports/2026/07/2026-07-15_2026-07-16/report-sessione.md)
- [Sessione del 14 e 15 luglio 2026](../session-reports/2026/07/2026-07-14_2026-07-15/report-sessione.md)

## Baseline iniziale

Audit di sola lettura della build Pages baseline `041d76258229246e9335812bfd45d0dbebc90a30`: 27 PDF, 54 pagine, senza errori pypdf. Tutti hanno titolo e testo estraibile. Nessuno dichiara `/Lang`, `/StructTreeRoot` o `/MarkInfo/Marked`. [Inventario](evidence/BKL-050-PDF-BASELINE-2026-12-17.json). Non è un audit completo PDF/UA; ordine di lettura, semantica delle tabelle, titoli strutturali e assistive technology restano da verificare. Classificazione Q5-PDF-01: Major per assenza sistematica di lingua e struttura nelle evidenze documentali; correggere i generatori futuri preservando originali storici.

Il workflow analyze-session-automatic installa reportlab non fissato. In ambiente isolato BKL-050 è stato testato ReportLab 5.1.3. Un generatore clonato con `lang="it-IT"` passato a SimpleDocTemplate ha prodotto un PDF sintetico con /Lang corretto e confronto pypdf PASS di testo, titolo e numero di pagine rispetto al generatore originale. Nessuna struttura tag aggiunta; non attestare PDF/UA. La correzione locale del generatore è stata implementata e verificata anche tramite test sintetico riutilizzabile `.github/scripts/test-bkl050-pdf.py`, con esito PASS. Il futuro rilascio del generatore richiede gate propri e coordinamento con altre attività che toccano la pipeline scientifica. Nessuna rigenerazione dei 27 documenti esistenti autorizzata da questo audit.

Prossimo passo: integrare i controlli in CI e completare la review del cambio del parametro lingua. Valutare HTML accessibile equivalente oppure un motore di PDF taggati con budget, licenza, compatibilità, qualità e riproducibilità riesaminati prima di qualsiasi sostituzione del generatore. Verificare che il contenuto scientifico e la provenienza restino invariati; eventuali derivati conservano l'identità storica e sono pubblicati attraverso i gate applicabili.

## Equivalenza delle alternative HTML e correzione semantica

Audit su 27 coppie PDF/Markdown storiche: 594/594 valori KPI comuni, 27/27 identità e stato, 30/30 motivazioni di stato, date ed esclusioni temporali 27/27 coerenti, note di attribuzione incerta presenti dove applicabili. [Evidenza](evidence/BKL-050-PDF-HTML-EQUIVALENCE-2026-12-17.json). Non dimostra equivalenza completa delle note metodologiche né conformità PDF/UA. Riproduzione con `.github/scripts/audit-bkl050-pdf-equivalence.py --root docs/session-reports --output <report.json> --strict` con pypdf 7.2.0; gate previsto in Developer Foundation.

Su build completa delle 27 alternative HTML: un H1 e tabella con intestazioni presenti; celle KPI erano TD senza associazione esplicita di riga. Hook MkDocs limitato ai report e all'indice: intestazioni di riga e colonna con scope, nomi accessibili dei link HTML/PDF con identificativo della sessione; contenuti sorgente preservati. Test `.github/scripts/test-bkl050-report-html.py` PASS 27 report e indice, valori tabella uguali al Markdown. Il generatore indice mantiene la nuova meta description: rigenerazione su copia sintetica della struttura di file e storico reale, output identico all'indice corrente. CI ripete su build completa. Restano da verificare lettura AT, contrasto e semantica completa.

## Prova sintetica di struttura PDF

Chromium 159.0.8154.58 con Playwright 1.62.1, due documenti derivati da HTML sintetico con pagina italiana, titolo, heading e tabella con scope. Nessuna risorsa esterna. Il controllo senza tagged non presenta /Lang, /StructTreeRoot o MarkInfo; il candidato con tagged presenta it-IT, struttura marcata, H1/H2/P/Table/TR, quattro TH e due TD, due scope Column e due Row. Il contenuto campionato è presente in entrambi. [Evidenza](evidence/BKL-050-TAGGED-PDF-PROBE-2026-12-17.json). [API Playwright PDF](https://playwright.dev/docs/api/class-page#page-pdf), [validazione veraPDF](https://docs.verapdf.org/validation/). Riproduzione `node .github/scripts/probe-bkl050-tagged-pdf.cjs <directory-esistente>` con Chromium disponibile; usare la scansione pypdf esistente sul risultato. Le prove sono circoscritte alla struttura, non attestano PDF/UA, non modificano il generatore produttivo o gli originali storici. Restano verifica con validatore specifico, ordine di lettura, font, metadati, equivalenza scientifica e scelta tecnica governata prima di una migrazione della pipeline.

Retest browser su indice report e alternativa HTML di una sessione, Chrome 390/1440 CSS px, temi chiaro/scuro: 8/8 senza violazioni axe, overflow o errori JS; otto risultati color-contrast incomplete per verifica manuale. L'indice espone 27 intestazioni di riga e il report campionato 29. [Evidenza](evidence/BKL-050-REPORT-HTML-AXE-2026-12-17.json). Build Pages strict PASS, test HTML e metadata/logo PASS.

## Estensione del campione dopo lo studio LTE e prova PDF/UA-1

Sulla build di PR #679 i 27 report e i tre PDF dello studio LTE falliscono tutti il profilo automatico PDF/UA-1. veraPDF CLI 1.30.4 ha elaborato 30 file su 30 senza errori di esecuzione. Le regole comuni fallite comprendono struttura, lingua e metadati. I 27 report falliscono anche 7.21.4.1 test 1, relativo all'incorporamento dei font. Due documenti LTE hanno ulteriori rilievi sulle annotazioni. [Risultati per file, hash e regole](evidence/BKL-050-VERAPDF-2026-12-17.json). La precedente comparazione KPI riguarda solo i report di sessione. Resta da controllare separatamente la disponibilità di alternative accessibili per grafici e mappe LTE.

| Controllo sintetico | Verifiche fallite |
| --- | ---: |
| Chromium senza tag | 31 |
| Chromium con tag | 1 |
| Copia con tag, XMP, identificativo del profilo e titolo visualizzato | 0 su 789 |

Il secondo campione falliva la regola 7.1 test 8 per il flusso di metadati mancante. Il terzo conserva il testo estratto. Identificativo PDF/UA riservato al campione di laboratorio. Nessuna certificazione o modifica dei file pubblicati. Prima di adottare il metodo occorrono verifica semantica, ordine di lettura, uso con tecnologie assistive ed equivalenza completa sui report rappresentativi.

### Riproduzione locale

Usare un percorso di lavoro vuoto esterno al repository, build in site, Playwright con Chrome, pypdf 7.2.0 e [veraPDF CLI](https://docs.verapdf.org/cli/validation/) 1.30.4. Nel test è stato usato Temurin 21.0.13.1 e verificata la firma del pacchetto ufficiale. Conservare XML e fixture fuori dall'area pubblica. Rigenerare le evidenze dalla stessa build senza cambiare i file fra scansione e riepilogo.

~~~sh
node .github/scripts/probe-bkl050-tagged-pdf.cjs "$WORK"
python .github/scripts/probe-bkl050-ua.py "$WORK/bkl050-tagged-probe-true.pdf" "$WORK/fixture.pdf"
verapdf -f ua1 --format xml -r site > "$WORK/portal.xml"
verapdf -f ua1 --format xml "$WORK/bkl050-tagged-probe-true.pdf" "$WORK/bkl050-tagged-probe-false.pdf" > "$WORK/probe.xml"
verapdf -f ua1 --format xml "$WORK/fixture.pdf" > "$WORK/fixture.xml"
python .github/scripts/audit-bkl050-verapdf.py site "$WORK/portal.xml" "$WORK/probe.xml" "$WORK/fixture.xml" "$WORK/ua.json"
~~~

Confronto GET pubblico su 30/30 file HTTP 200 con SHA-256 corrispondente alla build il 17 dicembre. [Controllo strutturale](evidence/BKL-050-PDF-STRUCTURE-EXTENDED-2026-12-17.json) su 81 pagine con testo estraibile. Nessun file ha lingua o struttura dichiarate. Manca anche il titolo in Profili-DEM-Fresnel.pdf. Lo studio LTE ha una pagina HTML con sintesi, tabelle e dati scaricabili, la cui equivalenza completa resta da provare.

## Inventario aggiornato dopo PR #680

Il merge da31f9227 aggiunge l'audit router e sostituisce il PDF dei profili. Le rilevazioni precedenti restano riferite alla versione della PR #679. Nuova scansione dei file in docs con gli stessi strumenti e controlli sintetici. Tutti i 31 PDF (27 report e 4 documenti LTE, 88 pagine) falliscono il profilo automatico PDF/UA-1. Mancano lingua e struttura su tutti, e il titolo per i profili. L'audit router ha anche una versione Markdown. Restano da verificare equivalenza, ordine di lettura e accessibilità delle alternative.

[Struttura dopo PR #680](evidence/BKL-050-PDF-STRUCTURE-PR680-2026-12-17.json) e [regole veraPDF e SHA-256 dopo PR #680](evidence/BKL-050-VERAPDF-PR680-2026-12-17.json).

## Q5 — conversione sperimentale dei report HTML

Baseline 8e5a57219. I 27 report Markdown coincidono con la build e con gli articoli online per 2.197 elementi ordinati, comprese 387 voci di elenco. Confrontati titoli, paragrafi, celle e voci dopo rimozione della sintassi Markdown, navigazione e link permanenti. Non si presume equivalenza integrale con i PDF storici.

Le copie locali da HTML con tag (Chrome, Playwright) fallivano tutte veraPDF 1.30.4 UA-1. In ognuna le regole 7.2 test 20, 7.1 test 5 e 7.1 test 8 segnalavano figli di LI fuori dal corpo della voce, Strong privo di mappatura e flusso XMP mancante. Il prototipo conserva Lbl, raggruppa il contenuto in LBody aggiornando i riferimenti ai genitori, mappa Strong su Span e imposta titolo, metadati e identificativo sperimentale PDF/UA-1. La mappatura non garantisce che l'enfasi sia percepita.

Dopo il trattamento 27/27 copie superano il profilo automatico, con 54 pagine, 387 LBody e 31 intestazioni per tabella. Testo estratto, flussi di contenuto pagina e riquadri MediaBox e CropBox coincidono tra le due varianti. Il confronto con il testo HTML ignora spazi, punti elenco e spazi a larghezza zero. [Risultati per sessione](evidence/BKL-050-SESSION-UA-LAB-2026-12-17.json). Restano prove di lettura assistita, verifica visiva e confronto con gli originali. Nessuna certificazione o pubblicazione delle copie, nessuna modifica al generatore. I quattro PDF LTE sono esclusi da questo prototipo.

### Riproduzione

Usare una directory vuota fuori dal repository, percorsi assoluti REPO e SITE per checkout e build Pages, Playwright 1.62.1, DSG_BROWSER_CHANNEL=chrome, pypdf 7.2.0 e veraPDF CLI. Conservare file, log e XML solo localmente. La prima verifica deve rilevare gli errori descritti. Confrontare poi il riepilogo di entrambe le esecuzioni e verificare che nessun job sia fallito.

~~~sh
node "$REPO/.github/scripts/probe-bkl050-session-html.cjs" "$SITE"
verapdf -f ua1 --format xml -r session-ua-local > before.xml
python "$REPO/.github/scripts/probe-bkl050-session-structure.py"
verapdf -f ua1 --format xml -r session-ua-lab > after.xml
~~~

## Q5 — ordine logico e confronto grafico

Dopo la prova di conversione, nella stessa directory di laboratorio eseguire `python "$REPO/.github/scripts/test-bkl050-session-reading.py"` con pypdf 7.2.0, pypdfium2 5.15.2 e Pillow 12.3.0. Test circoscritto alle due varianti generate da Chrome per i 27 report. [Risultati per sessione](evidence/BKL-050-READING-ORDER-2026-12-17.json).

La visita di StructTreeRoot ricostruisce il testo per identificatore del contenuto marcato e pagina, verificando i riferimenti inversi in ParentTree. Su 2.993 riferimenti nessun duplicato, testo orfano o testo privo di marcatura rilevato. Ordine logico coerente con il testo HTML in 27/27 casi dopo normalizzazione NFKC e rimozione di spazi e marcatori elenco. Verificate 387 voci con Lbl e LBody. Ogni tabella ha 29 intestazioni di riga e due di colonna.

PDFium a scala 2 restituisce pixel identici su 54/54 pagine delle copie prima e dopo la correzione dei tag. Controllo visivo delle due pagine della sessione 6–7 settembre, inclusa la nota sugli eventi incerti. I risultati non attestano resa su ogni lettore o equivalenza con la grafica storica. Restano il collaudo con tecnologie assistive e la riconciliazione della dicitura «RAW conservati» negli originali con «Log originali conservati» nel testo HTML, tenendo conto del [rilievo Q3](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md).

## Q5-PDF-02 — attribuzione e alternative HTML, 18 dicembre 2026

Il controllo precedente accettava una copia in memoria del testo PDF senza attribuzione temporale, con fuso sostituito o metodo alterato. In assenza di date il confronto su un elenco vuoto risultava positivo. Il controllo aggiornato richiede le informazioni in entrambe le rappresentazioni e le confronta con session-metrics.json. Verifica anche identità, ora locale, fuso e impronta SHA-256 del manifest. Su 27 coppie, 594 KPI comuni e 30 motivazioni di stato coerenti. Verificate le indicazioni sui cinque pacchetti tecnici e sull’unica sessione con attribuzione parziale degli eventi PHD2.

Il PDF riporta «RAW conservati» e il Markdown «Log originali conservati» in tutte le 27 sessioni. Entrambe le frasi documentano la conservazione. Il confronto delle impronte dei manifest non risolve la difformità di 21 file RAW di luglio documentata in [Q3](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md). Nessun documento storico modificato.

L’[indice dei report](../session-reports/index.md) identifica la colonna HTML e spiega i limiti dei PDF storici. La verifica del sito controlla che le 27 alternative siano elencate, con destinazioni HTML e PDF della sessione corretta e intestazioni accessibili. Restano aperte la verifica manuale con tecnologie assistive e la conformità PDF/UA.

Riproduzione dalla radice con pypdf 7.2.0 e build strict Pages in SITE. Conservare il JSON completo fuori dal repository.

~~~sh
python .github/scripts/test-bkl050-pdf-equivalence.py
python .github/scripts/audit-bkl050-pdf-equivalence.py --root docs/session-reports --sessions data/sessions --output ../report-check.json --strict
python .github/scripts/test-bkl050-report-html.py --site SITE
~~~

[Risultati per sessione](evidence/BKL-050-REPORT-ATTRIBUTION-2026-12-18.json)

## Q5-REPORT-03, 19 dicembre 2026

Campione pubblico sul commit 0c69e2ab1. Scaricati 65 file, inclusi i 31 PDF identici byte per byte al checkout e le relative alternative HTML. Nei 27 report di sessione, 2.197 blocchi ordinati confrontati con il Markdown, inclusi titoli, stato, celle, anomalie, note, attribuzione temporale e il caso PHD2 incerto. Confronto separato con i PDF di sessione, 594 KPI comuni su 594 e 27 verifiche di stato e identità riuscite. Tre trascrizioni LTE verificate con pypdf 7.2.0 su 15 pagine e 58 annotazioni. Per il quarto PDF il riscontro riguarda i dati delle tabelle rispetto al JSON, 19 profili, 1.539 campioni e 12.474 celle, senza attestare equivalenza visiva dei grafici. I quattro link alle alternative HTML precedono i PDF nelle rispettive righe.

Dopo la build Pages eseguire `python .github/scripts/test-bkl050-report-content.py` e `python .github/scripts/test-bkl050-report-html.py --site site`. Il primo respinge alterazioni di stato, omissioni, inversioni, perdita del titolo e abbinamenti LTE errati. Il secondo verifica contenuto, intestazioni, collegamenti e byte dei PDF. [Evidenza](evidence/BKL-050-REPORT-CONTENT-2026-12-19.json). Nessuna dichiarazione di conformità PDF/UA.

## Q5-PDF-03, 19 dicembre 2026

PR #810 integrata e verificata su Pages. Q5 e Q8. Numerazione verificata su 126 pagine di 31 copie PDF locali. Originali invariati, Q5-PDF-01 e Q10 aperte. La prima prova superava veraPDF ma ereditava la trasformazione di Chrome. Il confronto Poppler la respinge alla prima pagina del rapporto 14–15 luglio, con il numero in alto a sinistra. La versione corretta salva e ripristina lo stato grafico e usa Vera incorporato a 10 punti.

Dalle copie con segnalibri di Q5-PDF-02 eseguire in ordine `python .github/scripts/probe-bkl050-pdf-pagination.py SESSIONI LTE DESTINAZIONE` e `python .github/scripts/test-bkl050-pdf-pagination.py SESSIONI LTE DESTINAZIONE` con percorsi esterni e destinazione nuova. Usare pypdf 7.2.0, ReportLab 5.1.3, Pillow e pdftoppm nel PATH. Ripetere veraPDF 1.30.4 con profilo ua1 sulla destinazione.

A 740 pixel sul lato lungo le differenze sono limitate al margine inferiore libero, al centro. Verificati testo estratto, flussi originali, geometria, 217 segnalibri e 60 annotazioni. Controllo visivo a campione su A4 e A3. I 31 esiti automatici positivi non certificano la fruibilità. [Evidenza](evidence/BKL-050-PDF-PAGINATION-2026-12-19.json).

## Q5-PDF-04, 19 dicembre 2026

PR #812 integrata e verificata su Pages. Q5 e Q8. Ordine logico verificato su 31 PDF numerati locali. Resta la prova con lettore di schermo. Q5-PDF-01 e Q10 aperte. Usare le sorgenti di laboratorio comprensive dei file di testo e dei riferimenti JSON e le copie numerate di Q5-PDF-03. Con le dipendenze del test di lettura eseguire `python .github/scripts/test-bkl050-session-reading.py --numbered session-ua-local lte50-raw DESTINAZIONE` e `python .github/scripts/test-bkl050-reading-failures.py lte50-raw DESTINAZIONE`.

Verificati 19.087 riferimenti e 169.322 caratteri normalizzati su 126 pagine. Il confronto applica NFKC e ignora spazi, pallini e spazi a larghezza zero. Ogni pagina ha un solo artefatto di numerazione con testo atteso, separato dal corpo. I 217 titoli hanno un solo H1 iniziale per documento e nessun salto in discesa nella gerarchia. Verificati 60 collegamenti LTE, 2.409 intestazioni di riga e 608 di colonna. Ripetuti anche i test sulle copie senza numerazione.

Cinque alterazioni separate di audit-v11 respinte dopo controllo positivo del campione. Il tentativo di leggere il PDF con Accessibility.getFullAXTree ha esposto il contenitore e i comandi del visualizzatore Chrome. Per la verifica assistita confrontare annunci e navigazione reale con le fonti, compreso il passaggio fra pagine della tabella profili. [Evidenza](evidence/BKL-050-PDF-READING-2026-12-19.json).

## Q5-PDF-05, 19 dicembre 2026

PR #814 integrata e verificata su Pages. Q5 e Q8. Chrome espone 64 tabelle nelle 31 alternative HTML pubblicate e nessun ruolo tabella nei 31 PDF locali numerati. Aggiunte indicazioni nel dossier LTE. Q5-PDF-01 e Q10 aperte. Chrome 159.0.8154.108 su Windows. Eseguire `node .github/scripts/probe-bkl050-native-pdf.cjs DESTINAZIONE` con Playwright, Chrome e i prototipi numerati Q5-PDF-03. Richiede accesso alle pagine pubbliche. Il controllo usa un profilo temporaneo isolato e legge solo conteggi, livelli e numeri di pagina. Il formato diagnostico interno dipende dalla versione.

Per i PDF locali il pannello chrome://accessibility/ mostra nel ramo pdfRoot 126 regioni, 60 link e 204 titoli tutti H2 a fronte di 217 titoli nei tag. Tutte le 126 diciture di numerazione compaiono nel testo esposto, una insieme al corpo. Nessun ruolo tabella o intestazione di cella. Riscontro esplorativo su questo visualizzatore, senza inferire gli annunci vocali.

Per le alternative HTML pubblicate il protocollo DevTools trova in ogni articolo un H1, tabelle e intestazioni di colonna. In totale 300 intestazioni di colonna e 2.409 di riga. Aperte con Invio anche le 19 tabelle dei profili. Impaginazione e ripetizioni delle intestazioni differiscono fra i due formati. Il confronto non certifica equivalenza o conformità. [Evidenza](evidence/BKL-050-NATIVE-PDF-2026-12-19.json).

## Q5-PDF-06, 19 dicembre 2026

PR #816 integrata e verificata su Pages. Q5 e Q8. Firefox conserva i livelli dei 217 titoli nei prototipi PDF. Le 2.409 intestazioni di riga sono riconosciute come tali solo nelle alternative HTML. Q5-PDF-01 e Q10 aperte. Usare `node .github/scripts/probe-bkl050-firefox-pdf.cjs DESTINAZIONE` con Firefox 153.0 di Playwright, i PDF numerati Q5-PDF-03 e accesso alle pagine pubbliche. Il test scorre tutte le 126 pagine e confronta i ruoli DOM di PDF.js con le istantanee ARIA di Playwright. Le misure dipendono dal visualizzatore e dal metodo di osservazione.

Nei PDF risultano 102 tabelle e 3.017 intestazioni tutte di colonna. I tag indicano 608 colonne e 2.409 righe. Le sequenze dei livelli coincidono in 31 casi su 31. Nessuna dicitura di numerazione rilevata nelle istantanee. Rilevati 134 ruoli link, inclusi elementi annidati. I 60 collegamenti effettivi hanno ricevuto il focus programmatico senza attivazione. Ciò non dimostra né duplicazioni vocali né ordine di tabulazione corretto.

Negli articoli HTML pubblicati, aperti i dettagli con Invio, il confronto con Q5-PDF-05 conferma per ciascun documento i conteggi di tabelle e intestazioni. In totale 64 tabelle, 2.409 intestazioni di riga e 300 di colonna. I profili sono suddivisi diversamente nei due formati. [Evidenza](evidence/BKL-050-FIREFOX-PDF-2026-12-19.json).

## Q5-PDF-07, 19 dicembre 2026

PR #817 integrata e verificata su Pages. Q5 e Q8. In Firefox verificati 60 link LTE con Tab e 56 passaggi inversi nelle copie PDF locali. Restano aperte le verifiche con lettori di schermo e Q10. Eseguire `node .github/scripts/test-bkl050-pdf-keyboard.cjs DESTINAZIONE lte50-raw` con Firefox 153.0 di Playwright, i prototipi numerati Q5-PDF-03 e gli elenchi JSON delle fonti. Prova locale senza interfaccia grafica. Home per i profili, Fine per le tre relazioni. La verifica inizia quando le annotazioni sono caricate. Nessuna destinazione attivata.

Controllate le URL in ordine, il focus su elementi distinti e la presenza di almeno parte del link nell’area visibile. Dall’ultimo link di ciascun documento Maiusc+Tab ha ripercorso i 56 passaggi fra link in senso inverso. Il test esclude l’ultimo link dal conteggio inverso perché è già selezionato. Il numero di pressioni può variare con il caricamento dei livelli di testo.

Nelle tre relazioni sei ulteriori Tab lasciano il focus sull’ultimo link. Nei profili il focus prosegue. Lo stesso arresto si ripete su una pagina HTML minima di due link. Questo risultato da solo non dimostra una trappola da tastiera. In tutti e quattro i PDF Ctrl+Alt+G raggiunge il campo del numero di pagina. Restano da verificare visibilità completa e annunci vocali in una sessione interattiva. [Evidenza](evidence/BKL-050-PDF-KEYBOARD-2026-12-19.json).

## Q5-PDF-08, 19 dicembre 2026

PR #818 integrata e verificata su Pages. Q5 e Q8. Firefox in modalità grafica ha raggiunto 60 collegamenti LTE nelle alternative HTML sia a 390 sia a 1.280 pixel. Prove vocali e Q10 aperte. Ripetere Q5-PDF-07 con e senza `DSG_PDF_HEADED=1`. Con la variabile impostata usare anche `node .github/scripts/test-bkl050-lte-link-focus.cjs lte50-raw` con i JSON dei riferimenti, Playwright, Firefox 153.0 e accesso al portale. In laboratorio Firefox grafico era su un desktop Windows separato, senza interazione manuale.

Nelle due modalità i 60 link PDF e i 56 passaggi inversi rispettano le sequenze attese. Ctrl+Alt+G raggiunge il numero di pagina. In tre PDF e nel controllo HTML minimo sei Tab lasciano invariato il focus finale. Le pressioni inviate da Playwright nel contenuto non provano il comportamento della tastiera fisica nella barra del browser.

Nelle quattro alternative HTML pubblicate il test individua i riferimenti per testo e URL. Dopo il posizionamento sul primo e un passo indietro, Tab raggiunge i riferimenti in ordine. Per ciascuno, almeno un frammento visibile risponde alla verifica del punto centrale della porzione sullo schermo. Tab lascia l’ultimo riferimento e Maiusc+Tab lo raggiunge nuovamente in 8 casi su 8. Nessuna attivazione dei collegamenti. Le due larghezze sono simulate. Restano da verificare annunci e visibilità integrale del focus. [Evidenza](evidence/BKL-050-LTE-FOCUS-2026-12-19.json).


## Q5-PDF-09, 19 dicembre 2026

PR #839 integrata e verificata su Pages. Q5 e Q8. Segnalibri e profili lunghi a capo nei nuovi PDF di sessione. Confrontate 54 pagine in laboratorio. Q5-PDF-01 e Q10 aperti.

I due indici HTML offrono versioni consultabili per i 27 report e i quattro PDF LTE. L'esame delle pagine generate ha individuato anche quattro riferimenti ai PDF nelle rispettive alternative LTE. Il controllo lingua del generatore risulta integrato in Developer Foundation.

Con ReportLab 5.1.3 e pypdf 7.2.0 eseguire `python .github/scripts/test-bkl050-pdf.py`. Un nome sintetico di 92 caratteri superava la cella utile di 136 punti. Il test misura le righe estratte, confronta il nome completo e verifica la pagina di destinazione dei segnalibri. Un secondo caso con 1.800 lettere Z verifica la conservazione del testo e la ripetizione delle intestazioni sulle pagine successive.

Con gli stessi 27 JSON normalizzati associati ai report, eseguire in cartelle temporanee il generatore della revisione 65d96e75e e quello aggiornato con le opzioni `--metrics` e `--output`. Confrontare il testo estratto pagina per pagina, verificare lingua italiana e titolo di ogni segnalibro nella pagina di destinazione. Testo invariato su 54 pagine e 108 destinazioni verificate. Nessun PDF archiviato sostituito. Le prove non coprono lettura vocale o tag PDF/UA. [Evidenza](evidence/BKL-050-PDF-LAYOUT-2026-12-19.json).


## Q5-PDF-10, 20 dicembre 2026

PR #840 integrata e verificata su Pages. Q5 e Q8. Controllate le note metodologiche di 27 coppie PDF e Markdown e la lettura dei profili su righe e pagine successive. Q5-PDF-01 e Q10 aperti.

I PDF sintetici con profili lunghi generati dopo Q5-PDF-09 espongono il valore su diverse righe. Il controllo precedente estraeva solo la prima. Il test ora confronta il blocco tra Profili PHD2 e Campioni guida validi, accettando una separazione di parola o uno spazio al passaggio di riga. Rimuove la ripetizione di KPI e Valore al solo cambio pagina. Un nome troncato o alterato deve fallire.

La verifica usa testi distinti per formato. I PDF descrivono RMS, SQM e meteo. Il Markdown esplicita anche esposizioni tecniche, avvii di guida e codici dei campioni. La verifica rileva variazioni rispetto ai testi esaminati. Non certifica la correttezza scientifica delle frasi o il rispetto di PDF/UA.

Eseguire `python .github/scripts/test-bkl050-pdf.py`, `python .github/scripts/test-bkl050-pdf-equivalence.py` e il comando rigoroso Q5-PDF di confronto delle coppie. Developer Foundation ora si attiva anche per modifiche isolate sotto docs/session-reports. [Evidenza](evidence/BKL-050-PDF-METHODS-2026-12-20.json).


## Q5-PDF-11, incremento 113 del 20 dicembre 2026

Nella versione #846 su Pages, dopo il focus sul primo dei riferimenti di ciascun documento, Maiusc+Tab e Tab in WebKit 26.5 non riportavano al riferimento in 8 prove su 8. Difetto di navigazione da tastiera classificato Major nel perimetro testato. Nella build strict corretta gli articoli differiscono solo negli attributi tabindex zero. Audit 16 link, profili 3, relazione 33, riepilogo 15.

Ripetere la preparazione dei JSON dei riferimenti di Q5-PDF-07 ed eseguire node .github/scripts/test-bkl050-lte-link-focus.cjs lte50-raw con DSG_ENGINE chromium, firefox o webkit e DSG_BROWSER_CHANNEL chrome per Chromium. DSG_TEST_BASE_URL permette la prova locale. In sua assenza si verifica Pages. Solo GET sul sito della prova. Il confronto delle destinazioni locali usa il prefisso pubblico.

Oltre ai 60 riferimenti dei prototipi, il test verifica quattro collegamenti ai PDF originali e tre ritorni allo studio. A 390 e 1280 px nei tre motori verifica ordine di raggiungimento, testo, URL e visibilità di almeno un frammento di ogni link, poi uscita e ritorno sull'ultimo. Sono 402 verifiche su 24 combinazioni. Il test non attiva i collegamenti e non qualifica i PDF storici. Q5-PDF-01 resta aperto.

[Esiti delle prove](evidence/BKL-050-LTE-ALTERNATIVES-2026-12-20.json)


## Associazioni delle celle dei prototipi PDF

Incremento 154 del 21 dicembre 2026. Il controllo precedente verificava ordine logico, testo e numero delle intestazioni. Accettava ancora una colonna errata, una riga errata, un riferimento mancante, un identificativo duplicato e due destinazioni scambiate. Per riprodurre il confronto usare la versione di test-bkl050-session-reading.py al commit 506e3d77c e la nuova versione sulle stesse mutazioni di test-bkl050-reading-failures.py, registrando separatamente ogni esito.

Per ciascuna cella dati il test verifica i due riferimenti Headers rispetto alla posizione nella griglia e segue IDTree fino agli oggetti delle intestazioni. Verifica anche Scope, identificativi univoci e ampiezza della riga. La cella di angolo sopra le etichette delle righe non richiede un identificativo quando nessuna cella dati la usa. Questo controllo riguarda i modelli rettangolari di laboratorio senza celle unite.

Sulle copie numerate di Q5-PDF-03 eseguire le due prove di Q5-PDF-04 con Python senza ottimizzazioni.

```text
python .github/scripts/test-bkl050-session-reading.py --numbered session-ua-local lte50-raw DESTINAZIONE
python .github/scripts/test-bkl050-reading-failures.py lte50-raw DESTINAZIONE
```

[Esiti per documento](evidence/BKL-050-PDF-TABLE-HEADERS-2026-12-21.json). Su 126 pagine e 102 tabelle verificate 783 celle dei 27 report e 11.234 dei quattro documenti LTE. Dieci alterazioni respinte su copie temporanee. Le associazioni strutturali corrette non risolvono i limiti osservati nei visualizzatori Chrome e Firefox. Restano da verificare la lettura vocale e la fruibilità delle tabelle. Gli originali pubblici sono invariati.


## Tabelle HTML con Windows UI Automation

[Prova nativa su Windows](BKL-050-WCAG-PROTOCOL-2026-12-17.md#tabelle-html-con-windows-ui-automation) sulle 31 alternative HTML pubblicate. Associazioni e testo confermati per 783 celle nei report di sessione e 11.234 nei documenti LTE. La prova non copre il lettore PDF o la sintesi vocale. Q5-PDF-01 e Q10 restano aperte.


## Intestazioni di riga su Windows

[Verifica Windows](BKL-050-WCAG-PROTOCOL-2026-12-17.md#intestazioni-di-riga-su-windows) sulle 31 alternative HTML generate dopo la correzione della tabella Azioni proposte. Chrome, Edge e Firefox concordano su 12.017 celle. I PDF pubblicati restano invariati. Q5-PDF-01 e Q10 aperte.


## Continuità UPS e avvisi SMS

Il 21 dicembre l'inventario passa a 33 PDF e 99 pagine. Nessuno dei 33 dichiara lingua o struttura logica. Il PDF SMS rev. 2.0 pubblico coincide con quello analizzato. Ha testo estraibile in sei pagine. veraPDF 1.30.4 sul nuovo documento segnala 10 regole PDF/UA-1 fallite e 600 controlli falliti. [Inventario, impronte e risultati](evidence/BKL-050-SMS-2026-12-21.json).

La [trascrizione HTML](../operations/continuita-ups-avvisi-sms.md) mantiene il PDF originale e si raggiunge dai capitoli 4, 22 e 35. Confronto visivo delle sei pagine, inclusi i due schemi. Il test python .github/scripts/test-bkl050-sms.py verifica la revisione, 142 righe normalizzate, quattro destinazioni esterne, cinque associazioni dei morsetti e le sette prove del modello. Nessuna validazione elettrica o modifica agli impianti.

Con DSG_TEST_BASE_URL sul server locale eseguire node .github/scripts/test-bkl050-sms.cjs. WebKit inizialmente saltava il primo link esterno. Con tabindex pari a zero i cinque link sono raggiungibili e le sei tabelle con 42 celle dati mantengono le intestazioni. Nessun superamento della larghezza di pagina a 320 e 1280 pixel in Chrome, Firefox e WebKit. Axe su Chrome a 390 e 1440 pixel nei due temi segnala zero violazioni e due controlli incompleti per caso, color-contrast e link-in-text-block. Restano controlli manuali, lettura assistita e verifica documentale. Q5-PDF-01 resta Major aperto.

Il successivo allegato DSG-Collaudo-PowerWalker-VEVOR.pdf porta il totale a 99 pagine. Sulle cinque pagine aggiunte veraPDF 1.30.4 rileva 10 regole PDF/UA-1 fallite e 372 controlli falliti. La verifica della relativa alternativa HTML resta distinta.


## Collaudo PowerWalker e VEVOR

Il 21 dicembre la [trascrizione HTML](../operations/collaudo-powerwalker-vevor.md) affianca il PDF originale nei capitoli 4 e 35. Il [verbale in testo semplice](../assets/DSG-Verbale-PowerWalker-VEVOR.txt) si compila in locale. Sono modelli privi di risultati. Nessuna prova fisica o validazione tecnica dell'impianto. [Evidenza](evidence/BKL-050-UPS-2026-12-21.json).

Confrontate visivamente cinque pagine della revisione 1.0. Il test python .github/scripts/test-bkl050-sms.py verifica impronta, 129 righe normalizzate fra pagina e modello, riferimenti esterni e campi per nove fasi e cinque esiti. Dopo la build strict servita su loopback, impostare DSG_TEST_BASE_URL ed eseguire node .github/scripts/test-bkl050-sms.cjs. Per le due trascrizioni, verificati ordine di tabulazione, intestazioni e larghezza della pagina in Chrome, Firefox e WebKit a 320 e 1280 pixel. Per il nuovo modello sei download da tastiera identici alla sorgente. Tre tabelle e 65 celle dati.

Axe in Chrome a 390 e 1440 pixel nei due temi, per entrambe le pagine. Prima i link nel testo dipendevano dal colore. Dopo la sottolineatura permanente, zero violazioni automatiche e un controllo incompleto per caso, color-contrast. La lettura assistita resta da verificare. Il PDF originale non cambia e Q5-PDF-01 resta aperto.


## Contrasto delle alternative UPS

Il 21 dicembre nelle due pagine a 1440 pixel, dopo lo scorrimento, la voce attiva dell'indice in tema scuro aveva testo RGB 84, 136, 232 sullo sfondo 24, 38, 54. Rapporto 4,428 contro 4,5 richiesto per il testo normale. La regola comune usa ora RGB 128, 182, 255 per la voce attiva a riposo. Il minimo misurato sale a 7,341. Focus e passaggio del mouse mantengono le proprie regole.

[Confronto prima e dopo](evidence/BKL-050-DOCUMENT-CONTRAST-2026-12-21.json). Due documenti, due temi e larghezze 390 e 1440 pixel in Chrome. Su 1450 occorrenze di elementi misurati nei vari scenari si passa da due sotto soglia a zero. Il minimo nel corpo degli articoli supera 4,77. Il test di navigazione verifica il colore attivo dopo lo scorrimento anche in Firefox e WebKit a 1280 pixel.

Per ripetere la misura servire la build su 127.0.0.1, impostare DSG_TEST_BASE_URL e DSG_BROWSER_CHANNEL=chrome, poi eseguire node .github/scripts/audit-bkl050-document-contrast.cjs contrast.json. Le schermate con e senza testo identificano i punti dei glifi visibili e lo sfondo dipinto. Il confronto usa il colore CSS e le opacità, con soglie 4,5 e 3 per i caratteri grandi. La misura riguarda il testo campionato a intervalli di scorrimento verticale, senza coprire tutte le posizioni orizzontali delle tabelle, i contenuti generati o le interazioni. Il controllo automatico integra i casi incompleti di Axe. Restano le prove manuali e di lettura assistita.


## Intestazioni delle due trascrizioni UPS

Verificata la grafia originale delle intestazioni e la corrispondenza delle associazioni per 65 celle del collaudo e 42 degli avvisi SMS. [Protocollo e limiti](BKL-050-WCAG-PROTOCOL-2026-12-17.md#tabelle-ups-e-celle-vuote). La prova riguarda le pagine HTML. Q5-PDF-01 resta aperto.


## Prototipi UPS con struttura logica

Il 22 dicembre due copie locali ricavate dalle alternative HTML superano il profilo automatico PDF/UA-1 di veraPDF 1.30.4. [Risultati e impronte](evidence/BKL-050-UPS-TAGGED-2026-12-22.json). Il primo tentativo ometteva le celle vuote e produceva due errori 7.2 test 43. Nel verbale stampato un trattino lungo con legenda identifica ciascuno dei 60 campi. I campi conclusivi rientrano nella pagina 5. Il modello TXT compilabile resta collegato.

Controllati testo logico, 107 associazioni di celle, 9 collegamenti, 53 segnalibri e 11 pagine. Il confronto PDFium conferma la stessa resa prima e dopo il trattamento dei tag. Con Poppler la numerazione modifica solo il margine libero e resta fuori dal testo logico. I documenti di prova sono esplicitamente esclusi dall'uso operativo. Nessuna sostituzione dei due originali. Restano necessarie verifica assistita, revisione di equivalenza e accettazione. Q5-PDF-01 resta aperto.

Per ripetere da una build strict in site con Chrome, Playwright, pypdf, ReportLab, pypdfium2, Pillow e Poppler disponibili, usare directory nuove fuori dal checkout. Impostare DSG_BROWSER_CHANNEL su chrome. I comandi da eseguire dalla radice sono i seguenti.

~~~text
node .github/scripts/probe-bkl050-ups-pdf.cjs site ../ups-raw
python .github/scripts/probe-bkl050-lte-structure.py ../ups-raw ../ups-fixed
python .github/scripts/test-bkl050-session-reading.py --ups ../ups-raw ../ups-fixed
python .github/scripts/test-bkl050-pdf-outlines.py ../ups-raw ../ups-fixed ../ups-raw
python .github/scripts/probe-bkl050-pdf-pagination.py --ups ../ups-fixed ../ups-numbered
python .github/scripts/test-bkl050-pdf-pagination.py --ups ../ups-fixed ../ups-numbered
python .github/scripts/test-bkl050-session-reading.py --ups-numbered ../ups-raw ../ups-numbered
verapdf --flavour ua1 --format xml ../ups-numbered
~~~


## Lettori dei prototipi PDF

Il 22 dicembre sono state confrontate le 33 copie numerate di laboratorio con le pagine HTML pubblicate. [Risultati per documento e impronte](evidence/BKL-050-PDF-READERS-2026-12-22.json). Le misure riguardano il software indicato, senza lettura vocale e senza sostituire i PDF originali.

| Lettore e contenuto | Titoli | Tabelle | Intestazioni di riga | Celle dati |
| --- | ---: | ---: | ---: | ---: |
| Chrome, PDF | 221 | 0 | 0 | 0 |
| Firefox, PDF.js | 270 | 111 | 0 | 12124 |
| Chrome, HTML | 252 | 73 | 2447 | 12124 |

Chrome espone le 137 pagine come regioni, ma senza ruoli tabellari. Firefox conserva i livelli dei 270 titoli e presenta come intestazioni di colonna anche le 2447 di riga. La suddivisione delle tabelle dei profili LTE in parti per la stampa spiega il diverso numero di tabelle e titoli. Le celle dati corrispondono per documento. La misura precedente di 108 celle per audit-v11 era incompleta perché lo script ignorava una riga e una cella fra apici. Il controllo corretto riscontra 109 celle e confronta i conteggi della struttura di PDF.js con la rappresentazione Playwright. Ripristinato anche il conteggio delle sezioni aperte nel controllo Chrome.

Sui due prototipi UPS Chrome espone 17 titoli su 53. Firefox espone 107 celle e tratta come colonne le 38 intestazioni di riga. Nelle tre prove Firefox senza finestra visibile, i nove collegamenti sono raggiungibili in ordine, con ritorno tramite Maiusc e Tab. Dopo l'ultimo link del collaudo sei pressioni di Tab lasciano invariato il focus come nella pagina HTML di controllo. Nel documento SMS il focus cambia. Ctrl+Alt+G raggiunge il numero di pagina in entrambi. Queste prove non dimostrano un blocco della tastiera su dispositivi reali.

Ripetere con Playwright, Chrome e Firefox. Per le 31 copie precedenti eseguire i primi due comandi senza --ups sulla rispettiva cartella. Mantenere le alternative HTML e verificare separatamente il comportamento con tecnologie assistive reali.

~~~text
node .github/scripts/probe-bkl050-native-pdf.cjs ../ups-numbered --ups
node .github/scripts/probe-bkl050-firefox-pdf.cjs ../ups-numbered --ups
node .github/scripts/test-bkl050-pdf-keyboard.cjs ../ups-numbered ../ups-raw --ups
~~~


## Confronto dei 33 originali pubblicati

Il 22 dicembre le 33 risposte HTTP 200 di tipo application/pdf coincidono byte per byte con le copie di a4018ef62. Sulle 99 pagine il testo risulta estraibile. Mancano lingua, struttura logica e indicatore di marcatura in tutti i file. Profili-DEM-Fresnel.pdf manca anche del titolo. Questi indicatori non dimostrano conformità WCAG o PDF/UA. Q5-PDF-01 resta Major. I prototipi accessibili restano separati dagli originali.

[Impronte e risultati per documento](evidence/BKL-050-PDF-PUBLIC-2026-12-22.json). Eseguire python .github/scripts/audit-bkl050-pdf.py --site docs --output pdf-public.json --compare-pages. La verifica facoltativa rifiuta rinvii, MIME errato, dati parziali o diversi e restituisce errore dopo aver scritto il rapporto. Senza --compare-pages il controllo resta locale. Eseguire python .github/scripts/test-bkl050-pdf.py per la regressione offline.

Dopo la PR #1002 una prima lettura del PDF SMS alle 13:37 UTC differiva dalla revisione 3 appena integrata. Dopo il [deploy](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/51071344241) tutte le 33 copie coincidono con d24b1ea82. Solo il PDF SMS ha cambiato impronta. Restano 99 pagine e 33 documenti senza struttura. La trascrizione aggiornata supera il controllo su 148 righe. Le verifiche sui prototipi precedenti non coprono la revisione 3. Occorre ripetere la verifica delle tabelle, dei collegamenti e del prototipo accessibile.


## Riesame UPS con revisione 3 SMS

Il 22 dicembre, su acd733b90, le copie di laboratorio ricavate dalla build strict includono la revisione 3 degli avvisi SMS e il collegamento aggiornato alla guida LCD nel collaudo. Il documento SMS passa da 42 a 48 celle dati e da cinque a dieci link. Il collaudo mantiene 65 celle dati e quattro link. Confermati 53 segnalibri, 11 pagine, testo logico, associazioni delle 113 celle, annotazioni e numerazione. Nessuna differenza di resa dopo il trattamento dei tag in PDFium. Controllate anche le sei pagine SMS con Poppler. Entrambe le copie superano il profilo automatico PDF/UA-1 di veraPDF 1.30.4. [Risultati e impronte](evidence/BKL-050-UPS-REV3-2026-12-22.json).

Chrome espone 18 titoli su 53 e nessuna tabella nei PDF. Firefox espone 53 titoli, nove tabelle e 113 celle ma considera di colonna anche le 40 intestazioni di riga. In Firefox senza finestra visibile il percorso Tab raggiunge i 14 link e Maiusc+Tab torna ai precedenti senza tagli visibili. Nel collaudo, dopo l'ultimo link il focus rimane invariato per sei pressioni come nella pagina di controllo. Nel documento SMS il focus cambia. La scorciatoia per il numero di pagina funziona su entrambi.

Ripetere la sequenza di generazione e le tre prove browser descritte sopra con gli script aggiornati e directory nuove. I risultati precedenti restano riferiti alle vecchie copie. Prototipi esclusi dall'uso operativo, nessuna sostituzione dei PDF pubblicati. Restano da completare verifica con lettore di schermo, equivalenza editoriale e accettazione. Q5-PDF-01 resta Major.


## Verifica della lunghezza HTTP dei PDF

Il 22 dicembre il controllo precedente ha accettato in laboratorio una risposta di 18 byte identici al file atteso con Content-Length 19 e una con valore non numerico. La lettura limitata poteva terminare senza eccezione anche con un byte mancante. Il confronto verifica ora anche la lunghezza dichiarata. Una risposta senza Content-Length resta ammessa se la lettura termina regolarmente e i dati coincidono. Le prove includono il trasferimento a blocchi completo e interrotto.

[Nuovo controllo su 33 copie](evidence/BKL-050-PDF-TRANSFER-2026-12-22.json). Tutte le letture pubbliche hanno restituito i byte attesi. sha256 identifica il file locale, received_sha256 il corpo PDF ricevuto dopo i controlli di trasporto. Il difetto era nel verificatore. Nessuna prova di un PDF pubblico troncato. Q5-PDF-01 resta aperto. Ripetere i comandi del confronto dei 33 originali pubblicati.


## Verbale SMS compilabile in locale

Il 23 dicembre la trascrizione della pagina 6 elencava le prove senza offrire un modello modificabile. Lacuna Minor. Il [verbale in testo semplice](../assets/DSG-Verbale-SMS.txt) riprende dalla revisione 3.1 avvertenze, sette prove in ordine e campi conclusivi. Esito, ora, ritardi e anomalie si compilano per ciascuna prova nella copia locale. Nessuna prova sul posto o variazione delle condizioni operative.

Eseguire python .github/scripts/test-bkl050-sms.py e, su build strict locale con DSG_TEST_BASE_URL e DSG_ENGINE, node .github/scripts/test-bkl050-sms.cjs. A 320 e 1280 px in Chrome, Firefox e WebKit i due modelli si scaricano con Invio dopo navigazione Tab. Verificati nome, byte, assenza di overflow e sottolineatura nei due temi. [Risultati e impronta UTF-8 con fine riga LF](evidence/BKL-050-SMS-FORM-2026-12-23.json).

Ripetuta la sequenza per i prototipi UPS con struttura logica, inclusa la prova Firefox da tastiera. Restano 11 pagine e 53 segnalibri. I link passano da 14 a 15. Entrambi i prototipi superano il controllo automatico veraPDF PDF/UA-1. In Firefox senza finestra visibile il focus resta sul link finale dopo sei Tab, come nel controllo HTML. Ctrl+Alt+G raggiunge il numero di pagina. Nessuna conclusione sul comportamento con lettore di schermo. I 33 originali restano invariati e Q5-PDF-01 resta aperto.


## Tastiera nei PDF originali

Il 23 dicembre tutti i 33 PDF su Pages coincidono con le copie locali. Cinque contengono annotazioni di collegamento. Il controllo precedente esaminava i prototipi e accettava anche un link parzialmente visibile. Il nuovo controllo confronta pagina, ordine e URL con le annotazioni estratte da pypdf e segnala anche tagli parziali e centro coperto. [Evidenza](evidence/BKL-050-ORIGINAL-KEYBOARD-2026-12-23.json).

Firefox 153 automatizzato a 1280 per 720, con e senza finestra, raggiunge in entrambe le modalità 69 link con Tab e ripercorre 64 passaggi con Maiusc+Tab. Il ritorno parte dall'ultimo link di ogni file. Nessuna destinazione aperta. Il centro dei link resta visibile. Il quarto link a pagina 1 del PDF SMS, connettori RUT955, sporge di circa 3,15 pixel CSS anche dopo 500 ms in avanti. Osservazione Minor da riesaminare sul candidato finale. Nella [trascrizione HTML](../operations/continuita-ups-avvisi-sms.md) il link supera la prova. Sui 15 link delle due trascrizioni UPS si verificano tre punti per frammento a 320 e 1280 pixel in Chrome, Firefox e WebKit, per 90 passaggi riusciti nel tema scuro.

Nel PDF Audit e nel Riepilogo LTE sei Tab aggiuntivi mantengono il focus finale, come nel controllo HTML minimo. Negli altri tre originali il primo Tab cambia la condizione osservata. Ctrl+Alt+G raggiunge il numero di pagina in tutti e cinque. Queste prove automatiche non stabiliscono la presenza di una trappola da tastiera o la leggibilità con sintesi vocale. Q5-PDF-01 aperto.

Dalla radice con pypdf e Playwright, eseguire python .github/scripts/audit-bkl050-pdf.py --site docs --output pdf.json --compare-pages e node .github/scripts/test-bkl050-pdf-keyboard.cjs --originals. Ripetere il secondo comando impostando DSG_PDF_HEADED a 1. I campi partial e obscured sono osservazioni da esaminare anche con codice di uscita zero. Per le alternative usare test-bkl050-sms.cjs sulla build locale come descritto sopra.


## Alternative HTML dai capitoli

Il 23 dicembre WebKit a 320 pixel saltava la trascrizione SMS premendo Tab dal PDF nel capitolo 4. Difetto di navigazione Minor. Ora le cinque coppie PDF e HTML nei capitoli 4, 22 e 35 usano tabindex pari a zero. Due etichette generiche indicano anche il formato PDF. I documenti e le istruzioni operative restano invariati.

Con Beautiful Soup 4 eseguire python .github/scripts/audit-bkl050-pdf-links.py seguito dalla directory della build strict. Su 1.116 HTML risultano 36 riferimenti con alternativa nello stesso contesto e sei rimandi al PDF dalla trascrizione stessa. Tutti i 33 PDF sono rappresentati. Le segnalazioni per tabulazione esplicita assente scendono da dieci a zero. Il test statico verifica i percorsi, senza stabilire equivalenza editoriale.

Su build locale eseguire node .github/scripts/test-bkl050-sms.cjs con DSG_TEST_BASE_URL e DSG_ENGINE. Nei 30 casi a 320 e 1280 pixel in Chrome, Firefox e WebKit, dal PDF Tab porta alla trascrizione, Maiusc+Tab torna al PDF e Tab seguito da Invio apre la pagina HTML con il modello scaricabile. Confermati i dodici download locali dei due modelli. [Risultati](evidence/BKL-050-CHAPTER-LINKS-2026-12-23.json). Q5-PDF-01 resta aperto.


## Controllo automatico degli accessi alle alternative HTML

Il 23 dicembre il controllo precedente accettava sei casi sintetici errati. Una trascrizione che rimandava al PDF poteva essere l'unica pagina a citarlo. Un documento omonimo in una cartella diversa poteva essere associato alla trascrizione corrente. Altri quattro casi riguardavano hidden, aria-hidden, inert o template. Una pagina mancante veniva giustamente respinta ma senza una diagnosi sintetica. Difetto Minor nel verificatore. [Confronto delle due versioni](evidence/BKL-050-PDF-ALTERNATIVE-GATE-2026-12-23.json).

Ogni PDF deve avere almeno un riferimento da una pagina diversa dalla trascrizione, con i due collegamenti nello stesso contesto e tabindex pari a zero. La verifica considera il percorso del documento e gli antenati dei link. Per nuovi PDF aggiungere il percorso e la relativa alternativa, salvo i report generati secondo la convenzione di sessione.

Con Beautiful Soup 4.15.0 eseguire python .github/scripts/test-bkl050-pdf-links.py e python .github/scripts/audit-bkl050-pdf-links.py site. Tutti i 14 test superati. Sulla build locale precedente con i capitoli corretti, 33 PDF, 36 coppie e sei riferimenti dalle trascrizioni. Il workflow docs.yml esegue entrambe le prove sulla build Pages dopo le modifiche pertinenti, senza permessi di pubblicazione. Restano separati i controlli CSS, di tastiera e di equivalenza del contenuto. Q5-PDF-01 aperto.


## Testo e collegamenti delle copie UPS

Il 24 dicembre 2026 il confronto delle copie numerate di laboratorio con le trascrizioni HTML della build locale e di Pages ha dato lo stesso esito. Ciascuna delle 11 pagine corrisponde alla rispettiva sezione per sequenza di parole, numeri, punteggiatura e destinazioni delle annotazioni. La copia SMS contiene 1.864 elementi di testo e 11 collegamenti, incluso il modello del verbale. La copia del collaudo contiene 1.769 elementi e quattro collegamenti. Le precedenti misure restano riferite alle revisioni allora esaminate.

Il confronto applica NFKC, ignora la spaziatura e distingue maiuscole e minuscole. Esclude i collegamenti automatici ai titoli e i commenti HTML. Ricostruisce l'avviso di laboratorio, la numerazione dei tre elementi della lista, la nota sui campi vuoti e i 60 trattini del verbale. Verifica a parte la numerazione di ogni pagina. Una copia precedente degli avvisi SMS fallisce a pagina 6, mentre il collaudo della stessa serie coincide ancora.

Con Beautiful Soup 4.15.0 e pypdf 7.2.0 eseguire `python .github/scripts/audit-bkl050-ups-transcript.py SITE CARTELLA_COPIE`. La cartella deve contenere `continuita-ups-avvisi-sms.pdf` e `collaudo-powerwalker-vevor.pdf` numerati secondo la procedura di laboratorio. Confrontare le impronte nelle [evidenze](evidence/BKL-050-UPS-TEXT-2026-12-24.json). Il test `python .github/scripts/test-bkl050-sms.py` resta il controllo separato sui PDF originali e sui modelli.

La CI documentale esegue `python .github/scripts/test-bkl050-ups-transcript.py SITE`. Confronta la sequenza HTML con le impronte registrate e prova alterazioni sintetiche di testo, ordine, campi, numerazione e link. Non ha accesso alle copie private. In caso di modifica rieseguire il confronto completo prima di aggiornare le impronte. Il controllo automatico non certifica la resa visiva, la lettura vocale o la validazione editoriale degli schemi. I prototipi restano esclusi dall'uso operativo e Q5-PDF-01 resta Major.


## Avvisi RAW nei prototipi di sessione

Il 24 dicembre 2026 la generazione precedente si interrompeva al report del 16 luglio. I tre PDF di laboratorio di luglio precedevano la nota sulle differenze nelle impronte RAW. La nuova generazione richiede la nota e il collegamento al riesame soltanto per le sessioni iniziate il 14, 15 e 16 luglio. Conserva il testo e aggiunge la descrizione dell'annotazione PDF. Gli altri 24 report non devono contenere collegamenti nel corpo.

Le 54 pagine dei 27 report numerati conservano 783 celle dati e 163 segnalibri. Il testo logico coincide con il testo di stampa. PDFium conferma che la correzione dei tag non cambia la resa prima della numerazione. Il confronto con la build locale e le pagine pubbliche conferma 12.409 elementi di testo normalizzato e tre destinazioni. Sono esclusi navigazione, collegamenti automatici dei titoli, spaziatura, pallini delle liste e caratteri a larghezza zero. Il numero di pagina viene verificato separatamente.

In Firefox 153.0 senza finestra visibile il collegamento di ciascuna copia di luglio riceve il focus dopo 19 pressioni di Tab ed è interamente visibile. La sezione di destinazione sul portale esiste. Il lotto veraPDF PDF/UA-1 comprende anche quattro copie LTE precedenti, 31 conformi al controllo automatico e zero errori di esecuzione. [Evidenze per sessione](evidence/BKL-050-SESSION-RAW-NOTES-2026-12-24.json). Q5-PDF-01 rimane Major. Verifica vocale, revisione editoriale e accettazione restano aperte. Nessuna modifica agli archivi o ai PDF pubblicati.

Dopo la generazione e il controllo della struttura descritti sopra, usare una directory di lavoro nuova ed esterna al checkout e i percorsi assoluti delle due cartelle LTE di laboratorio. Eseguire i comandi seguenti dalla directory che contiene `session-ua-local` e `session-ua-lab`.

~~~sh
python "$REPO/.github/scripts/test-bkl050-session-reading.py"
python "$REPO/.github/scripts/probe-bkl050-pdf-pagination.py" session-ua-lab "$LTE_LAB" numbered
python "$REPO/.github/scripts/test-bkl050-pdf-pagination.py" session-ua-lab "$LTE_LAB" numbered
python "$REPO/.github/scripts/test-bkl050-session-reading.py" --numbered session-ua-local "$LTE_RAW" numbered
python "$REPO/.github/scripts/audit-bkl050-session-transcript.py" "$SITE" numbered
node "$REPO/.github/scripts/test-bkl050-july-pdf-links.cjs" numbered
verapdf -f ua1 --format xml -r numbered
~~~


## Geometria delle tabelle LTE e lotto di revisione

Il 24 dicembre 2026 la nuova esportazione di stampa delle quattro trascrizioni pubblicate coincide con quella usata per i prototipi numerati per testo, titoli e collegamenti. Su 72 pagine il confronto diretto con i PDF esamina 113.824 caratteri dopo normalizzazione NFKC e rimozione di spaziatura, pallini e caratteri a larghezza zero. Controlla separatamente i numeri di pagina e confronta le 60 destinazioni e le relative descrizioni in ordine. Il testo di riferimento deriva dalla trasformazione per la stampa. Per il confronto con gli originali restano necessari i controlli di archivio.

Nei profili ogni sito occupa tre pagine A3 con 27 campioni ciascuna. PDFium consente di confrontare le coordinate dei caratteri con le colonne del modello e le intestazioni ripetute con quelle HTML. Dopo la pagina introduttiva, 57 pagine, 19 profili, 1.539 righe e 12.474 celle corrispondono alla trascrizione. Il test esistente verifica anche i dati rispetto al JSON archiviato. Otto alterazioni simulate in memoria vengono respinte, comprese la rimozione di una riga, lo scambio di intestazioni e lo spostamento di caratteri fra colonne o righe.

Eseguire da un checkout dedicato con Beautiful Soup, pypdf, pypdfium2 e Playwright. SITE indica la build completa. ESPORTAZIONE deve essere una cartella nuova esterna al checkout, NUMERATI contiene le copie di laboratorio e LOTTO contiene i 27 report aggiornati, i quattro documenti LTE e i due documenti UPS aggiornati.

~~~sh
python .github/scripts/test-bkl050-lte.py SITE
python .github/scripts/test-bkl050-lte-archive.py SITE --pdf
node .github/scripts/probe-bkl050-lte-pdf.cjs SITE ESPORTAZIONE
python .github/scripts/audit-bkl050-lte-print.py SITE ESPORTAZIONE NUMERATI
python .github/scripts/test-bkl050-lte-print.py SITE NUMERATI
verapdf -f ua1 --format xml -r LOTTO
~~~

Il lotto di 33 prototipi e 137 pagine ha superato il controllo automatico PDF/UA-1 di veraPDF 1.30.4 senza errori di esecuzione. [Impronte e risultati per documento](evidence/BKL-050-LTE-PRINT-2026-12-24.json). Le copie restano locali ed escluse dall'uso operativo. La verifica geometrica riguarda i profili e non dimostra la resa vocale delle intestazioni. Restano da effettuare la revisione editoriale e le prove con lettore di schermo. Q5-PDF-01 resta Major.


## Testo dei prototipi nei lettori PDF

Il 24 dicembre, sul primo lotto, Chrome esponeva U+0002 al posto del trattino in Get-Process a pagina 4 del collaudo UPS e in CC BY-SA a pagina 6 della relazione LTE v10. Firefox conservava entrambi i trattini. Difetto Major per il riuso del comando. Nessun comando eseguito.

Nella revisione locale r2 il comando rimane sulla stessa riga. Nella sola relazione LTE v10 la numerazione parte a 46 punti da sinistra per evitare che PDFium interpreti come verticale il breve elenco finale. Le altre 31 copie sono identiche. Il confronto visivo della numerazione verifica la posizione nel margine, lo spazio libero e la conservazione dei contenuti e delle annotazioni. [Manifesto r2 e controlli automatici PDF/UA-1](evidence/BKL-050-PDF-READERS-2026-12-24.json) superati su 33 copie.

| Lettore e fonte del testo | Pagine coincidenti prima | Pagine coincidenti dopo |
| --- | --- | --- |
| Chrome 159, nodi staticText | 135/137 | 137/137 |
| Firefox 153, livello testuale PDF.js | 137/137 | 137/137 |

[Esiti per documento](evidence/BKL-050-PDF-READER-TEXT-2026-12-24.json). La prova confronta 186.743 caratteri con pypdf dopo normalizzazione NFKC e rimozione degli spazi bianchi. Non verifica la spaziatura dei comandi. Chrome continua a esporre zero tabelle. Firefox espone 111 tabelle ma classifica tutte le 3.088 intestazioni come intestazioni di colonna. Mantenere le alternative HTML. Le copie restano escluse dall'uso operativo. Q5-PDF-01 resta Major in attesa di verifica editoriale, lettura assistita e decisione sui PDF pubblici.


## Tabelle e collegamenti nelle copie r4 del 27 dicembre 2026

Q5-PDF-01 resta Major per i 33 documenti pubblicati. Nessun PDF sostituito. Le copie di laboratorio r3 raggruppano le righe in THead e TBody mantenendo le intestazioni e gli ambiti originali. Nel lettore PDF.js di Firefox 153 le intestazioni di riga passano da zero a 2449 e quelle di colonna da 3088 a 639. Verificati 111 tabelle, 2560 righe e 12130 celle dati. Chrome 159 continua a esporre zero tabelle. Mantenere le alternative HTML.

Nel documento UPS sugli avvisi SMS a pagina 2, Firefox associava l'URL Ollo Store alla cella Octo24 da 281,93 euro. In r3 posizione grafica e struttura PDF indicavano il fornitore corretto. In r4 le aree cliccabili dei due fornitori sono estese a destra di quattro punti e sopra e sotto di mezzo punto, senza uscire dalle celle. Le destinazioni non cambiano. Firefox ora presenta i due URL nelle rispettive intestazioni e il prezzo separato a 75%, 100%, 125%, 150% e 200%.

Su r4 veraPDF 1.30.4 supera il profilo PDF/UA-1 per 33 copie. Rispetto a r2 le 137 pagine coincidono a 144 dpi per pixel, testo estratto e segnalibri. Le 78 destinazioni nel lettore Firefox coincidono per pagina con le annotazioni PDF. Per i campioni nelle tabelle 110 corrispondenze testuali dirette e una verifica separata di nome, URL e prezzo. Nei due lettori coincidono 186743 caratteri dopo NFKC e rimozione degli spazi bianchi. Restano le prove vocali e la verifica editoriale, inclusa la spaziatura dei comandi. Nessuna attestazione di conformità complessiva.

[Risultati per documento e impronte](evidence/BKL-050-PDF-GROUPS-2026-12-27.json). La riproduzione ha restituito 33 file identici. Le copie restano esterne al repository.


## Lotto r5 e revisione SMS 3.2 del 30 dicembre 2026

Il confronto della trascrizione SMS r4 con la build della PR #1188 mostra differenze di testo alle pagine 1 e 5. Gli undici collegamenti restano invariati. Usare r5 per la revisione della trascrizione. Il PDF tecnico originale resta distinto dalla trascrizione HTML impaginata. Nessun file pubblico sostituito.

Dopo la procedura UPS fino alla numerazione, usare il lotto r4 verificato e una nuova destinazione esterna. Ripetere i controlli di lettura, segnalibri e paginazione sulle copie intermedie come indicato sopra.

~~~text
python .github/scripts/build-bkl050-pdf-lab-r5.py site ../r4 ../ups-numbered ../r5
python .github/scripts/audit-bkl050-ups-transcript.py site ../r5
verapdf --flavour ua1 --format xml ../r5
node .github/scripts/test-bkl050-pdf-lab-r4.cjs ../r5 --r5
~~~

Il test Firefox verifica le impronte del lotto archiviato. Una nuova stampa Chrome può produrre byte diversi e richiede una nuova verifica. Il generatore ha respinto la vecchia trascrizione, un lotto r4 alterato e una destinazione esistente.

- SHA-256 ZIP r5 c940684e6fe72c84acd0783b285feb38f65a282dcb601cbe9d1b5bc97be53aaa
- SHA-256 SMS r5 9b31fb40eb72a756042f4739a74203f21b547bd7e060697d108595dd4b90edd4
- 32 copie identiche a r4. veraPDF 1.30.4 PDF/UA-1 conforme su 33 copie. Firefox 153 conferma i ruoli delle 111 tabelle e i collegamenti ai fornitori a cinque livelli di zoom.
- Testo e collegamenti delle undici pagine dei due documenti UPS coerenti con gli articoli. SMS con 29 segnalibri, sei tabelle e 48 celle dati. I sei valori campione SMS sono presenti nelle pagine previste e coincidono con le celle HTML.

Q5-PDF-01 resta Major. Restano da verificare la lettura assistita, Chrome e la corrispondenza editoriale con gli originali.


## Lettori e alternative HTML del lotto r5 al 30 dicembre 2026

[Confronto per documento](evidence/BKL-050-R5-READERS-2026-12-30.json) sul lotto esterno con SMS revisione 3.2. Su 137 pagine i 186862 caratteri dopo normalizzazione NFKC e rimozione degli spazi bianchi coincidono in ordine tra estrazione pypdf, testo statico dell'albero di accessibilità Chrome 159 e livello testuale Firefox 153. La prova non rileva differenze nella spaziatura.

| Ruolo | PDF Chrome | PDF Firefox | Articolo HTML Chrome |
| --- | ---: | ---: | ---: |
| Tabelle | 0 | 111 | 73 |
| Intestazioni di colonna | 0 | 639 | 331 |
| Intestazioni di riga | 0 | 2449 | 2449 |
| Celle dati | 0 | 12130 | 12130 |

Nei profili LTE le 19 tabelle HTML corrispondono a 57 parti PDF con intestazioni di colonna ripetute. Il test confronta i conteggi per documento dopo aver aperto da tastiera i gruppi che contengono tabelle. Il conteggio non prova la corretta associazione di ogni cella. Restano necessari la lettura assistita dei campioni, il confronto editoriale e le prove sui dispositivi concordati. Q5-PDF-01 resta Major. Nessun PDF ufficiale sostituito.


## Intestazioni di riga e valori del lotto r6, 30 dicembre 2026

Nella sesta tabella di audit-v11.pdf del lotto r5, Firefox esponeva la priorità come intestazione delle otto righe. Le priorità si ripetono. L'HTML usa invece il testo dell'azione proposta. I conteggi per ruolo risultavano identici. Nel lotto esterno r6 l'azione identifica la riga anche nel PDF. Le 16 celle di priorità e verifica fanno riferimento sia alla propria colonna sia all'azione corretta attraverso l'albero degli identificatori.

[Confronto per documento](evidence/BKL-050-R6-CELLS-2026-12-30.json) con gli articoli Pages 52783355761. I 32 file restanti coincidono byte per byte con r5. Flussi di pagina del documento LTE invariati. PDFium produce le stesse cinque pagine a 144 dpi. Due generazioni coincidono. Tutte le 33 copie superano il controllo automatico veraPDF 1.30.4 PDF/UA-1.

~~~text
python .github/scripts/build-bkl050-pdf-lab-r6.py ../r5 ../r6
node .github/scripts/test-bkl050-pdf-cells.cjs ../r5 ../site --r5
node .github/scripts/test-bkl050-pdf-cells.cjs ../r6 ../site
~~~

Il comando centrale deve fallire sulla prima riga dati delle azioni LTE. L'ultimo confronta ruolo e nome accessibile delle celle Firefox PDF.js con testo e collegamenti HTML, per tabella, riga e posizione, normalizzando NFKC e rimuovendo spazi. Risultano 111 tabelle PDF, 639 intestazioni di colonna incluse le ripetizioni dei profili, 2449 intestazioni di riga, 12130 celle dati e sei URL nelle celle. I campi vuoti delle due griglie di collaudo UPS (9 per 5 e 5 per 3) hanno nel PDF un trattino lungo, contato separatamente in 60 posizioni. Il confronto non dimostra pronuncia, spaziatura o navigazione con lettore di schermo.

Q5-PDF-01 resta Major. Nessun PDF pubblico sostituito. Restano verifica assistita, comportamento di Chrome e revisione editoriale degli originali.


## Confronto degli originali con il lotto r6, 30 dicembre 2026

[Esiti e righe da riesaminare](evidence/BKL-050-R6-ORIGINALS-2026-12-30.json). Le impronte dei 33 originali coincidono con il pacchetto Pages 52783355761. Le copie esterne devono coincidere con il lotto r6. Eseguire con pypdf 7.2.0 dalla radice del repository.

~~~text
python .github/scripts/audit-bkl050-pdf-originals.py ../r6
python .github/scripts/test-bkl050-pdf-originals.py ../r6
~~~

- Sessioni. Su 27 coppie coincidono stato (10 GREEN e 17 YELLOW), testo delle osservazioni dopo rimozione di spazi e marcatori di elenco, finestra temporale e numero di avvii esterni esclusi. Le 30 voci includono tre elenchi su due pagine. Cinque pacchetti tecnici conservano la nota sulle acquisizioni. Questi controlli integrano il confronto dei KPI.
- Profili LTE. Le tacche degli assi del PDF originale calibrano le coordinate dei tracciati, senza leggere il JSON del modello. Per ogni sito il controllo segue la linea DEM, il poligono del terreno con curvatura, la linea di vista e i limiti F1 e 60% F1 per banda. Confrontate 1539 distanze e 10935 quote su 19 grafici e 57 pagine di tabelle. Scarti massimi 0,4993573 m e 0,00500069 m. Le tolleranze sono mezza unità dell'ultima cifra mostrata e 0,00001 m per la quantizzazione delle coordinate PDF. Il riscontro riguarda la trascrizione dei grafici, senza convalidare il modello o le posizioni provvisorie.
- Altri tre PDF LTE. I 31471 caratteri del corpo degli originali, esclusi intestazioni di pagina, spazi e punti elenco, compaiono nello stesso ordine nel testo estratto. La ricerca come sottosequenza ammette inserimenti, quindi richiede ancora il confronto delle aggiunte e dell'impaginazione.
- UPS. Escluse le prime tre righe di ciascuna pagina, il controllo cerca ogni riga senza spazi nel testo della copia. Le eccezioni sono elencate per pagina e riga di estrazione, numerate da uno. La presenza dei caratteri non prova che lo schema o la funzione del modulo siano equivalenti.

| Documento originale | Pagine | Righe da riesaminare | Verifica editoriale |
| --- | --- | ---: | --- |
| Collaudo PowerWalker VEVOR | 1 e 5 | 10 | Confrontare lo schema con la descrizione e i campi del verbale con il modello compilabile |
| Notifiche SMS | 3, 4 e 6 | 17 | Verificare le descrizioni dei due schemi e la corrispondenza tra prove, esiti e campi del verbale |

Due confronti ripetuti producono lo stesso rapporto. Respinte otto alterazioni in memoria di stato, osservazione sulla seconda pagina, orario, dicitura degli esclusi, distanza, quota, banda e nome del sito. Q5-PDF-01 resta Major. Restano revisione editoriale, lettura assistita e verifica Chrome. Nessuna sostituzione dei PDF pubblicati.


## Riesame delle 27 righe UPS del 30 dicembre 2026

[Impronte e posizioni esaminate](evidence/BKL-050-UPS-REVIEW-2026-12-30.json). Confronto visivo delle cinque pagine interessate degli originali e delle corrispondenti cinque pagine r6, rese con Poppler. I riferimenti di riga partono da uno e seguono pypdf 7.2.0. Le 27 differenze derivano dalla disposizione del testo e dalla trasformazione dei campi da compilare. Nel perimetro esaminato non emergono omissioni di contenuto. La verifica riguarda la trascrizione. Non autorizza prove o interventi sull'impianto.

| Originale | Pagina e righe | Riscontro in r6 e nei modelli |
| --- | --- | --- |
| Collaudo | 1, righe 7 e 10 | Le due sorgenti e le tre utenze affiancate sono elenchi distinti. Restano le esclusioni e le condizioni preliminari. |
| Collaudo | 5, righe 4-6 | I tre cicli e i dati iniziali sono elencati. Il modello TXT conserva le caselle e gli spazi da compilare. |
| Collaudo | 5, righe 18-20 | I campi aggiuntivi seguono le misure. La legenda degli esiti precede la griglia. Il TXT ripete cinque campi per ognuna delle nove fasi e tre per ognuno dei cinque dispositivi o gruppi. |
| Collaudo | 5, righe 29 e 30 | Esito, anomalie, archivio e firma sono elencati nel PDF e compilabili in testo. |
| SMS | 3, riga 16 | La sorgente A compare nella descrizione del ramo, distinta da B. |
| SMS | 4, righe 8-12 | Le due parti del disegno diventano due tabelle con intestazioni esplicite. Conservate le cinque associazioni e la voce libera. |
| SMS | 6, righe 7 e 8 | Dati della prova e istruzione per esito e ora precedono i sette casi. |
| SMS | 6, righe 10, 12, 14, 16, 18, 20 e 22 | Descrizioni sotto i rispettivi titoli. Nel TXT ciascun caso ha esito, ora e spazio per ritardi e anomalie. |
| SMS | 6, righe 28 e 29 | Dati finali, esito e firma si ritrovano nell'elenco conclusivo e nel TXT. |

I due originali e le due copie r6 non hanno campi PDF interattivi. La compilazione avviene sulla copia del TXT. Verificati gli indirizzi delle annotazioni finali r6. Sugli articoli HTML pubblicati, con focus sul collegamento e Invio, Chrome, Edge, Firefox e WebKit hanno scaricato entrambi i verbali con nome e contenuto attesi dopo normalizzazione CRLF/LF. Nessun dato di prova inserito.

Il controllo Developer Foundation esegue python .github/scripts/test-bkl050-sms.py. Quattro scambi in memoria prima accettati vengono ora respinti. Gli scambi riguardano fasi, dispositivi, tensione e frequenza, esito e ora. Restano aperti Q5-PDF-01, la verifica con lettore di schermo, il riscontro Chrome e l'accettazione editoriale complessiva. Documenti pubblicati invariati.


## Lettori e prova di controllo r6 del 30 dicembre 2026

[Esiti del confronto](evidence/BKL-050-R6-CHROME-2026-12-30.json). Chrome 159.0.8154.113 espone 73 tabelle nelle 33 pagine HTML pubblicate e nessuna nel ramo PDF dell'albero di accessibilità nativo delle copie r6. Nelle pagine HTML espone 2449 intestazioni di riga e 12130 celle dati. Le otto azioni LTE compaiono ciascuna una volta come intestazione, in maiuscolo come nel testo reso. In Firefox 153 le copie r6 espongono 111 tabelle per effetto della suddivisione dei profili. Sulle 137 pagine i 186862 caratteri normalizzati coincidono con pypdf nei due lettori. I conteggi per documento coincidono con r5. Il controllo separato delle celle resta necessario per riconoscere scambi di ruolo.

Il controllo sintetico stampa lo stesso HTML con e senza tag. Nel primo file pypdf trova una tabella, quattro intestazioni e due celle dati. Nel secondo manca la struttura. Chrome espone gli stessi ruoli nei due PDF, senza tabella, pur esponendola in HTML. Firefox distingue i PDF ma classifica tutte e quattro le intestazioni del controllo come intestazioni di colonna. Il risultato mostra che il comportamento osservato in Chrome si ripete anche al di fuori del generatore r6. Non identifica la causa interna al lettore e non dimostra come le intestazioni vengano pronunciate.

Per ripetere le prove con Playwright, Chrome, Firefox e pypdf, usare due directory esterne esistenti. La prima contiene le 33 copie verificate, la seconda riceve la coppia sintetica in una nuova sottodirectory.

~~~text
node .github/scripts/test-bkl050-reader-text.cjs ../r6 --r6
node .github/scripts/test-bkl050-pdf-reader-control.cjs ../controlli
~~~

L'indice a inizio pagina conduce alle alternative HTML. L'archivio locale di revisione contiene index.html e le stesse 33 copie r6. A 320 px Chrome e Firefox raggiungono con Tab tutti i 66 collegamenti dell'indice locale senza scorrimento orizzontale. Q5-PDF-01 resta Major. La prova in Chrome documenta una limitazione. Restano lettura assistita e accettazione editoriale complessiva. Nessun PDF pubblico sostituito.


## Alternative HTML offline, 31 dicembre 2026

Verifica su Pages ce08032ca. I 33 PDF originali scaricati coincidono byte per byte con i file del repository. Il pacchetto di revisione esterno al repository conserva invece le 33 copie di laboratorio r6 con le impronte del registro R6-CELLS. Aggiunge un indice, un foglio di stile locale e 33 articoli HTML privi di script. Estrarre tutta la cartella e aprire index.html. I riferimenti nel corpo degli articoli restano online. Le copie di laboratorio sono escluse dall'uso operativo.

Archivio BKL050-r6-HTML-PDF-offline-20261231-v2.zip, SHA-256 130ebdc22f649c47f70b9f8b8eb7fc5d62e2057dcc53558e720c8da104581860. L'impronta identifica questo esemplare. Una nuova generazione include i tempi di scrittura dei file.

Prova ripetibile con la stessa istantanea Pages in SITE, l'archivio r6 in INPUT.zip e destinazioni nuove esterne al checkout. Servono Beautiful Soup, Playwright, Chrome, Firefox, WebKit e axe-core.

~~~text
python .github/scripts/build-bkl050-offline-html.py SITE INPUT.zip OUTPUT.zip
python -m zipfile -e OUTPUT.zip REVIEW
node .github/scripts/test-bkl050-offline-html.cjs REVIEW SITE --axe
~~~

Confrontati testo degli articoli senza navigazione e ancore di titolo, URL risolti, contenuto, tipo, id, scope e headers delle celle. Verificate 73 tabelle e 12130 celle dati su ciascun motore. A 320 px la pagina resta nella larghezza disponibile. Scorrono internamente 38 tabelle in Chrome 159 e Firefox 153, 39 in WebKit 26.5. Provata la freccia destra sulla prima tabella dei profili. Tab raggiunge i 33 titoli anche in WebKit dopo aver esplicitato tabindex zero. Chrome e Firefox in modalità offline. In WebKit su Windows la simulazione offline impedisce anche file locali, quindi si bloccano HTTP e HTTPS. Nessuna richiesta di rete rilevata nei tre motori.

axe-core 4.14.1 in Chrome, indice e 33 articoli con dettagli aperti, nessuna violazione segnalata dai controlli WCAG A e AA selezionati. Restano da verificare la lettura assistita reale, i dispositivi fisici e il rilascio degli originali. Q5-PDF-01 rimane aperto.


## Tabelle offline con Windows UI Automation, 31 dicembre 2026

[Impronte per documento e versioni dei browser](evidence/BKL-050-OFFLINE-UIA-2026-12-31.json). I 68 file estratti coincidono con il lotto v2. Su desktop temporanei separati, Chrome, Edge e Firefox hanno aperto le 33 pagine HTML con la rete disabilitata. Le sezioni richiudibili delle tabelle sono state aperte da tastiera. Windows espone in ciascun browser 73 tabelle e 12130 celle dati. Per ciascuna cella il test richiede esattamente una intestazione di riga e una di colonna, verifica gli oggetti corrispondenti nella griglia e confronta i tre nomi con il testo visibile. Le impronte coincidono tra browser.

Sul lotto del 21 dicembre, 27 sessioni e quattro documenti LTE producono le stesse impronte portando in maiuscolo le intestazioni offline. Il collaudo UPS coincide direttamente. La vecchia distinta SMS aveva 42 celle, la versione corrente ne ha 48. La nuova verifica Chrome sulle due pagine pubblicate UPS e SMS coincide con le copie locali. In una copia separata, un nome accessibile errato al posto di 20 per le pose LIGHT del 14 luglio ha causato il fallimento atteso al primo confronto.

Per ripetere su Windows con pywin32 e Playwright, impostare DSG_UIA_SITE sulla cartella estratta e DSG_UIA_SCOPE su offline. Eseguire python .github/scripts/test-bkl050-windows-tables.py con DSG_BROWSER_CHANNEL impostato a turno su chrome, msedge e firefox. Il controllo riguarda le alternative HTML. Restano da verificare la lettura vocale e i documenti originali.


## Confronto delle copie pubblicate, 31 dicembre 2026

[Inventario e impronte SHA-256](evidence/BKL-050-PUBLISHED-PAIRS-2026-12-31.json) alle 10:48 UTC. Verificati 66 URL distinti senza seguire reindirizzamenti. Tutti hanno risposto HTTP 200 con il tipo atteso. I 33 PDF coincidono byte per byte con gli originali nel checkout della PR #1357. Le 33 alternative HTML, estratte con build-bkl050-offline-html.py per eliminare la navigazione e risolvere i collegamenti, coincidono con gli articoli del pacchetto offline v2. La rigenerazione locale dai PDF r6 e dalla build di lavoro ha riprodotto i 68 file interni, senza richiedere identità dei metadati ZIP.

Dalla radice del repository con Python, requests e beautifulsoup4 eseguire le prove locali e poi la verifica pubblica in sola lettura.

~~~text
python .github/scripts/test-bkl050-published-pairs.py
python .github/scripts/audit-bkl050-published-pairs.py
~~~

Due prove locali superate. Il confronto rifiuta redirect, MIME errato, modifiche del PDF o della sua impronta, testo e destinazione alterati. Una variazione della navigazione esterna all'articolo non cambia il risultato. Secondo passaggio pubblico con 66 verifiche superate, senza dipendenza dallo ZIP locale. Un cambiamento richiede di riesaminare il contenuto prima di aggiornare le impronte.

Questo controllo misura la stabilità rispetto alle copie revisionate. Non dimostra equivalenza semantica tra formati o conformità PDF/UA degli originali. Restano la verifica assistita, la revisione editoriale e la decisione sul rilascio. Q5-PDF-01 resta Major.


## Verifica prima della pubblicazione, 31 dicembre 2026

Il workflow docs.yml confronta la build Pages con le [impronte del 31 dicembre](evidence/BKL-050-PUBLISHED-PAIRS-2026-12-31.json). La verifica non usa la rete. Legge i byte dei 33 PDF e ricostruisce i 33 articoli HTML con lo stesso estrattore usato per il pacchetto di revisione.

~~~text
python .github/scripts/test-bkl050-published-pairs.py
python .github/scripts/audit-bkl050-published-pairs.py --review-build site
~~~

Tre prove locali superate. Sulla build locale 66 corrispondenze. Anche il confronto pubblico separato ha verificato 66 risorse senza differenze.

**Decisione.** Le modifiche editoriali possono essere legittime. Il controllo elenca documenti modificati, assenti, non leggibili e nuovi PDF ed emette un avviso in GitHub Actions. I test dello strumento e la validazione della struttura dell'inventario devono passare. Il controllo obbligatorio delle alternative HTML rimane attivo anche per i nuovi PDF. Il confronto pubblico senza argomenti continua a restituire un errore in caso di inventario diverso o contenuto difforme.

**Rischio residuo.** Una build riuscita può contenere un avviso. Prima dell'accettazione verificare ogni differenza con le fonti originali e registrare la revisione senza sovrascrivere le evidenze storiche. Q5-PDF-01 resta aperto.


## Riesame del PDF del 31 agosto dopo Analytics

PR #1376 integrata e verificata su Pages. Q5 e Q8. PDF del 31 agosto rigenerato da Analytics, testo e resa a 144 dpi invariati su entrambe le pagine. Inventario aggiornato dopo verifica. Q5-PDF-01 e Q10 aperte.

Il primo confronto pubblico ha trovato 65 corrispondenze su 66. Il PDF aggiornato coincide byte per byte con il checkout. [Impronte del confronto](evidence/BKL-050-AUGUST-PDF-REVIEW-2026-12-31.json). Per ripetere la prova estrarre il PDF dalle due revisioni indicate con git show in modalità binaria. Per ciascuna pagina confrontare il testo PyMuPDF e gli SHA-256 dei campioni RGB con get_pixmap a 144 dpi. Su entrambe le pagine il testo coincide e nessun canale differisce. Anche i controlli parziali su stato, osservazioni e finestra della copia r6 passano. Questo confronto non attesta la conformità PDF/UA.

L'inventario iniziale rimane invariato. Il confronto applica alla sola risorsa esaminata la nuova impronta e respinge ulteriori variazioni. Nuova verifica con audit-bkl050-published-pairs.py su 66 URL.


## Verifica preliminare dei PDF pubblicati

PR #1402 integrata e verificata su Pages. Q3, Q5 e Q8. Il preflight verifica anche la struttura dei PDF pubblicati e il contratto dei manifest. Q5-PDF-01 e Q10 aperte.

[Esito per documento](evidence/BKL-050-PDF-PREFLIGHT-2027-01-01.json). I 33 PDF rilevati il 1 gennaio corrispondono ai file del repository. Mancano struttura e marcatura in tutti e 33, lingua in 32 e titolo in uno. Il controllo segnala anche pagine prive di testo estraibile per una valutazione manuale. Questi indicatori non certificano la conformità e non sostituiscono veraPDF, revisione editoriale e prova con lettore di schermo. Q5-PDF-01 resta Major.


## Associazioni native nelle tabelle PDF, 1 gennaio 2027

[Confronto delle copie di laboratorio](evidence/BKL-050-PDF-UIA-2027-01-01.json). Firefox 153 con PDF.js su un desktop Windows isolato, senza rete. Le 137 pagine dei 33 PDF r6 contengono 111 tabelle. Per ciascuna cella dati il test verifica gli oggetti intestazione di riga e colonna esposti da Windows UI Automation. Confronta anche i nomi delle celle e delle intestazioni nella griglia con i ruoli e i nomi esposti da PDF.js, normalizzati in NFKC senza spazi.

Nella sesta tabella di audit-v11.pdf a pagina 4 Windows non associava alle otto celle della prima colonna, Priorità, la rispettiva azione nella seconda colonna. Il test r6 termina con codice 1. Nella sola copia sperimentale r7 la colonna Azione proposta precede Priorità sia nella struttura sia nella pagina. Verifica e condizioni rimane nella terza colonna. Con questa sostituzione in laboratorio tutte le 12.130 celle hanno entrambe le intestazioni corrette. Le impronte delle terne di nomi e valori coincidono prima e dopo per tutti i documenti.

La rigenerazione ripetuta produce la stessa impronta. Sulla copia modificata veraPDF 1.30.4 supera 54.170 controlli PDF/UA-1. Verificati segnalibri, collegamenti e posizione delle parole al centesimo di punto, applicando la traslazione prevista alle due colonne. A 144 dpi i pixel coincidono nelle altre quattro pagine e fuori dal rettangolo delle due colonne a pagina 4. Controllata visivamente la tabella con Poppler. Nessuna sostituzione online o modifica del pacchetto v2.

Per ripetere su Windows con pywin32, Playwright, Firefox, pypdf e PyMuPDF, estrarre i 33 PDF r6 in una cartella esterna. Usare percorsi assoluti per INPUT e OUTPUT e impostare DSG_UIA_SITE a INPUT, DSG_UIA_SCOPE a pdf e PYTHONUTF8 a 1. Eseguire i comandi dalla radice del repository, inizialmente senza DSG_UIA_AUDIT_R7.

~~~text
python .github/scripts/test-bkl050-windows-tables.py
python .github/scripts/build-bkl050-pdf-lab-r7.py INPUT/audit-v11.pdf OUTPUT.pdf
python .github/scripts/test-bkl050-pdf-lab-r7.py INPUT/audit-v11.pdf OUTPUT.pdf
verapdf --flavour ua1 --format xml OUTPUT.pdf
~~~

Impostare DSG_UIA_AUDIT_R7 al percorso assoluto di OUTPUT.pdf e ripetere il primo comando. L'esito atteso passa da 1 a 0. Il profilo PDF/UA e le associazioni native non attestano la resa vocale. Richiesti ascolto, revisione editoriale del nuovo ordine e decisione Owner sulla distribuzione. Q5-PDF-01 resta Major per i documenti pubblicati.


## Nome accessibile della colonna Priorità, 1 gennaio 2027

[Confronto editoriale e tecnico r8](evidence/BKL-050-PDF-PRIORITY-2027-01-01.json). Nella copia r7 il titolo della seconda colonna andava a capo dentro la parola. Firefox 153 esponeva «Prior ità». Il controllo precedente eliminava tutti gli spazi e non distingueva questa lettura. La copia r8 riunisce i glifi sulla stessa linea con scala orizzontale del 78% e altezza invariata. Il test esige il nome esatto «Priorità» sia in PDF.js sia in Windows UI Automation per le otto celle della colonna.

Confrontate la pagina 5 del PDF storico, la trascrizione audit-v11.md, la tabella del manuale Audit-router-2026-12-17.md e la pagina 4 del candidato. Le otto righe conservano ordine, azione, priorità e condizioni. Ci sono tre P1, quattro P2 e una P3. Il confronto riunisce le righe tipografiche conservando i confini delle parole. Le impronte delle righe usano i tre campi in ordine r8, serializzati come lista JSON UTF-8 tramite json.dumps con ensure_ascii=False.

Resa verificata con Poppler. A 144 dpi i pixel coincidono con r7 fuori dalla sola intestazione interessata. Segnalibri e 14 collegamenti conservati, escludendo dal confronto dei link il numero interno di riferimento degli oggetti PDF. Rigenerazione ripetibile e 54.156 controlli veraPDF 1.30.4 superati sul file modificato. Sul lotto di laboratorio con il solo audit r8 le 12.130 celle mantengono le associazioni e le impronte normalizzate del lotto con r7.

Usare Python con pypdf, PyMuPDF e Beautiful Soup. I percorsi di laboratorio devono essere esterni al checkout e il file di destinazione nuovo.

~~~text
python .github/scripts/build-bkl050-pdf-lab-r8.py R7.pdf R8.pdf
python .github/scripts/test-bkl050-pdf-lab-r8.py R7.pdf R8.pdf
verapdf --flavour ua1 --format xml R8.pdf
~~~

Ripetere la prova Windows della sezione precedente con DSG_UIA_SITE sulla cartella r6, DSG_UIA_AUDIT_R7 assente e DSG_UIA_AUDIT_R8 impostato al percorso assoluto di R8.pdf. Restano da verificare la lettura vocale e la leggibilità con utenti. La copia non sostituisce gli originali pubblicati. Distribuzione soggetta alla decisione Owner.


## Spazi nei nomi delle tabelle LTE, 1 gennaio 2027

[Confronto per documento](evidence/BKL-050-PDF-WORDS-2027-01-01.json). Il controllo conserva i confini delle parole dopo normalizzazione NFKC e riduzione delle sequenze di spazi a uno. Nella prova negativa su r6 rileva la parola spezzata Priorità. Con il solo audit r8 le 639 intestazioni di colonna, le 2.449 di riga e le 12.130 celle di Firefox PDF.js coincidono con i riferimenti HTML. Restano le convenzioni già documentate per 60 campi vuoti UPS e sei indirizzi nelle celle.

In Windows UI Automation su Firefox 153 i nomi delle griglie presentavano ancora differenze. Nell'audit, 16 nomi di riga ripetuti e 15 valori riguardavano 24 celle distinte. Nei profili, 63 intestazioni ripetute su 27 righe riguardavano 1.701 celle. Ad esempio, nella frase sul failover Windows restituiva realenon invece di reale non. Le associazioni di riga e colonna erano corrette.

Le due copie r9 aggiungono soltanto il testo alternativo ai 23 elementi interessati nell'audit e ai 63 nei profili. Sui 33 documenti le impronte delle terne di nomi e valori Windows ora coincidono con quelle attese dall'HTML. Verificate le 111 tabelle in 137 pagine. Sulle 63 pagine dei due documenti modificati coincidono testo estratto, collegamenti, segnalibri e pixel a 144 dpi. Superati i controlli veraPDF 1.30.4 PDF/UA-1, 54.156 per audit e 853.903 per profili. La nuova prova Firefox sulle 33 alternative HTML offline v2 riproduce le impronte precedenti.

Per ripetere usare le dipendenze della prova r8 e impostare DSG_UIA_LTE_R9 al percorso assoluto della nuova cartella R9 dopo la generazione. Lasciare assenti DSG_UIA_AUDIT_R7 e DSG_UIA_AUDIT_R8. Impostare DSG_UIA_SCOPE a pdf, DSG_UIA_SITE sulla cartella R6 e PYTHONUTF8 a 1. SITE indica la build strict. R6 e R9 sono esterne al checkout.

~~~text
python .github/scripts/build-bkl050-pdf-lab-r9.py R8.pdf R6/profili.pdf R9
node .github/scripts/test-bkl050-pdf-cells.cjs R6 SITE --words > html.json
python .github/scripts/test-bkl050-windows-tables.py > uia.json
python .github/scripts/test-bkl050-pdf-lab-r9.py R8.pdf R6/profili.pdf R9 html.json uia.json
verapdf --flavour ua1 --format xml R9/audit-v11.pdf R9/profili.pdf
~~~

Per il confronto negativo Windows usare soltanto il candidato DSG_UIA_AUDIT_R8 e impostare DSG_UIA_WORDS a 1. Il test termina con codice 1 in presenza di differenze. Restano da verificare a voce le pause, le unità e le eventuali ripetizioni del testo alternativo. Q5-PDF-01 resta aperto sui documenti originali. Nessun aggiornamento del pacchetto v2 o dei PDF pubblicati.


## Versioni nei collegamenti offline, 1 gennaio 2027

Difetto minore di laboratorio. Il primo archivio misto r9 (SHA-256 aec7d8356a56a8f202650c642e0e609d0f7b71526e820afbe9b1ddd9eb13c7b1) annunciava r6 nelle pagine Audit LTE e Profili. Il controllo precedente verificava destinazione e contenuto senza confrontare la versione visibile. Il test aggiornato fallisce su Audit con il primo archivio.

Usare r9 v2 (SHA-256 67096c21f40ab7cb16bdf1cbb4a743d10c8aa2f97ae356f8191b05c35c41f043). Su 68 elementi cambiano solo le due etichette HTML. Ricostruzione identica, sorgente diversa e PDF errato rifiutati. Chrome 159, Firefox 153 e WebKit 26.5 verificano 33 coppie, 73 tabelle e 12.130 celle. axe su Chrome. Nessuna sostituzione sul portale. Manca la prova vocale.

~~~
python .github/scripts/build-bkl050-offline-r9.py R6-v2.zip R9 R9-v2.zip
python -m zipfile -e R9-v2.zip REVIEW
node .github/scripts/test-bkl050-offline-html.cjs REVIEW SITE --r9 --axe
~~~
