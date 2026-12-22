# BKL‑046 · Conoscenza PixInsight — fondo diffuso e filamenti DECam

Aggiornamento del 10 dicembre 2026 per la milestone riaperta con la PR #586. Le verifiche su DSG‑Shared riguardano il confronto DECam r di Orione con MARS e MGC. Si riferiscono all’asse sui filamenti analitici e sulle componenti diffuse a basso contrasto della famiglia `DIFFUSE_BACKGROUND`. L’inventario conserva 4.920 requisiti, 25 assi aperti, sette famiglie aperte e zero chiusure scientifiche. Il rendiconto dei requisiti ha SHA‑256 `43244404fa40de5407fdaef31a50eb946c82c758b3180bfedf8b1bdd3903ff2b`. [Riapertura BKL‑046](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/586)

## Evidenze verificate

| Controllo | Esito in replica | SHA‑256 del riscontro |
|---|---|---|
| Recupero dei filamenti e calibrazione SPFC | Il rapporto rilegge le sette proprietà SPFC dei tre XISF di calibrazione e le confronta con le ricevute. Ha misurato il 65% atteso di recupero al centro e al bordo su modelli sintetici. Una proprietà discordante ha fermato la misura anche con impronte coerenti lungo la catena delle ricevute. | `9d53e829140346811e3cc1cafa971c73415d71543ec7cceef81f245b60a4b91a` |
| Compatibilità additiva delle unità numeriche | Il confronto tra ingresso, modello e correzione sintetica ha coperto 8.376.324 pixel. Una variazione dell’1% del modello è stata rilevata. Il criterio candidato ammette due ULP alla precisione del risultato. | `1a4a671a161cee89d3158233f359ce956a124530d8134e2293aa0f8195ffc9be` |
| Acquisizione dei due prodotti di MGC | L’adattatore candidato ha associato immagine corretta e modello alla stessa invocazione simulata. Ha respinto ammissione assente, proprietà mancante, viste aggiuntive, sostituzione di vista, prodotti con impronta uguale e ordine incoerente. | `4e75d641fe6b28686a622ddc087acab112de64327d3c5132682ffa811b4a968c` |

Il modulo MGC di PixInsight 1.9.6 installato su DSG‑Shared contiene il nome `showGradientModel`. La prova ammessa dovrà confermare il valore operativo di `command`, le identità delle due viste, la formula di correzione e la scala numerica dei prodotti. La validazione richiede inoltre un riscontro indipendente per la provenienza e per le unità fisiche del modello e il confronto sui prodotti nativi. Riferimento bibliografico: dimostrazione PixInsight su YouTube, identificativo `BHE3J069NCo`. Il video non costituisce una prova di validazione.

## Consegna della conoscenza storica

La capsula v571 / Conoscenza v1.146 è una consegna distinta da questo aggiornamento documentale. Le teste verificate delle PR #627 e #659 rendevano rileggibili 22 dei 32 membri diretti e 64 delle 69 occorrenze annidate. La rilettura della destinazione privata attende ancora la decisione del titolare. L’ultimo controllo locale ha riletto 708 rapporti incorporati, il testo circostante e gli otto contenuti distinti di progetto residui con lo stesso risultato sulle due copie. Le forme cercate di percorsi UNC e URI locali hanno prodotto zero corrispondenze. I riferimenti ai profili Windows già censiti restano nel perimetro di consegna. SHA‑256 del riscontro `ab0e871233a4b2457aef088ce9e0e67fe508e704040916ddb879d50ec10a3e4a`. [PR #627](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/627) · [PR #659](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659)

## Aggiornamento ACS di NGC 288

[Confronto fotometrico appaiato dei prodotti FLT e FLC](NGC288-FLC-FLT.md).

## Ellitticità e orientamento della PSF DECam

[Diagnostica fotometrica su M83 e NGC 1365](DECam-PSF-Orientamento.md).

[Controllo per esposizione e verifica su stelle reali](DECam-PSF-Controlli.md).

## NGC 288 con maschera DQ d’archivio

[Supporto fotometrico e associazioni Gaia](NGC288-supporto-DQ-Gaia.md).

## Limite superiore del segnale CFA nelle pose di M42

Nelle 16 pose RAW Canon EOS 40D a ISO 1600 e 30 s, il decoder LibRaw 0.21.4 riporta un livello del bianco di 16.224 ADU per tutte e quattro le fasi. I massimi effettivi per fase e posa sono fra 16.003 e 16.012 ADU. Una maschera posta entro 64 ADU dal valore dichiarato non seleziona alcun campione.

Dopo aver visto i massimi abbiamo contato, a scopo descrittivo, i campioni sopra tre soglie. A 16.000 ADU si contano 1.461 campioni rossi, 4.158 nel primo verde, 27.152 blu e 3.301 nel secondo verde. Tra i quadrati CFA 2 × 2, 24.016 superano la soglia in una sola fase e 4.969 in più fasi. A 15.800 ADU i conteggi sono rispettivamente 10.305 e 23.642. L'ordine delle fasi è quello delle sottogriglie RAW, senza demosaicizzazione.

Le pose appartengono alla stessa notte e usano una sola impostazione. Il confronto quantifica la sensibilità della maschera alla soglia. Restano da misurare il limite fisico, la risposta al variare dell'esposizione e la perdita di flusso nella prova nativa.

[Misure per fase e impronte degli archivi](M42-limite-cfa-raw-riscontro.json)

## Fase mancante nei quattro pattern Bayer

Con il kernel Square, profili gaussiani integrati sul pixel e quattro traslazioni intere, abbiamo confrontato RGGB, BGGR, GRBG e GBRG. Tolta a turno una posa, la copertura di rosso e blu resta al 75% in tutti i casi. Per il profilo più compatto, con sigma 0,55 pixel, il flusso recuperato varia invece dal 60,0% all'86,5%. Correggere dividendo per la sola area coperta lascia una stima dall'80,0% al 115,3% del valore iniettato e uno scarto rosso–blu fino a 0,396 magnitudini.

Con sigma 1,1 pixel, lo scarto rosso–blu massimo scende a 0,010 magnitudini. Le quattro pose complete restituiscono lo stesso flusso in rosso e blu nel controllo acromatico. I risultati riguardano il modello geometrico senza rumore. Restano da verificare dati reali, altri kernel e il comportamento nella prova PixInsight.

[Profili, centri subpixel e misure per fase](CFA-quattro-Bayer-profili-riscontro.json)

## Ripetibilità delle decisioni del modello locale

Sulle 108 coppie di risposte già archiviate, fornire confronti espliciti con le soglie ha migliorato l'accuratezza di 19,4 punti percentuali, ma ha aumentato di 14,8 punti le divergenze tra rappresentazioni equivalenti e di 33,3 punti la quota di casi instabili al cambiare del seed.

Nel ricampionamento appaiato delle 18 unità sintetiche all'interno degli scenari, gli intervalli descrittivi al 95% sono rispettivamente da +13,0 a +26,9, da +3,7 a +25,9 e da +16,7 a +50,0 punti. Seed e rappresentazioni restano associati allo stesso caso. Il confronto isola l'annotazione del prompt con modello invariato. Restano da verificare la generalizzazione su dati osservati e l'effetto di cambiare versione della conoscenza o modello.

[Misure per caso e impronte degli ingressi](IA-ripetibilita-appaiata-riscontro.json)

## Regressione dell'adattatore API-probe sul candidato R18 composto R2

Lo stesso testimone in memoria ha interrotto stdin, stdout e stderr durante il binding e il rilascio, usando i byte verificati dell'adattatore installato, di R18 R3 autonomo e di R18 composto R2. L'adattatore installato conserva il primo errore in 2 casi su 6. Entrambe le candidate lo conservano in 6 casi su 6, senza errori di stream non gestiti e senza scritture aggiuntive. Una seconda chiamata di rilascio conserva l'errore iniziale nelle due candidate.

Il controllo varia solo l'adattatore. Restano aperti il collaudo con il custode effettivo, l'ammissione R4 e la validazione scientifica.

[Casi, esiti e impronte degli adattatori](R18-confronto-adapter-riscontro.json)

## Versioni della conoscenza a input fisso

Lo stesso modello locale ha risposto a otto domande con tre seed. Domande, opzioni, istruzioni e impostazioni sono identiche tra le prove. Cambiano solo gli estratti verificati di v415 e v416. Le risposte corrette sono 21 su 24 con v415 e 23 su 24 con v416. Le domande coprono dati presenti in entrambe le versioni, dati aggiunti in v416 e lo stato delle chiusure scientifiche.

Il confronto misura l'uso degli estratti su otto domande. Restano da verificare la consultazione delle versioni complete, la generalizzazione su dati osservati e la prova scientifica nativa.

[Domande, seed appaiati, esiti e impronte](IA-conoscenza-input-fisso-riscontro.json)

## Prove native ancora necessarie

I 44 riscontri coprono tutti i 25 assi del rendiconto. Le sette famiglie restano aperte. La mappa riporta per ogni asse il prossimo controllo e indica dove esiste già un ingresso candidato. Il primo pilota MARS/MGC usa una sola posa DECam di Orione. Verifica l'identità di ingresso, modello e immagine corretta della stessa invocazione e il confronto sui pixel. Il piano differenziale con filamenti richiede controlli ulteriori su componenti ampie, contaminazione e bordi.

Il fascicolo Drizzle dispone di un collaudo del provider con testimone. Restano da qualificare il collegamento operativo e gli ingressi scientifici appaiati. I confronti IA richiedono dati osservati tenuti da parte. Per il pilota MARS servono ancora attestazione e revisioni operative sul soggetto esatto, preflight canonico e ammissione R4.

[Mappa dei 25 assi e riferimenti ai piani](BKL046-mappa-prove-native.json)

## Sensibilità alla precisione numerica sul campo di Orione

Sui 8.376.324 pixel del FITS di Orione abbiamo applicato il validatore invariato a sette scale di un gradiente noto. Con prodotto corretto Float32, le cinque alternative sono tutte distinguibili a partire da 10⁻⁶ fra le scale provate. A 10⁻⁸ il criterio non è soddisfatto. Con prodotto corretto Float64, il criterio è soddisfatto anche a 10⁻¹⁰, la minima scala diversa da zero provata. Il controllo con modello nullo fallisce in entrambe le rappresentazioni.

Il risultato dipende dal FITS, dal gradiente e dal formato numerico. La prova impiega un gradiente prescritto sul FITS e lascia aperta la verifica delle alternative sui prodotti del pilota MGC, insieme alla misura delle unità fisiche.

[Scale provate ed esiti per alternativa](MGC-Orion-limite-quantizzazione-riscontro.json)

## Esito ARB tecnico della prova Drizzle v9

Il modulo di identità di v9 coincide byte per byte con quello corretto in v7. Il collaudo isolato sui byte di v9 ha accettato due osservazioni equivalenti provenienti da contesti JavaScript diversi e ha respinto 12 osservazioni e due richieste incoerenti. Il descrittore riguarda il solo layout di 12 byte.

La revisione ARB indipendente ha chiesto modifiche per l'uso sulla catena comune R18 composta. Il candidato v9 richiede gli identificativi della catena R4 storica, inclusi manifest comune e adattatore. Serve un nuovo soggetto che vincoli le impronte del coordinatore composto, seguito da collaudo integrato in replica e nuova revisione. RQ resta in attesa dell'esito ARB sul nuovo soggetto.

[Riscontro di riproduzione ed esito tecnico](Drizzle-v9-linea-identita-R4-riscontro.json)

## Revisione tecnica del primo pilota MARS/MGC

La replica di R14 ha verificato 99 componenti e trattenuto 101 file. I casi con soggetto storico, piano diverso o revisioni mancanti si sono fermati prima dell'apertura del canale. Il preflight SCM R3 ha verificato archivio e runtime dalla sessione interattiva. La qualifica del token ristretto in Sessione 0 rimane da eseguire.

ARB ha chiesto modifiche per l'uso del pilota sulla catena comune R18 composta. L'osservatore di R14 richiede ancora i byte del coordinatore storico. Il launcher originale, il passaggio al custode e il relativo protocollo sono inoltre in fascicoli separati. Il nuovo soggetto deve vincolarli insieme e provare in replica la sequenza integrata di avvio, chiusura e rilascio, mantenendo il piano di una sola invocazione sul FITS originale di Orione.

[Prerequisiti misurati ed esito ARB tecnico](MGC-R14-prerequisiti-riscontro.json)

## Passaggio al custode MGC con R18 in replica

I byte esatti del custode R18 composto R2 e il passaggio MGC già congelato hanno completato il binding e il rilascio su un registro temporaneo. Il processo testimone è stato avviato dopo la conferma di disponibilità del custode. Il caso valido ha prodotto una ricevuta verificata dopo l'uscita del processo originale. Nei tre casi con dossier alterato, risposta riferita a un'altra richiesta o doppia risposta, la prenotazione della replica era ancora trattenuta prima della pulizia.

Il dossier della prova è sintetico e il piano scientifico conserva la sua impronta. Restano da qualificare l'ingresso operativo con l'osservatore allineato al coordinatore definitivo, le firme e l'ammissione R4.

[Casi e impronte del collaudo in replica](MGC-passaggio-R18-replica-riscontro.json)

## Osservazione del processo originale con R18 in replica

Due esecuzioni su DSG-Shared hanno restituito lo stesso esito. L'osservatore DECAM adattato in replica ha verificato il custode R18 e il processo testimone tramite gli handle Windows. La proiezione per il renderer coincideva con quella attesa dal piano Orion e la proiezione Node riportava l'impronta del manifest R18. L'osservatore ha respinto una concessione con l'impronta del record attivo alterata e ha rifiutato una nuova verifica dopo l'uscita del testimone.

La replica usava un registro temporaneo e il manifest R18 in bozza. La prenotazione temporanea era ancora trattenuta alla fine dell'osservazione. Il collaudo operativo richiede il pacchetto firmato installato, la qualifica del servizio e l'ammissione R4 per la prova scientifica MARS/MGC.

[Riscontro e impronte del collaudo](MGC-osservatore-R18-replica-riscontro.json)

## Controllo del dossier del pilota MGC

Il controllo legge il rapporto firmato e lo confronta con le soglie del piano Orion e con le impronte dei tre prodotti riportate nella ricevuta. Verifica anche gli scarti WCS registrati e le impostazioni lette prima e dopo MGC. Due esecuzioni su un dossier di replica hanno respinto cinque alterazioni delle misure o dei riferimenti ai prodotti. Il descrittore e le impostazioni della replica appartengono a un altro dossier. Restano da verificare sulle uscite native del piano Orion i parametri effettivi e i risultati scientifici.

[Rapporto e impronte del collaudo](MGC-criteri-pilota-replica-riscontro.json)

## Passaggio Drizzle al custode R18 in replica

Su DSG-Shared, il percorso Drizzle con le impronte aggiornate e il custode R18 hanno associato un processo testimone usando PID e ora di creazione. Il file di layout di 12 byte coincideva con il descrittore. Dopo l'uscita normale del testimone, il custode ha emesso la ricevuta di rilascio del registro temporaneo. Alterando un byte del layout, la prenotazione e rimasta trattenuta. Anche il cambiamento dell'autorita simulata ha conservato la prenotazione e ha impedito di inviare la richiesta al testimone.

Le autorizzazioni erano simulate e il test si e svolto su file temporanei. Il layout sara verificato in PixInsight quando sara disponibile il pacchetto R18 firmato, installato e ammesso dal coordinatore. Il caso DrizzleIntegration resta da provare separatamente.

[Rapporto e impronte del collaudo](Drizzle-passaggio-R18-replica-riscontro.json)

## Riconciliazione dei collaudi operativi del 11 dicembre

Sette riscontri sono stati riletti su due copie fisiche. Di tre rapporti sono stati verificati anche i riferimenti pubblicati su GitHub. I risultati riguardano il processo testimone MGC, il controllo del dossier Orion, il layout Drizzle, la ripresa della pubblicazione R18 dopo l'arresto del processo, la trattenuta della prenotazione e la verifica delle ricevute API probe BKL-051 in replica. Il controllo dei 50 flat storici ha trovato 50 piani pixel distinti.

L'inventario scientifico BKL-046 conserva 4.920 requisiti, 25 assi aperti, sette famiglie aperte e zero chiusure scientifiche. Le prossime evidenze richieste sono l'installazione e l'ammissione del coordinatore R18 e il primo FITS reale acquisito via Eagle per BKL-051. La consegna integrale v571 segue la decisione di distribuzione privata.

[Riscontri, archivi e riferimenti GitHub](BKL046-BKL051-collaudi-operativi-riconciliati.json)

## Precisione e copertura del mosaico NGC 288

Nel confronto tra il mosaico DRZ pubblicato e la replica, il contesto e il supporto dei pesi positivi coincidono. I dieci contributi dei rivelatori sono stati ricondotti alle cinque esposizioni con le schede DnnnDATA. Le 144 differenze del piano dei pesi sono entro due ULP Float32. Nel piano scientifico 514 campioni differiscono. Il massimo di 619 ULP corrisponde a circa 1,13e-9 elettroni/s e si trova in un campione vicino a zero. Il massimo scarto assoluto, circa 7,63e-6 elettroni/s, equivale a un ULP in un campione di circa 100 elettroni/s.

Questi valori fissano un riferimento per valutare congiuntamente precisione numerica e scarto assoluto su questo mosaico. La prova PixInsight resta soggetta al piano scientifico e all'ammissione R4.

[Riscontro per piano e numero di esposizioni](NGC288-precisione-copertura-replica-riscontro.json)

## Rilettura delle prove native storiche

Per BKL-046, il testimone Stream34 su PixInsight build 1719 ha calcolato gli hash di otto file. La rilettura ha ricalcolato tutti gli SHA-256 su 139.469.422 byte, confrontato i record di acquisizione e rilascio R4 e verificato la chiusura della finestra originale. I 52 campioni di memoria del processo sono rimasti sopra i minimi operativi registrati. La prova copre l'hashing a flusso e il ciclo di vita del processo.

Per BKL-051, le due prove API storiche hanno avuto rilascio R4 con codice zero. I loro identificativi sono distinti da quelli del fascicolo R18 attuale. Il verbale R6 del 27 ottobre attestava dieci bias su 80 fotogrammi. I nove verbali successivi, fino al 15 novembre, chiudono la copertura tecnica dei 70 flat rimanenti. Il rilascio scientifico e la campagna Eagle richiedono le rispettive prove.

[Riscontri e impronte delle prove storiche](BKL046-BKL051-prove-native-storiche.json)

## Copertura finale della calibrazione storica BKL-051

La catena dei verbali dal 27 ottobre al 15 novembre 2026 copre tutti gli 80 fotogrammi storici in dieci serie. Per otto serie flat sono stati riletti gli archivi e ricalcolate le impronte delle 16 mappe XISF di media e varianza. Per le prime due serie sono stati riletti il verbale, l'esito nativo e le due revisioni. Non risultano fotogrammi storici pendenti nella copertura tecnica. Restano da qualificare gain, rumore di lettura e applicabilita temporale. La campagna Eagle ha il proprio piano di acquisizione.

[Catena dei verbali e impronte delle mappe](BKL051-calibrazione-storica-80-riconciliazione.json)

## Ricalcolo delle mappe storiche M51 BKL-051

Per quattro serie M51, Green, HA 7nm, L-Pro e Red, sono stati ricalcolati i momenti interi di 237.772.800 campioni UInt16 da 40 flat originali verificati per impronta. Le otto mappe native Float64 di media e varianza sono state confrontate in tutti i pixel. Gli scarti massimi assoluti, su campioni normalizzati, sono 2,22e-16 per la media e 1,76e-18 per la varianza, entro i massimi registrati nei riscontri precedenti. Il ricalcolo verifica i prodotti descrittivi archiviati. La qualifica del gain e del rumore di lettura richiede la campagna dedicata.

[Ricalcolo e impronte delle mappe](BKL051-M51-ricalcolo-mappe-storiche-riscontro.json)

## Estensione dei pixel DQ256 in NGC 288

Sulle otto pose lunghe F606W si sono esaminati 400 abbinamenti alle pose brevi, con 354 ritagli interamente disponibili. Il bit DQ 256 era presente entro tre pixel dal centro in 186 abbinamenti, relativi a 48 sorgenti distinte. I pixel marcati collegati al nucleo raggiungevano al massimo 2,455 pixel dal centro, anche ammettendo piccoli salti verticali. Nei ritagli completi nessun abbinamento con pixel DQ256 entro 14 pixel era privo di un nucleo marcato.

Il controllo riguarda la geometria dei flag originari di queste pose. Per valutare il flusso recuperabile, le scie prive del flag e la contaminazione da sorgenti vicine servono misure dedicate.

[Riscontro e impronte degli archivi H e K](NGC288-estensione-dq256-riscontro.json)

## BKL-051, indipendenza dei fotogrammi QHY695A

L'analisi confronta gli SHA-256 dei piani UInt16 decodificati. Rifiuta una copia esatta dei pixel del pilota o di un altro fotogramma finale anche se il FITS ha un'intestazione, una data o un hash del file diversi. Riusando gli array gia verificati nell'analisi del lotto finale si evita la seconda lettura dei 208 FITS.

Il collaudo a pieno formato ha verificato 24 FITS sintetici del pilota e 208 del lotto definitivo. Ha respinto entrambi i riusi con header aggiornato e ha riprodotto i risultati del gain e della copertura del collaudo precedente. Restano da verificare gli ingressi reali di Eagle e l'indipendenza delle due sessioni di acquisizione.

[Riscontro del collaudo](BKL051-QHY695A-indipendenza-pixel-riscontro.json)

## Corrispondenza WCS delle aperture di NGC 288

Su 198 confronti tra pose brevi e lunghe con raggio di 14 pixel, 177 hanno conservato almeno il 95% del supporto in entrambe le immagini, il nucleo e i pixel con DQ256 quando presenti. Le coppie di pixel corrispondenti sono state verificate in entrambe le direzioni via WCS. In questi 177 casi il rapporto fotometrico coincide con quello della selezione precedente.

Il nuovo controllo ha escluso 21 casi per supporto insufficiente, fra cui due casi saturi con scarto maggiore del 5%. Dei 95 casi saturi ammessi dal controllo geometrico, 94 rientrano nel 5%. Il conteggio vale per il sottoinsieme conservato. Gli esclusi rendono impropria un'estensione diretta della percentuale all'intero campione.

[Riscontro e impronte degli archivi H e K](NGC288-corrispondenza-pixel-riscontro.json)

## Ripresa della pubblicazione R18 tra registro e CURRENT

In una replica NTFS su DSG-Shared, tre processi sono stati interrotti prima di scrivere il vincolo al registro, dopo averlo scritto e dopo aver sostituito CURRENT.json. Un nuovo processo ha osservato la sequenza 0, 0, 1, 2 sotto lock esclusivo. La rimozione del vincolo a pubblicazione conclusa ha provocato il rifiuto della replica. Due esecuzioni hanno prodotto lo stesso riscontro.

Il registro usato era una chiave HKCU dedicata alla prova, poi rimossa. La prova copre l'arresto dei processi nei passaggi finali. La configurazione HKLM di produzione, il comportamento dopo perdita di alimentazione e l'ammissione R4 richiedono evidenze proprie.

[Riscontro del collaudo](R18-transizione-registro-riscontro.json)

## BKL-051, ripetibilita spaziale nei dieci bias storici

Il ricalcolo ha riprodotto sulla copia H e su K i momenti di 59.443.200 pixel UInt16, acquisiti in 10 bias da 1 ms della stessa sessione. La varianza campionaria mediana per pixel e 335,96 ADU quadrati. Le mappe di varianza ottenute dividendo l'acquisizione in due meta contigue oppure alternate hanno correlazioni di Pearson rispettivamente 0,00014 e 0,00091. Nelle code superiori allo 0,1%, con eventuali ex aequo inclusi, 7 e 5 pixel ricorrono nelle due meta. Le mappe delle medie hanno correlazioni 0,0576 e 0,0561.

Il riscontro documenta la scarsa ripetibilita della graduatoria della varianza pixel per pixel in questa serie breve. Non determina la precisione della stima del rumore sull'intero sensore o la sua conversione in elettroni. Restano necessari i dark appaiati acquisiti nelle due sessioni previste dalla campagna.

[Riscontro del ricalcolo](BKL051-QHY695A-ripetibilita-bias-riscontro.json)

## Rilettura dei descrittori e dei binari R18

Su DSG-Shared, gli eseguibili Python e PixInsight coincidono con le impronte di entrambe le candidate. Le 24 dipendenze esterne gia presenti coincidono per ciascun descrittore. I quattro descrittori sono stati riletti contro 62 file revisionati per ciascuna operazione di R18 Composto R2 e 60 per ciascuna operazione di Ripresa R3.

Ciascun launcher ha 51 file ancora assenti dalla propria destinazione operativa e verificati nelle copie di revisione. Il pacchetto di replica conserva entrambi gli insiemi, in tutto 102 file, e la prova li ha riletti dagli archivi H e K. Il CURRENT canonico e ancora quello storico. Restano da verificare le firme e il preflight sotto blocco dopo l'installazione autorizzata.

[Riscontro dei quattro descrittori](R18-descrittori-prontezza-riscontro.json)

## Conoscenza v415 e v416 con opzioni ruotate

Le stesse otto domande sono state eseguite con tre seed e quattro rotazioni cicliche. Le posizioni della risposta attesa sono bilanciate e il modello locale e rimasto lo stesso. L'esecuzione originaria era corretta in 21 e 23 risposte su 24. Nel disegno bilanciato risultano corrette 65/96 per v415 e 83/96 per v416. Le risposte semantiche cambiano con l'ordine in 17/24 gruppi v415 e 10/24 gruppi v416.

Le rotazioni e i seed ripetono le stesse domande. Il riscontro misura la sensibilita del modello ai due estratti e alla presentazione delle opzioni. La validazione su casi fisici indipendenti e sul flusso PixInsight resta aperta.

[Riscontro del confronto controllato](Conoscenza-opzioni-ruotate-riscontro.json)

## BKL-051, riferimento a pieno formato dei flat Blu M51

Sono stati ricalcolati 59.443.200 campioni dai dieci originali della serie CAL-SERIES-01. Gli hash corrispondono alla rilettura dei file successiva alla prova PixInsight 1.9.5 build 1706. I ricalcoli dalle due copie fisiche H e K producono le stesse mappe intere di somma e numeratore della varianza campionaria. Le rispettive impronte e i denominatori permettono di ricostruire media e varianza senza arrotondamenti intermedi.

Le mappe native originarie della serie Blu non erano disponibili nelle ubicazioni verificate. Il riscontro costituisce un riferimento numerico indipendente, con un campionamento di controllo a doppia precisione, in vista del confronto con le mappe native. Il gain fisico resta da misurare con la campagna QHY695A.

[Riscontro del ricalcolo](BKL051-M51-flat-blu-riscontro.json)

## Rendiconto congiunto dei requisiti aperti

Otto nuovi riscontri sono stati riletti dal commit di pubblicazione, dalla testa della PR e dagli archivi H e K. Il registro BKL-046 conserva le 4.920 voci storiche, i 25 assi e le sette famiglie aperte. Le evidenze indicizzate salgono a 47, con l'estensione DQ256, il supporto WCS reciproco e il confronto tra estratti di conoscenza con opzioni ruotate. Le chiusure scientifiche restano zero.

Il piano QHY695A BKL-051 richiede due sessioni da 104 fotogrammi. Il fascicolo distingue gli 80 frame storici revisionati, i nuovi ricalcoli e il collaudo sintetico d'indipendenza dei FITS. Il percorso di accettazione parte dal primo FITS reale di Eagle, prosegue con il pilota e le due sessioni reali e richiede la prova nativa ammessa da R4. Le evidenze sull'installazione in replica del coordinatore sono collegate ai due percorsi senza promuovere lo stato operativo.

[Registro integrato e impronte](Rendiconto-integrato-BKL046-BKL051.json)

## Riconoscimento senza forma o orientamento noti in NGC 288

Su 55 ritagli dei mosaici, ogni iniezione e stata valutata contro quattro sagome. La soglia usa il massimo fra le sagome sui ritagli senza iniezione dell'altra visita. Per le strutture ampie a 0,75 sigma, con fondo planare, 56 dei 110 casi superano la soglia e in tre casi la sagoma vincente ha forma e orientamento corretti. Per i filamenti, 49 casi superano la soglia e 44 recuperano entrambi i parametri. Le 110 iniezioni per forma riusano due volte i 55 fondi con orientamenti diversi.

La prova parte da posizioni note, usa due visite dello stesso campo e valuta iniezioni analitiche. Il superamento della soglia e il riconoscimento morfologico sono due risultati distinti. Restano da verificare la ricerca su posizioni ignote, la trasferibilita su altri campi e il confronto MGC nativo.

[Riscontro del confronto](NGC288-rilevazione-cieca-riscontro.json)

## BKL-051, intervalli di esposizione nei FITS

Il controllo usa DATE-OBS come inizio della posa, EXPTIME per la durata e l'ultima cifra del timestamp per stimare l'incertezza di rappresentazione. Distingue posa che si estende oltre la sessione, sovrapposizione incompatibile con una singola camera e intervalli ambigui per risoluzione insufficiente.

Su 208 FITS sintetici a pieno formato ha riconosciuto una posa il cui inizio rientrava nella sessione ma la cui fine oltrepassava la chiusura. La campagna reale richiede ancora la conferma del significato di DATE-OBS e dell'orologio Eagle. I rapporti si collegano tramite l'impronta del manifesto.

[Riscontro del collaudo](BKL051-QHY695A-intervalli-fits-riscontro.json)

## BKL-051, doppia custodia della campagna QHY695A

Il lotto viene pubblicato separatamente su H e K dopo la verifica delle impronte. Il nome include lo SHA-256 del manifesto. Una copia completa riletta viene riusata dopo un'interruzione. Una copia differente viene conservata e respinta.

La prova ha usato 208 file sintetici di trasporto su H e K fisici, con identificativi volume distinti. Ha verificato la ripresa da una sola copia, il rifiuto di un file alterato e l'assenza di modifiche agli ingressi originali. I file della prova sono segnaposto per il trasporto. La verifica del formato, del tempo di acquisizione e del risultato scientifico usa i rispettivi collaudi.

[Riscontro del collaudo](BKL051-QHY695A-archiviazione-riscontro.json)

## Sensibilita del fondo diffuso alla separazione sul cielo

La proiezione WCS dei 55 ritagli delle due visite mostra una coppia sovrapposta su 754 confronti. L'intersezione occupa il 70,3% di un ritaglio. Un margine di 6,4 arcosecondi fra i centri lascia 24 ritagli nella prima visita e 27 nella seconda.

Sul medesimo sottoinsieme, ricalibrando dopo l'esclusione, le strutture ampie a 0,75 sigma con fondo planare superano la soglia in 64 casi su 102, contro 52 con la calibrazione precedente. Forma e orientamento coincidono in 5 casi contro 2. Per i filamenti, il conteggio sale da 45 a 63 e le classificazioni corrette da 41 a 56. La soglia sale in una visita e scende nell'altra. Il risultato documenta la sensibilita alla selezione dei fondi, senza stabilire indipendenza statistica o validazione nativa.

[Riscontro geometrico e numerico](NGC288-cielo-disgiunto-riscontro.json)

## Raccordo dei descrittori BKL-051 dopo le firme comuni

La prova usa l'assemblatore del perimetro R18 Composto R2, rilegge 126 sorgenti revisionati e ricalcola due descrittori da 86 righe a partire dal pacchetto prodotto con firme effimere. Le firme comuni e quelle dei due descrittori sono verificate separatamente. Le firme dei descrittori preliminari, il CURRENT di Ripresa R3, il CURRENT in bozza e un modulo di registro alterato vengono respinti.

Questo collaudo usa solo dati di replica e non avvia il custode. La generazione dei descrittori operativi richiede le firme comuni effettive e nuove approvazioni legate alle impronte finali.

[Riscontro del raccordo](R18-Composto-R2-raccordo-dopo-firme.json)

## R18 Composto R2, stesso CURRENT per MARS/ZTF e BKL-051

Un solo pacchetto del coordinatore, assemblato con firme effimere, alimenta entrambi i collaudi. Il client MARS/ZTF verifica i sette file comuni, i due verbali, il runtime e il comando del custode legato al CURRENT assemblato. Respinge registro in bozza, verbale alterato e comando con impronta difforme. Gli stessi byte alimentano il ricalcolo e la verifica dei due descrittori BKL-051.

La prova si ferma alla costruzione e verifica degli ingressi del custode. Installazione, ammissione R4 e avvio della prova nativa richiedono i controlli operativi sul pacchetto firmato effettivo.

[Riscontro del collaudo congiunto](R18-Composto-R2-raccordo-MARS-riscontro.json)

## Contesa tra i client sul registro R18 di replica

Tre prenotazioni consecutive alternano BKL-051 e BKL-046 MARS/ZTF sullo stesso registro NTFS di replica. In ogni fase, mentre il processo testimone originario era attivo, il secondo custode ha ricevuto WinError 32 e i record sono rimasti intatti. Dopo l'uscita del testimone, il custode ha scritto la ricevuta di rilascio verificata e l'altro client ha ottenuto una prenotazione distinta. Il risultato si e ripetuto in due esecuzioni. Il collaudo ha usato il codice del coordinatore revisionato, un CURRENT di replica e processi Python testimone. Restano da qualificare l'installazione di produzione, il preflight e l'ammissione R4 per la prima prova nativa.

[Riscontro del collaudo](R18-R2-contesa-registro-replica-riscontro.json)

## BKL-051: predizione della varianza M51 a filtro escluso

Stimando il modello su quattro filtri e prevedendo il quinto, l'errore quadratico medio relativo a pieno campo e 0,502% con intercetta libera e 0,681% con intercetta ancorata al bias storico. Nella regione centrale vale 0,501% e 0,796%. L'ordine si conserva usando solo i punti di interpolazione, compensando l'illuminazione, e in tutte le 3.125 combinazioni che escludono una coppia per filtro. Il confronto quantifica la trasferibilita tra i cinque filtri del campione storico. La calibrazione del gain fisico richiede acquisizioni indipendenti a piu livelli con dark appaiati.

[Riscontro numerico](BKL051-M51-varianza-filtro-escluso-riscontro.json)

## BKL-046 MGC, ricalcolo dei criteri numerici della replica

Il ricalcolo ha riprodotto i tre XISF sintetici con gli stessi SHA-256 del dossier firmato di replica. Il confronto indipendente rappresenta le distanze Float32 tramite codici interi ordinati. Su 8.376.324 pixel, la distanza massima dalla sottrazione attesa e zero ULP. I conteggi per le cinque alternative coincidono con il rapporto di replica. Una variazione di un ULP resta nella tolleranza e una variazione oltre due ULP e respinta. Il risultato copre l'aritmetica sui prodotti della replica. Il pilota nativo e la verifica delle unita fisiche restano aperti.

[Riscontro del ricalcolo](MGC-ricalcolo-Float32-replica-riscontro.json)

## BKL-051 R18 R2, collegamento dell'ingresso protetto

I due descrittori condividono 86 destinazioni. Ventiquattro dipendenze esistenti sono state rilette, 54 file di preparazione sono riutilizzabili, sette righe dipendono dalle firme comuni e l'ingresso protetto dipende dall'attestazione della policy della macchina. La replica ha compilato quest'ultima impronta e aggiornato la sola riga dell'ingresso in entrambi i descrittori prima delle firme scientifiche. Il client ha respinto la vecchia versione dell'ingresso, una policy alterata e le firme anteriori alla compilazione. Ha accettato entrambi i nuovi descrittori con ricevute di prova distinte. I byte operativi richiedono ancora attestazione, qualifica amministrativa e revisione. Il collaudo ha usato chiavi effimere.

[Riscontro del collaudo](BKL051-R18-R2-ingresso-compilato-riscontro.json)

## BKL-051 R18 R2, costruzione della policy della VM

Il collaudo ha costruito la policy dai byte del coordinatore di replica firmati con chiavi effimere, dall'identita del lock di prova e dalle impronte di Python, del canale di consegna e della policy di revisione. Il lettore del launcher ha verificato che le impronte del coordinatore coincidessero in entrambi i descrittori. La replica ha respinto una divergenza fra descrittori, un lock diverso, una prenotazione attiva, una baseline diversa, una ricevuta alterata e un interprete con impronta diversa. L'impronta operativa dipende ancora dai byte firmati effettivi e dalla rilettura protetta sulla VM.

[Riscontro del collaudo](BKL051-R18-R2-policy-macchina-replica-riscontro.json)

## BKL-051 Eagle, convenzione temporale dei FITS

Il controllo confronta DATE-OBS con intervalli testimone indipendenti di inizio e fine per pose di diversa durata. Valuta ciascuna interpretazione entro la precisione dichiarata e i limiti forniti per scarto e deriva dell'orologio. I FITS sintetici hanno riprodotto i quattro esiti possibili, inizio, fine, ambiguita e incompatibilita con entrambe le ipotesi. La convenzione effettiva di Eagle resta da verificare sui primi scatti reali con riscontri temporali indipendenti.

[Riscontro del collaudo](BKL051-Eagle-convenzione-DATE-OBS-riscontro.json)

### BKL-051 - Durate di posa comuni per il pilota QHY695A

Il controllo cerca dodici durate di posa che coprano, con lo stesso scatto, i livelli del piano sia nel pieno campo sia nella regione centrale. Interseca le finestre calcolate sui tratti lineari misurati e verifica il passo della camera. Il collaudo ha prodotto dodici durate comuni da 24 FITS sintetici a pieno formato. Ha anche individuato due cause distinte di mancata copertura: l'assenza di un intervallo comune e l'assenza di una durata disponibile al passo dichiarato. Il prossimo riscontro atteso è l'applicazione al pilota reale di Eagle. [Riscontro del collaudo](BKL051-QHY695A-Pilota-Durate-Comuni-riscontro.json)

### BKL-051 - Rumore dei dark a esposizione minima

Il controllo ricalcola il gain con intercetta libera e fissata a zero e converte il rumore dei dark da ADU a elettroni. Conserva le quattro stime per coppia in ogni regione e sessione e i motivi di inammissibilità dei fit. Il collaudo con misure sintetiche ha recuperato 2 e 1,5 elettroni per le due sessioni con il fit a intercetta libera. Il risultato riguarda i dark a esposizione minima. Il rumore di lettura resta da isolare e la verifica sulle due sessioni reali resta aperta. [Riscontro del collaudo](BKL051-QHY695A-Rumore-Esposizione-Minima-riscontro.json)
    
### BKL-051 - Dipendenza dalla durata della varianza dei dark

Il controllo usa il manifesto di acquisizione per legare ogni coppia di dark alla sua durata. Stima l'intercetta della relazione tra durata e varianza temporale, conserva i residui e ripete il calcolo omettendo una durata alla volta. Il collaudo sintetico ha recuperato 1,6 e 1,5 elettroni a esposizione zero nelle due sessioni di prova. Il risultato sui dati reali potrà includere contributi del sistema di lettura e della quantizzazione. Restano da verificare le due sessioni QHY695A.
[Riscontro del collaudo](BKL051-QHY695A-Varianza-Dark-Tempo-riscontro.json) · [EMVA 1288 Linear, sezione 3.1](https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf#page=12)

### BKL-051 - Capacità per la campagna QHY695A

Il controllo dalla VM conferma che H: via U: e il percorso di lavoro su K: dispongono dei 2.996.000.000 byte previsti dal piano congelato per 208 fotogrammi, pilota e manifesti. La precedente interrogazione di K: usava un percorso UNC malformato. O: disponeva di 758.468.608 byte. Restano da verificare la connessione a Eagle e il primo FITS reale. [Riscontro di capacità](BKL051-QHY695A-Capacita-Acquisizione-v2-riscontro.json)


## BKL-046 NGC 288, coppie stellari con nucleo escluso

Sono state valutate 960 iniezioni su 20 riquadri di due pose ACS F606W. Il confronto sottrae la misura originale dalla misura con iniezione, usando la stessa maschera in entrambi i fit. Con rapporto di flusso 100:1 ed esclusione dei pixel sopra il 25% del picco iniettato, sostituire la PSF locale con quella al centro del chip da un errore mediano sul flusso debole dell'11,47% a quattro pixel di separazione e dell'1,76% a otto. Entro il 5% rientrano rispettivamente 10 e 38 casi su 40. Il fit con le stesse PSF locali dell'iniezione riproduce il flusso e funge da controllo positivo. Il confronto isola maschera e sensibilita alla PSF, con posizioni note, senza riprodurre elettronica o blooming.

[Riscontro numerico](NGC288-coppie-esclusione-nucleo-riscontro.json)

## Rendiconto congiunto aggiornato

La rilettura ha collegato 13 riscontri pubblicati alle copie verificate su H: e K:. Il rendiconto BKL-046 conserva 4.920 requisiti storici, sette famiglie e 25 assi. Le evidenze assegnate agli assi passano da 47 a 50, senza chiusure scientifiche. Il piano BKL-051 conserva 208 fotogrammi in due sessioni indipendenti. Gli 80 fotogrammi storici riesaminati restano documentati separatamente. La qualifica del coordinatore e le prove a chiavi effimere restano evidenze operative di replica. Per le prove native servono la qualifica amministrativa, le firme operative e l'ammissione R4. Per il gain fisico servono i FITS Eagle con dark appaiati.

[Rendiconto con impronte e riscontri](Rendiconto-integrato-BKL046-BKL051-aggiornato.json)

## BKL-046 NGC 288, effetto della rimozione dei pixel DQ256

La misura ha riprodotto i 198 abbinamenti della fotometria reciproca e ha usato i 177 con supporto verificato. In 95 abbinamenti saturi, relativi a 42 sorgenti, l'esclusione dei pixel DQ256 nella posa lunga rimuove il 22,43% mediano del flusso di apertura. Il rapporto mediano lungo/breve corretto per la durata passa da 1,009 a 0,788. Escludendo anche i pixel reciproci nella posa breve il rapporto e 1,070 e solo 29 abbinamenti su 95 rientrano nel 5% rispetto all'unita. Nei restanti 82 abbinamenti, senza il flag nel supporto, il confronto e invariato. Si tratta di pose ACS F606W d'archivio a gain 2. Il confronto quantifica l'effetto sul supporto fotometrico; resta da validare la separazione da una compagna reale.

[Riscontro numerico](NGC288-rimozione-DQ256-riscontro.json)

## BKL-051 Eagle, rilettura dopo un'interruzione

Il controllo usa il registro di acquisizione, le finestre temporali originarie e i dodici livelli del piano. Rilegge i FITS disponibili e distingue gruppi completi, assenze, file fuori sessione, file non elencati e duplicati dei campioni pixel anche quando gli header differiscono. Il collaudo sintetico ha confermato il rifiuto di un nome riusato e di finestre sovrapposte. Il manifesto definitivo e la verifica scientifica richiedono le sessioni reali complete.

[Riscontro del collaudo](BKL051-QHY695A-sessione-interrotta-riscontro.json)

## BKL-046 Conoscenza, ripetizione a seed invariato

Due avvii indipendenti del medesimo modello CPU locale hanno ripetuto 96 richieste ciascuno, con due versioni della conoscenza, quattro domande, quattro rotazioni e tre seed. Le 96 coppie a prompt e seed identici hanno fornito lo stesso esito. Cambiando seed, si sono osservati esiti diversi in 2 gruppi su 16 per v415 e 3 su 16 per v416, in entrambi gli avvii. Le risposte corrette per avvio sono 35 su 48 e 42 su 48. Il risultato riguarda i quattro quesiti selezionati con risposte a scelta vincolata e un solo runtime. Non stabilisce ripetibilita su altri backend o accuratezza su immagini native.

[Riscontro del confronto](BKL046-conoscenza-ripetizione-stesso-seed-riscontro.json)

## BKL-046 Conoscenza, profilo CPU di prefill

Il controllo appaiato ha ridotto da quattro a due i thread di elaborazione del prompt nel medesimo runtime locale. Pesi, prompt, seed e quattro thread di generazione restano identici. Le 32 risposte coincidono con la baseline, comprese 12 risposte corrette su 16 per v415 e 14 su 16 per v416. Il confronto isola il profilo di prefill sul sottoinsieme a un seed. La portabilita fra backend e il comportamento su dati scientifici indipendenti restano da verificare.

[Riscontro del confronto](BKL046-conoscenza-thread-prefill-riscontro.json)

## BKL-046 Conoscenza, adattatori locali

Il confronto ha inviato 32 richieste appaiate allo stesso modello locale, passando da completamento diretto a interfaccia chat. Il template restituito dal server coincide byte per byte con il prompt costruito dal client. Tutte le sequenze di token ottenute con il tokenizer coincidono e corrispondono per lunghezza al conteggio del prompt nell'interfaccia chat. Tutte le risposte coincidono, con 12 corrette su 16 per v415 e 14 su 16 per v416. L'interfaccia chat non restituisce i parametri effettivi del campionatore. Il risultato copre il campione a scelta vincolata su un seed e un backend locale.

[Riscontro del confronto](BKL046-conoscenza-adattatori-locali-riscontro.json)

## R18, collaudo amministrativo della replica R5

Su DSG-Shared, R5 ha superato la preparazione elevata e la verifica separata con il token ordinario di DSGSetup. La correzione usa la forma canonica per tre descrittori ACL equivalenti verificati da ARB e RQ. Il token ordinario legge la chiave HKLM64 di replica, apre il lock in esclusiva e crea, rilegge e rimuove il record testimone. I tentativi di modifica amministrativa sono respinti. La rilettura del CURRENT canonico conferma la baseline precedente. Il risultato riguarda la replica amministrativa e non conferisce ammissione R4.

[Riscontro del collaudo](R18-R5-collaudo-amministrativo-replica-riscontro.json)

## Fotometria nativa sulle pose lunghe di NGC 288

[Confronto FLT/FLC sulle otto pose da 130 s](NGC288-FLC-FLT-pose-lunghe.md)

## Rilettura CALACS delle pose lunghe NGC 288

[Confronto integrale dei piani SCI, ERR e DQ](NGC288-CALACS-FLT-pose-lunghe.md)

## Preparazione del replay CTE di NGC 288

[Piani e riferimenti per le otto pose da 130 s](NGC288-CALACS-preparazione-replay-CTE.md)

## Dither WCS nelle due visite di NGC 288

[Misura sulla seconda visita con lo stesso metodo](NGC288-dither-WCS-seconda-visita.md)

## Rumore sui pixel nativi delle pose lunghe di NGC 288

[Confronto FLT/FLC sulle due visite](NGC288-rumore-nativo-pose-lunghe.md)

## Orion Correction

[Qualifica in replica del coordinatore, dei canali NTFS e dell’iscrizione dedicata](Orion-Correction-Qualifica-Replica.md).

## API-probe BKL-051

[Chiusura della prova di compatibilità API su dati sintetici](BKL051-API-Probe-Chiusura-Nativa.md).

## BKL-051, varianza spaziale nei flat M51 e nei bias storici

Il confronto usa 25 coppie di flat su cinque filtri e cinque coppie di bias QHY695A. Per blocchi quadrati non sovrapposti si divide la varianza delle medie di blocco per quella dei singoli pixel e si moltiplica per il numero di pixel per blocco. Un rapporto vicino a 1 è coerente con la scala attesa per pixel indipendenti. Il calcolo usa due origini della griglia.

Su blocchi 8×8 a pieno campo i flat vanno da 0,990 a 1,013. Nei bias la mediana è 0,806 e una coppia raggiunge 2,517. Sottraendo la media di ciascun quadrante il massimo si riduce a 1,816. Il confronto riguarda sessioni e date diverse. Per stimare il gain fisico servono flat a più livelli e dark appaiati acquisiti nel pilota. [Riscontro numerico](BKL051-M51-rumore-spaziale-bias-flat-riscontro.json)

## BKL-046, trasferimento spaziale della covarianza ACS

Gli esiti congelati su NGC 104 e N11B sono stati ricalcolati separatamente per esposizione, raggio, prodotto, chip e metà orizzontale del rivelatore. La misura confronta la distanza della dispersione robusta normalizzata dal valore ideale 1, usando gli stessi centri di apertura per ciascun modello.

La covarianza attenuata avvicina la dispersione a 1 in 30 dei 32 strati su NGC 104. Il vantaggio resta per tutte le omissioni di una finestra in 27 strati. In N11B la stessa correzione peggiora 51 dei 64 strati e il peggioramento resta per tutte le omissioni in 46. Gli strati condividono esposizioni. Il risultato esclude l'uso indifferenziato del correttore sui due campi e lascia aperta la qualifica del rumore assoluto. [Riscontro numerico](Covarianza-Nativa-Strati-Esterni-riscontro.json)

## BKL-046, confronto appaiato F658N e F660N in N11B

Il modello congelato su NGC 288 è stato applicato alle quattro coppie di prodotti FLT e FLC F658N dell'ACS/WFC, con verifica delle versioni provenienti da MAST. Le quattro esposizioni F658N sono state abbinate a quelle F660N per posizione nominale e durata di 348 o 465 s. [Archivio HST di MAST](https://registry.opendata.aws/mast-hst/)

La covarianza attenuata avvicina la dispersione normalizzata a 1 in 56 dei 64 strati F658N e in 13 dei 64 strati F660N. Il segno dell'effetto cambia in 14 dei 16 confronti per esposizione, raggio e prodotto. Le esposizioni e i pixel di supporto differiscono fra le bande. Il confronto verifica la trasferibilità del modello a queste serie e lascia aperta la stima dell'effetto isolato del filtro. [Riscontro numerico](Covarianza-N11B-F658N-F660N-riscontro.json)

### N11B a parità di maschera sul rivelatore

Il confronto è stato ripetuto imponendo gli stessi pixel del nucleo e dell'anello di fondo nelle due bande e nei prodotti FLT e FLC. Le regole di maschera e il modello di covarianza sono rimasti quelli congelati. I confronti dispongono di 527–976 aperture con supporto comune.

La covarianza attenuata avvicina la dispersione normalizzata a 1 in tutti i 16 confronti F658N e in nessuno dei 16 confronti F660N. La scelta dei pixel ammissibili sul rivelatore non spiega il divario osservato. Le due serie conservano esposizioni diverse e lo stesso indice del rivelatore può campionare punti diversi del cielo. L'effetto isolato del filtro e la qualifica del rumore assoluto restano aperti. [Riscontro a maschera comune](Covarianza-N11B-Maschera-Comune-riscontro.json)

La WCS delle esposizioni fornisce uno scarto mediano tra 0,60 e 0,83 pixel a seconda della coppia e del chip. Solo 20 dei 4.608 centri della griglia geometrica distano mezzo pixel o meno. Questo dato quantifica lo scostamento sul cielo per una griglia di prova. Rimane da verificare un confronto con aperture registrate sul cielo.

### N11B con centri registrati sulla WCS

I centri delle aperture F660N sono stati scelti nel pixel nativo più vicino alle posizioni F658N previste dalla WCS, senza ricampionare. Un'unica maschera relativa è stata applicata a ciascuna coppia di aperture. Lo scarto residuo mediano è 0,31 pixel. La covarianza attenuata migliora 16 confronti su 16 in F658N e 1 su 16 in F660N. [Riscontro con centri registrati](Covarianza-N11B-Registrazione-Nativa-riscontro.json)

Sulle stesse aperture appaiate, la covarianza attenuata porta la varianza prevista a 1,663 volte il valore diagonale in F658N e a 1,662 in F660N, come mediane dei 16 strati per banda. Con la stessa correzione, la mediana della dispersione robusta normalizzata passa da 1,292 a 0,982 in F658N e da 1,053 a 0,845 in F660N. La differenza nell'esito è coerente con livelli di dispersione diversi prima della correzione. Le 11.846 coppie di misure includono aperture e prodotti correlati. Il confronto non qualifica il rumore assoluto. [Riscontro delle varianze appaiate](Covarianza-N11B-Inflazione-Varianza-riscontro.json)

Sulle quattro coppie di esposizioni N11B, il confronto di rango entro ciascun riquadro mostra una concordanza modesta fra F658N e F660N. Con la varianza diagonale, la mediana delle otto mediane per esposizione e raggio è 0,114 per FLT e 0,102 per FLC. Il controllo fra FLT e FLC della stessa banda è 0,999 in F658N e 0,996 in F660N. I tre modelli di varianza producono valori simili. Le aperture sono correlate e il confronto resta descrittivo per queste quattro coppie. [Riscontro della concordanza locale](Covarianza-N11B-Concordanza-Locale-riscontro.json)

Il rendiconto collega questa verifica e gli altri tre riscontri N11B alle evidenze sull'asse del rumore correlato. Registra anche il confronto storico bias–flat di BKL-051 e il test di arresto del processo in replica di BKL-046. Restano aperte le sette famiglie scientifiche. [Rendiconto aggiornato](Rendiconto-integrato-BKL046-BKL051-aggiornato.json)

### BKL-046 - Coordinate del caso di controllo CALACS per WHPX

Il verificatore affianca il confronto dei pixel con un controllo delle coordinate celesti. Ha riletto i FLT e FLC TCG di riferimento della posa da 10 s e verificato 81 coordinate per chip e prodotto. Un controllo sintetico ha rilevato una variazione del riferimento celeste. L’esito riguarda il verificatore. Per qualificare WHPX servono una nuova esecuzione, il confronto dei prodotti e il tempo a parete. [Riscontro del collaudo](CALACS-WHPX-Coordinate-Collaudo-riscontro.json)

### BKL-046 - Esito del replay CALACS da 130 secondi

Nel replay TCG di `j9l9abyqq`, CALACS ha raggiunto il limite di otto ore con la correzione dell’amplificatore D in corso. Il registro attesta il completamento di C e il codice 124 nel guest. QEMU è uscito regolarmente dopo 8 ore, 5 minuti e 37 secondi a parete. L’archivio di interruzione è stato riletto su H: e K:. Il replay ha prodotto zero FITS verificati. [Riscontro del replay](CALACS-Replay-Esteso-130s-Interruzione-20261212.json)

### BKL-046 - Bit DQ 256 nei nuclei delle pose lunghe di NGC 288

Nelle due visite ACS/WFC F606W da 130 s, il bit 256 nel nucleo coincide tra FLT e FLC in tutte le 755 valutazioni in cui le due immagini hanno un chip comune univoco. Le altre 133 valutazioni restano senza classificazione. Tra le 111 sorgenti Gaia, il bit è sempre assente per 50, sempre presente per 34 e variabile tra le esposizioni valutabili per 27. I casi con bit presente in entrambi i prodotti hanno tutti supporto insufficiente per la fotometria appaiata. La lista conserva i casi variabili per i controlli successivi sul recupero del flusso. [Riscontro](BKL046-NGC288-Pose-Lunghe-DQ256-Nuclei-20261212.json)

### BKL-046 - Controllo del recupero dalle ali in NGC 288

La selezione appaia esposizioni della stessa sorgente, visita e chip, una con bit DQ 256 nel nucleo e una senza. Tra le 113 coppie, 101 superano i controlli del riferimento. Sette sorgenti hanno un riferimento valido a 12 pixel in entrambe le visite. [Coppie](BKL046-NGC288-DQ256-Coppie-Controllo-20261212.json) · [Qualità dei riferimenti](BKL046-NGC288-DQ256-Qualita-Riferimenti-20261212.json)

Le 13 coppie con due nuclei puliti danno una differenza mediana assoluta per sorgente dello 0,33% per FLT e dello 0,39% per FLC. Sui dati FLC delle stesse coppie, oscurare il nucleo e usare solo le ali per stimare il flusso dell’apertura da 12 pixel porta la differenza mediana al 5,35%, 4,10% o 5,14% escludendo rispettivamente 3, 6 o 9 pixel di raggio. I due anelli di fondo sono valutati separatamente. La prova riguarda nuclei puliti oscurati. Rimane aperta la validazione del recupero sui nuclei marcati dal rivelatore. [Controlli](BKL046-NGC288-DQ256-Controlli-Due-Nuclei-Puliti-20261212.json) · [Ripetibilità](BKL046-NGC288-Controlli-Nuclei-Puliti-Ripetibilita-20261212.json) · [Prova sulle ali](BKL046-NGC288-DQ256-Ali-Nucleo-Nascosto-20261212.json)

### BKL-046 - Aperture subpixel e nuclei marcati in NGC 288

Sui nuclei puliti oscurati, il raggio di esclusione di 6 pixel è selezionato in 7 prove su 8 lasciando fuori una sorgente alla volta. L’errore mediano sulle sorgenti escluse è 4,66%. Gli scarti fra le posizioni subpixel raggiungono 1,26 pixel. [Controllo per sorgente](BKL046-NGC288-Ali-DQ256-Fuori-Campione-Per-Sorgente-20261212.json) · [Fasi subpixel](BKL046-NGC288-Ali-DQ256-Fase-Subpixel-20261212.json)

A 6 pixel, l’interpolazione bilineare riduce l’errore da 4,84% a 3,00% sulle cinque coppie con supporto sufficiente. Le aperture frazionarie centrano i pesi sulle coordinate subpixel senza ricampionare le immagini. Sulle 13 coppie pulite l’errore mediano scende da 4,12% a 1,62%, con miglioramento su sei sorgenti su otto. [Allineamento bilineare](BKL046-NGC288-Ali-DQ256-Allineamento-20261212.json) · [Aperture frazionarie](BKL046-NGC288-Ali-DQ256-Aperture-Frazionarie-20261212.json)

Sui nuclei marcati dal bit 256, il metodo produce stime per 69 coppie su 95 e per 26 sorgenti. Per le quattro sorgenti stimate in entrambe le visite, la differenza mediana assoluta è 1,07% e il massimo è 5,53%. I riferimenti puliti delle stesse sorgenti differiscono in mediana dello 0,44%. Il confronto misura la ripetibilità delle stime. Resta da verificare il flusso reale dei nuclei marcati. [Stime](BKL046-NGC288-DQ256-Nuclei-Marcati-Stime-20261212.json) · [Ripetibilità tra visite](BKL046-NGC288-DQ256-Nuclei-Marcati-Ripetibilita-Visite-20261212.json)

### Confronto con pose brevi per i nuclei DQ256 di NGC 288

Le stime dalle ali nelle esposizioni FLC F606W da 130 secondi sono state confrontate con il flusso diretto in due pose FLC distinte da 10 secondi, una per visita. Il confronto nella stessa visita è riuscito per 19 sorgenti su 26. Sono state usate aperture frazionarie da 12 px e gli stessi due anelli di fondo.

Per ogni sorgente è stata calcolata la mediana degli scarti con segno e poi il suo valore assoluto. La mediana dei 19 valori è del 2,13%, il massimo del 14,35%. 4 sorgenti superano il 5%. Gli anelli condividono pixel e le due visite coprono lo stesso campo. Restano aperti il trasferimento ad altri campi e la verifica nativa prevista dal protocollo.

[Misure, esclusioni e impronte degli ingressi](BKL046-NGC288-DQ256-Confronto-10s-20261212.json).

Il controllo della provenienza distingue la visita AB, registrata come `Failed Archived`, dalla visita AD, registrata come `Archived`. Il risultato aggregato su 19 sorgenti è descrittivo. Nella sola visita AD sono confrontabili 11 sorgenti. Lo scarto mediano è del 2,22%, il massimo del 7,23% e due sorgenti superano il 5%. Anche la visita 29 del medesimo campo è registrata come fallita. La ripetibilità fra visite riuscite resta aperta.

Per il campo indipendente NGC 6496 il rapporto mediano tra la posa ripetuta e la posa della visita fallita è 9,54 nei RAW e 9,51 nei FLT su 72 sorgenti. Il disaccordo è quindi già presente nei dati acquisiti. La causa non è stata stabilita.

[Verifica della provenienza e confronto separato per visita](BKL046-ACS10775-DQ256-Provenienza-Riferimenti-20261212.json).

### Verifica delle ali in un secondo campo ACS/WFC, NGC 104

Sulla sorgente isolata già identificata in NGC 104 sono state confrontate le configurazioni con due pose lunghe F606W da 150 s, due riferimenti brevi da 40 s scambiati fra stima e verifica, e due anelli di fondo. Il supporto minimo utile delle due pose lunghe è del 96,60% e del 94,08%, sotto la soglia del 97%. Entrambi i nuclei brevi e i campioni del fondo soddisfano i rispettivi controlli. Nessuna delle otto condizioni emette una misura di recupero.

Questa esclusione riguarda il metodo che stima il nucleo dalle ali. Il precedente controllo sulla carica misurata nella scia usava un supporto diverso. Resta necessario un campo indipendente con riferimenti brevi e supporto comune sufficiente.

[Riscontro e impronte degli ingressi](BKL046-NGC104-DQ256-Verifica-Ali-Diagnostica-20261212.json).

### Confronto tra ali e scia di saturazione su NGC 1850

Nel campione WFC3/UVIS1 F467M, le aperture frazionarie 6–12 px sulle ali sono state confrontate con l'apertura estesa lungo la scia DQ256 sulle stesse sorgenti e pose. I riferimenti da 10 s sono stati scambiati fra stima e verifica. Il campione iniziale era già stato selezionato con entrambe le pose brevi.

| Posa | Sorgenti confrontabili | Scarto mediano dalle ali | Scarto mediano con la scia | Oltre il 5%, ali / scia |
| --- | ---: | ---: | ---: | ---: |
| 300 s | 39 | 7,46% | 0,77% | 28 / 2 |
| 500 s | 35 | 7,24% | 0,88% | 22 / 0 |

I valori sono mediane per sorgente degli scarti assoluti dopo la sintesi delle ripetizioni per sorgente. I metodi differiscono per apertura e stima del fondo. La misura in UVIS non applica una correzione di area dei pixel e riguarda un solo chip e un solo filtro. L'esito riguarda il campione selezionato e la verifica su ACS/WFC resta aperta.

[Rapporto sulle ali](BKL046-NGC1850-DQ256-Verifica-Ali-20261212.json) · [Confronto appaiato sulle sorgenti](BKL046-NGC1850-Confronto-Ali-Scia-20261212.json)

### Verifica fotometrica ACS/WFC F606W sui nuclei DQ256 di 47 Tuc

Quattro FLC a gain 2, due da 40 s e due da 400 s, condividono 713 sorgenti Gaia dopo il controllo dei due chip. L'astrometria sulle stelle escluse dal fit raggiunge un P90 di 0,23–0,36 px. Il controllo dei nuclei individua 155 candidate prima delle esclusioni fotometriche. Le pose brevi e le lunghe risalgono a visite distinte, separate di circa 81 giorni e con rotazione relativa di circa 82°.

| Campione appaiato | Sorgenti | Scarto mediano dalle ali | Scarto con DQ256 in apertura | Scarto con scia estesa | Oltre il 5%, ali / apertura / scia |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tutti i metodi confrontabili | 25 | 12,32% | 0,96% | 0,96% | 21 / 1 / 1 |
| Controllo di affollamento superato | 18 | 13,01% | 1,03% | 1,03% | 16 / 0 / 0 |

Il controllo di affollamento esclude quattro sorgenti per un vicino Gaia e tre per un picco secondario nelle pose brevi. Il campione appaiato evidenzia un accordo migliore includendo DQ256. L'estensione lungo la scia non migliora la mediana nel campione appaiato. Restano aperti i contributi di sorgenti non risolte, la saturazione con trabocco orizzontale e la prova nativa. [Riscontro con impronte e archivi](BKL046-47Tuc-ACS-DQ256-Fotometria-e-Affollamento-20261212.json).

### Custodia degli ingressi di 47 Tuc nella replica R4

Su DSG-Shared, la replica NTFS ha mantenuto gli ingressi FITS e JSON in sola lettura fino all'uscita del processo padre originale. Con il testimone Node, l'uscita 0 ha prodotto una ricevuta di rilascio verificata. Con uscita 44, la prenotazione di prova e' rimasta trattenuta e la ricevuta di rilascio risultava assente. I riscontri sono identici e gli archivi sono stati riletti su H: e K:. La qualifica del launcher canonico e la prova nativa con PixInsight restano aperte. [Riscontro della replica](BKL046-47Tuc-Collaudo-Replica-R4-20261212.json).

### Ripetibilità nelle due pose da 400 s di 47 Tuc

L'intersezione di sorgenti, anelli di fondo e tre metodi nelle due pose contiene 14 sorgenti. Il controllo di affollamento ne conserva 11. Nel campione di 11, gli scarti assoluti mediani rispetto ai riferimenti brevi sono 1,33% e 1,26% includendo DQ256, e 11,06% e 11,10% con le sole ali. Nessuna sorgente supera il 5% in una delle due pose includendo DQ256. Le due pose lunghe provengono dalla stessa visita. Restano da verificare la generalizzazione a visite indipendenti e la prova nativa con PixInsight. [Riscontro di ripetibilità](BKL046-47Tuc-Ripetibilita-400s-ACS-20261212.json).

### Rifiuto delle generazioni miste R4 nel client BKL-051

Il verificatore del client API ha rifiutato i tre file sostituiti singolarmente, l'intera generazione di replica, il descrittore precedente con politica riallineata e il CURRENT di replica anche dopo l'allineamento delle impronte. Il controllo del registro installato ha continuato a passare. Il collaudo ha osservato zero chiamate di avvio. [Riscontro del client](BKL051-R4-Generazioni-Miste-20261212.json).

### Verifica fotometrica in due visite indipendenti di 47 Tuc

I test sui riferimenti astrometrici esclusi dal fit passano sui 16 abbinamenti posa-chip. Per le 90 sorgenti comuni ai due campioni che passano il controllo di affollamento, lo scarto mediano assoluto dai riferimenti brevi scende dal 3,62% allo 0,70% e dal 3,00% allo 0,80% includendo DQ256. Per entrambe le visite zero delle 90 sorgenti superano il 5% includendo DQ256. Solo due sorgenti già vagliate nel campione originale superano tutti i criteri nei tre gruppi. La validazione nativa e il controllo del trabocco orizzontale restano aperti. [Riscontro delle visite](BKL046-47Tuc-Visite-Indipendenti-20261212.json).

### Transizione R4 con blocco atomico in replica

Il collaudo ha usato NTFS e chiavi temporanee HKCU e ha verificato 16 casi di arresto e ripristino. Nei due casi di arresto durante la preparazione del blocco, la vecchia generazione resta utilizzabile e il riavvio del tentativo completa la transizione. Restano aperte la qualifica dell'installazione in produzione e la verifica della durata in caso di perdita di alimentazione. [Riscontro di replica](BKL046-R4-Transizione-Atomica-Replica-20261212.json).

### Revisione della replica R4 e profilo isolato di 47 Tuc

ARB e RQ hanno riprodotto il collaudo integrato usando copie dei dati diverse. Dopo l'uscita 0 del padre originale, il guardian di replica ha rilasciato la prenotazione. Una prova aggiuntiva ha verificato il rifiuto esplicito di RELEASE dopo l'uscita 44. Lo script con profilo isolato ha calcolato e consegnato 174 misure nella replica PJSR, fermando la consegna in caso di profilo alterato durante la lettura. Restano aperte la configurazione operativa e la prova con PixInsight reale. [Revisioni in replica](BKL046-47Tuc-Replica-Integrata-Revisioni-20261212.json) e [riscontro del profilo](BKL046-47Tuc-Avvio-PJSR-Profilo-Isolato-Riscontro-20261212.json).

### Segnale laterale lungo le scie DQ256 di 47 Tuc

Nella visita 11880 il contrasto laterale risulta positivo in entrambe le pose per cinque sorgenti per lato. Le visite successive offrono meno supporto e nessuna sorgente di 11880 ha una misura ripetuta sullo stesso lato in 12730. Il confronto non consente di attribuire il segnale al trabocco laterale. [Confronto fra visite](BKL046-47Tuc-Segnale-Laterale-Confronto-Visite-20261212.json).

### Perimetro dell'attestazione BKL-051 F06

La policy pubblica attestata sulla PR 659 riguarda la prova API precedente e contiene le chiavi pubbliche di ARB e RQ per quello scopo. Il controllo F06 richiede le assegnazioni di ARB, RQ, Owner e supervisore e un'attestazione dell'Owner relativa a F06. [Riscontro di perimetro](BKL051-F06-Perimetro-Attestazioni-PR659-20261212.json).

### Riallineamento completo dei pacchetti BKL-051 alla candidata R4

Il verificatore del launcher ha accettato tre pacchetti ricostruiti in replica dai pin
Python fino ai descrittori e alle ricevute, mantenendo le impronte dei piani scientifici.
Ha respinto 41 sostituzioni di componenti e le tre coppie di ricevute storiche usate
con i nuovi descrittori. Due descrittori storici richiedono la versione precedente
dell'adattatore, recuperata dal fascicolo per verificare i rispettivi archivi.
Il terzo è coerente con l'adattatore installato.

Le chiavi effimere del collaudo non conferiscono approvazione operativa.
Restano da emettere le ricevute operative ARB e RQ per i nuovi descrittori.
Il collaudo ha osservato zero chiamate di avvio e zero richieste di ammissione.
[Riscontro riepilogativo e impronte degli archivi](BKL051-R4-Riallineamento-Pacchetto-Completo-20261212-Sintesi.json).

### Revisioni indipendenti dei collaudi R4 su DSG-Shared

Per 47 Tuc, ARB e RQ hanno riprodotto il rilascio dopo la verifica delle copie H: e K:,
la trattenuta in caso di conflitto sulla seconda copia e il rifiuto esplicito di
`RELEASE` dopo l'uscita 44. La verifica delle copie è applicata dal client.
Il runtime numerico era emulato.

Per BKL-051, entrambi i revisori hanno riprodotto i tre controlli del launcher fino a
`root.check()`. Sulla baseline `fd6`, il bootstrap Python effettivo ha verificato
i byte dei 33 file modulo originari e ha eseguito una callback diagnostica.
Gli altri due descrittori condividono la stessa invocazione e le stesse impronte
Python. `run_parent` non è stato invocato.

Le approvazioni riguardano la replica. Restano aperte la qualifica del registro e
della catena di produzione, l'ammissione R4 per la candidata e le rispettive prove
scientifiche. [Sintesi e impronte delle evidenze](BKL046-BKL051-R4-Revisioni-Collaudi-Replica-20261212.json).

### Covarianza direzionale delle coppie storiche di bias e flat QHY695A

Il ricalcolo ha confrontato cinque coppie bias di ottobre e 25 coppie flat di
marzo, cinque per filtro. Nella regione centrale, al primo pixel di distanza,
la mediana della covarianza normalizzata lungo le righe vale -0.03075
nei bias e +0.00407 nei flat. Il segno è coerente con tutte le
coppie di ciascuna serie e si conserva a pieno fotogramma. Lungo le colonne
le mediane centrali sono vicine a zero.

Le due serie provengono da sessioni diverse. L'evidenza descrive il rumore
spaziale storico e lascia aperta la validazione del guadagno e del protocollo
di acquisizione F06. [Riscontro con lag, regioni, filtri e impronte](BKL051-QHY695A-Covarianza-Direzionale-20261212.json).

### F06 · Prova di scrittura su K: fisico e roster rivisto

Il collaudo ha generato, sincronizzato e riletto 288 file sintetici su K:.
Anche la copia di destinazione si trova su K: fisico. I 288 SHA-256 coincidono,
le aperture in creazione esclusiva respingono i duplicati e le directory
temporanee sono state rimosse. O: non ospita i dati del collaudo.

ARB e RQ hanno riprodotto il confronto tra i roster e ricalcolato i digest.
I 288 nomi nominali mantengono lo stesso ordine. Il roster rivisto modifica
12 etichette di durata e 2 di pausa su 13 pose supplementari della sessione 1.
Il test di scrittura copre l'ingombro a dimensione costante. Il controllo dei
tempi e dei veri XISF rimane legato al roster rivisto e alla prova fisica.

O: ospita le evidenze grafiche previste dal launcher. Al controllo il volume
supera il massimo dichiarato per i soli due pacchetti grafici. La misura
esclude il costo dei manifest, dei log e degli altri temporanei.
[Revisioni e impronte delle evidenze](BKL051-F06-Scrittura-K-Roster-Revisioni-20261212.json).

### Custodia e ripresa del testimone Windows BKL-051

ARB e RQ hanno riprodotto i collaudi della candidata R4 a due operazioni.
I tre pacchetti conservano le impronte del piano scientifico. Il padre Python
originale respinge cinque messaggi di consegna invalidi prima della conferma.
In replica, un padre di prova accetta la custodia tramite le funzioni del launcher
e riprende un processo testimone Windows creato sospeso. Dopo entrambe le uscite
con codice zero, la ricevuta lega richiesta, stato della ripresa e rilascio
alla stessa prenotazione e registra due processi nel job e zero ancora attivi.

Il collaudo usa un registro isolato, un padre di prova e un eseguibile testimone.
Restano aperte la qualifica del launcher scientifico tramite SCM, l'ammissione
R4 canonica e la validazione scientifica.
[Sintesi, perimetro e impronte delle evidenze](BKL051-R4-Candidata-Due-Operazioni-Sintesi-Custodia-Ripresa-20261212.json).

### Residui appaiati nelle visite indipendenti di 47 Tuc

ARB e RQ hanno riprodotto il confronto delle 90 sorgenti selezionate con
annuli comuni nelle visite 12385 e 12730. Le mediane per sorgente sono entro
il 5% in entrambe le visite per 47 sorgenti con wings e 90 con fixed DQ256
o trail. Richiedendo che ogni residuo sia entro la soglia, i conteggi sono
3 e 89. Fixed DQ256 e trail coincidono sul campione. I due sforamenti
comuni appartengono alla stessa sorgente nella visita 12730. Il confronto
usa misure archiviate e conserva la natura descrittiva della soglia.

### BKL-051 e configurazioni R4 miste

Due istanze del verificatore di autorità nello stesso processo hanno
accettato le rispettive configurazioni coerenti, respinto tutti i 30
stati misti dei cinque file e respinto gli scambi di descrittore. ARB e
RQ hanno ripetuto il collaudo con chiavi effimere. La prova copre il
verificatore, mentre la concorrenza dei launcher protetti, SCM e
l'ammissione canonica restano da qualificare.
[Rapporto riepilogativo e impronte](BKL046-BKL051-47Tuc-Residui-e-Generazioni-R4-20261212.json).

### CFA e Drizzle con supporto comune

Il confronto analitico con kernel Square e senza rumore copre 1.920 casi.
Nei 1.536 casi con una fase mancante il supporto comune rosso e blu copre
128 posizioni su 256. Con larghezze uguali il bias relativo sul supporto
comune è nullo. Con sigma di 0,55 e 0,66 pixel il massimo assoluto è 0,0581
mag, rispetto a 0,3304 mag su supporti indipendenti e 0,0000345 mag con tutte
le fasi. La quota di flusso trattenuta sul supporto comune varia con il
profilo e il centraggio. ARB e RQ hanno riletto 1.536 FITS sintetici e
verificato tutti i 221.184 pixel. Restano da qualificare la lettura e
il risultato di Drizzle in PixInsight.

### MARS e riproduzione mirata sui FITS di 47 Tuc

Il collaudo MARS in replica copre il binding della sola orientazione ZTF.
Ha verificato 32 configurazioni, respinto 62 associazioni non valide e
rifiutato un'impronta del comando alterata. Il comando è stato costruito
per la verifica. Restano da qualificare SCM e l'ammissione R4 canonica.

Per 47 Tuc, la rilettura di quattro FITS e il replay di 12 righe
confermano i due sforamenti relativi alla prima posa breve per la stessa
sorgente. Con la seconda posa breve entrambi rientrano nella soglia
descrittiva. La causa della differenza resta da verificare.
[Riscontri revisionati e impronte](BKL046-CFA-MARS-47Tuc-Verifiche-20261212.json).

### BKL-051 e rumore nelle somme d'apertura QHY695A

ARB e RQ hanno riprodotto il rapporto fra varianza delle somme di otto
pixel e varianza attesa con pixel indipendenti. Al centro del sensore,
le mediane orizzontale e verticale sono 0,7701 e 1,0016 per cinque coppie
bias. Per 25 coppie flat su cinque filtri sono 1,0007 e 0,9991.
Le due acquisizioni risalgono a sessioni diverse.

Nello stesso campione bias, i sette lag spiegano la riduzione orizzontale
al centro. Escludendo ogni volta una coppia intera, l'errore assoluto mediano
orizzontale scende da 0,1763 con il solo primo lag a 0,00294 con sette.
Il vantaggio non è uniforme in verticale. Sul frame intero l'errore massimo
orizzontale dei sette lag arriva a 0,1971. I cinque confronti riusano
quattro coppie della stessa sessione. Restano da verificare la
ripetibilità fra sessioni, il gain e l'applicabilità ai dati scientifici.
[Riscontri revisionati e impronte](BKL051-QHY695A-Rumore-Aperture-e-Predizione-20261212.json).

### BKL-051 e anomalia di riga QHY695A

ARB e RQ hanno ricalcolato le 45 differenze dei dieci bias da entrambe
le copie fisiche. Le nove differenze che includono la prima esposizione
hanno un rapporto di varianza orizzontale tra 0,937 e 0,998 nelle righe
0–539 dell'array. Nelle altre 36 il rapporto è tra 0,756 e 0,764.
Sottrarre la mediana per riga attenua lo scarto. Le differenze riusano
le stesse esposizioni. La causa fisica e la ripetibilità restano aperte.

Per il pilota Eagle è stata verificata in replica la diagnostica sui
due dark del livello più breve. Il controllo usa l'impronta dello ZIP
dell'importatore e l'impronta attestata della camera. La prova sintetica
ha rilevato la struttura di riga introdotta e respinto uno ZIP difforme,
una camera diversa e un FITS alterato. Il primo lotto Eagle reale deve
ancora essere verificato. Il controllo lascia intatti gli originali.
[Riscontri revisionati e impronte](BKL051-QHY695A-Anomalia-Righe-e-Diagnostica-Eagle-20261212.json).

### CFA Square, mappe di riferimento ed export previsti

ARB e RQ hanno riprodotto le mappe RGB e dei pesi di 1.920 casi da
1.536 FITS sintetici. Il riferimento usa griglie 16 × 16 e pesi espressi
come aree di sovrapposizione in pixel nativi quadrati. Gli scarti del
ricalcolo del bias rosso/blu sono entro 6,87 × 10⁻¹⁶ mag. La verifica
indipendente della fotometria del verde resta aperta.

Il comparatore ha verificato 20 casi FITS sintetici e sei controlli
negativi. Distingue la riscalatura uniforme dei pesi dal confronto
assoluto. Il piano proposto associa ai 1.920 casi 3.840 nomi univoci di
export e ripartisce i casi in sei segmenti disgiunti da 320.
Il lotto preliminare da 20 copre i quattro schemi Bayer e i cinque
stati di fase. Firma del piano, ammissione R4, verso delle coordinate
e provenienza degli export di PixInsight restano da qualificare.
[Riscontri revisionati e impronte](BKL046-CFA-Square-Mappe-Confronto-e-Roster-20261212.json).

### CFA Square, preparazione del controllo geometrico

ARB e RQ hanno verificato 1.536 coppie CFA/RGB con i relativi XDRZ.
Nella replica dei casi 400 e 1633 sono stati riletti 21 file e 14
riferimenti assoluti. Le 576 ipotesi geometriche coprono i versi delle
traslazioni, gli orientamenti, due dimensioni del drop e i ritagli
dichiarati. Nel modello l'ipotesi 536 riproduce le mappe canoniche.

Il lettore FITS grezzo V2 verifica i parametri di scala prima di
leggere i pixel, disattiva la riscalatura automatica e applica il
ritaglio candidato in memoria. In replica, la verifica della
provenienza ha riletto 40 file del lotto preliminare e 3.840 del
lotto completo. Il controllo dei tentativi incompleti conserva
file parziali e finestre da ispezionare.

Restano da verificare la convenzione geometrica e gli export reali
di PixInsight, con osservazioni del processo originale provenienti
dal supervisore protetto e ammissione R4.
[Riscontri revisionati e impronte](BKL046-CFA-Square-Preparazione-Controllo-Geometria-20261212.json).

### CFA Square, proposta R2 e verifica sul processo originale

La proposta R2 stabilisce due casi diagnostici e quattro export grezzi.
L'ingresso PJSR conserva la forma delle immagini e la scala dei pesi.
Il programma rimane inattivo al caricamento. Il chiamante protetto
deve verificare il piano e l'identità della cartella prima dell'invocazione.

Nella replica su DSG-Shared, tre processi Python sono stati osservati
sull'handle originale. Il caso nominale ha riconosciuto l'ipotesi
geometrica 536 sui FITS sintetici sotto custodia. L'uscita a 17
e i contenuti scambiati hanno fermato il confronto. Il lettore NTFS
ristretto ha letto gli export e ha ricevuto Win32 5 tentando
di aggiungere un file. I ruoli della replica sono sintetici.

ARB e RQ hanno approvato la proposta e le prove offline. Prima
di una prova PixInsight servono il chiamante e i ruoli di produzione
qualificati, le revisioni operative sul piano definitivo e R4.
[Riscontri revisionati e impronte](BKL046-CFA-Square-Soggetto-R2-e-Catena-Host-20261212.json).

### Trasferimento della PSF WFC3 per visita

L'audit retrospettivo confronta il residuo spaziale `pixelL2` e l'errore integrato assoluto `absIntegrated` rispetto al riferimento circolare. Le 44 esposizioni archiviate coprono sei celle valutabili sul chip 1 e tre celle senza supporto sufficiente sul chip 2. In quattro celle almeno una variante migliora entrambe le mediane. Il miglioramento congiunto vale in tutte le visite per GD153/F438W, GD153/F814W e GRW70/F438W. In F606W, entrambe le stelle mostrano un compromesso fra i due errori e nessuna variante migliora entrambe le mediane. Il risultato riguarda i dati già misurati. La scelta operativa del modello e la verifica su nuovi dati restano aperte.

Ricalcolando le mediane dopo ciascuna delle 16 omissioni ammissibili per GD153, F438W cambia l'insieme dei candidati sulle mediane in un caso. In F814W, due omissioni eliminano tutti i candidati che miglioravano entrambe le metriche in ogni visita. F606W resta invariato nelle quattro omissioni verificabili. Ogni visita GRW70 contiene una sola esposizione nel campione valutabile, quindi la sensibilità a un'omissione che preservi tutte le visite resta aperta.

[Trasferimento per visita](BKL046-WFC3-PSF-Trasferimento-Congiunto-Per-Visita-20261212.json) · [Sensibilità alla singola esposizione](BKL046-WFC3-PSF-Sensibilita-Esposizioni-20261212.json)

### BKL-051 e unicità dei piani pixel del pilota Eagle

Il collaudo con FITS sintetici a pieno formato ha riprodotto il riuso dello stesso piano pixel in due file con impronte SHA-256 diverse. Dopo la rilettura di entrambe le copie archiviate, il nuovo controllo accetta il lotto con 24 piani UInt16 distinti e respinge quello con piani identici. Eseguire il controllo prima di usare le raccomandazioni del pilota, con l'impronta attestata della camera e quella dello ZIP custodito. Il primo lotto Eagle reale e la verifica della sua provenienza restano aperti.

[Riscontro del collaudo](BKL051-QHY695A-Piani-Pixel-Pilota-20261212.json)

### BKL-051 e calcolo delle durate dopo la verifica dei pixel

Il nuovo comando calcola le durate comuni del pilota dopo aver riletto e ricalcolato entrambe le copie custodite e aver verificato l'unicità dei piani UInt16. Il calcolo usa lo stesso ZIP verificato e lega la proposta a manifesto, piano e impronta della camera. Nel collaudo ARB e RQ, 24 piani sintetici distinti hanno prodotto 12 durate proposte. Il lotto con due piani identici è stato respinto prima di calcolare le durate e di creare il risultato. L'uso sul primo lotto reale Eagle resta da verificare.

[Riscontro del collaudo](BKL051-QHY695A-Durate-Pilota-Controllo-Vincolante-20261212.json)

### BKL-046 e revoca dello scrittore CFA su replica NTFS

La replica ha verificato che gli handle di scrittura già aperti impediscono la custodia esclusiva anche dopo la revoca dei permessi. Dopo la chiusura degli handle, la lettura era disponibile e la creazione risultava respinta per i due ruoli provati. Il riscontro ARB e RQ riguarda una replica temporanea. La qualifica dei ruoli operativi e la prova nativa della geometria restano aperte.

[Riscontro della replica NTFS](BKL046-CFA-Square-Custodia-Revoca-Scrittore-Replica-20261212.json)

### Forma e flusso su M20 e Orione con ZTF

Il confronto usa le ricette e le partizioni archiviate, con P90 del residuo di forma e degli errori relativi di flusso ai raggi 3 e 7 pixel. Due partizioni M20 restano fuori per insufficienza di riferimenti. In nessuna delle sei partizioni valutabili, due M20 e quattro Orione, una ricetta migliora tutti e tre gli indicatori rispetto al riferimento senza convoluzione. La ricetta stimata dai momenti migliora la forma, mentre il P90 dell'errore di flusso a raggio 3 aumenta in ciascuna partizione. Le dimensioni degli aumenti differiscono fra le partizioni. L'analisi usa scale stimate separatamente per raggio e riguarda i dati già misurati. Il flusso assoluto, la significatività e la prova nativa restano da verificare.

[Riscontro del confronto, revisionato da ARB e RQ](BKL046-ZTF-Forma-Flusso-M20-Orion-20261212.json)

### Verifica offline dei FITS del piano MARS/ZTF

I FITS codificati di M20 e Orione corrispondono alle impronte e alle dimensioni fissate nel piano. Astropy restituisce tutti e cinque i valori di controllo alle coordinate dirette per ciascun campo. Le tre riflessioni non riproducono quei valori. Lo spostamento di mezzo pixel su entrambi gli assi produce uno scarto fra 0,715578″ e 0,716205″ nei dieci punti congelati, rispetto a un limite operativo massimo di 0,05″. La prova in PixInsight resta necessaria per verificare la convenzione effettiva.

Il verificatore del launcher ha selezionato orientamento diretto e offset zero su entrambi i campi con le coordinate calcolate offline. Ha respinto due interpretazioni compatibili, due interpretazioni fuori tolleranza e un PID diverso da quello della fixture. La prova ha usato una prenotazione e un PID simulati.

[Riscontro FITS e WCS](BKL046-MARS-ZTF-Verifica-Ingressi-WCS-20261212.json) · [Replica del verificatore](BKL046-MARS-ZTF-Verificatore-Orientamento-Replica-FITS-20261212.json)

### BKL-051 e cronologia del pilota Eagle

Il controllo usa entrambe le letture di DATE-OBS, come inizio o come fine posa. Nella replica, 24 pose separate restano compatibili con entrambe le letture. Conservando i 24 piani UInt16 distinti e ripetendo il timestamp, il controllo individua 276 coppie sovrapposte in entrambe le letture. Il risultato riguarda i FITS sintetici. La convenzione del timestamp e l'orologio di Eagle restano da verificare sulle pose reali.

Il nuovo comando applica il controllo prima di calcolare le durate. La replica con pose separate ha prodotto 12 durate proposte. Il lotto incompatibile con entrambe le letture è stato respinto prima di caricare il calcolatore o creare il rapporto. Gli altri rilievi cronologici restano visibili nel rapporto.

[Diagnostica cronologica](BKL051-QHY695A-Cronologia-Pilota-Eagle-20261212.json) · [Calcolo delle durate con verifica cronologica](BKL051-QHY695A-Durate-Pilota-Cronologia-Vincolante-20261212.json)

### Supporto dell’atlante MARS S08 sui FITS ZTF del piano

Metadati TAN di 363 riquadri confrontati con le WCS delle due immagini del piano. In tutte e cinque le bande, Orione mostra supporto geometrico in 4.225 punti campionati su 4.225. Nel FITS etichettato M20 nessun punto campionato ricade nei riquadri. I cinque punti di controllo per immagine danno lo stesso esito. Il risultato definisce il contrasto atteso sui punti verificati. La copertura continua, il contenuto delle tessere e la risposta nativa di PixInsight restano da accertare.

[Riscontro S08 e ZTF, revisionato da ARB e RQ](BKL046-MARS-ZTF-Supporto-Atlante-S08-20261213.json)

### Geometria continua dell’atlante MARS S08 sui FITS ZTF

Gli header originali dei FITS dichiarano la proiezione TPV. Un limite conservativo dei polinomi di distorsione racchiude l'intera impronta di ogni immagine in una calotta sferica. Per Orione la calotta è interamente contenuta in due tessere per ciascuna delle cinque bande. Per il FITS etichettato M20 la separazione minima garantita rispetto alle tessere è superiore a 3,61°. Il risultato geometrico usa i metadati dell'atlante. La validità dei pixel delle tessere e la risposta di PixInsight restano da accertare in una prova ammessa.

[Riscontro geometrico](BKL046-MARS-ZTF-Supporto-Continuo-Atlante-S08-20261213.json) · [Convenzione FITS TPV](https://fits.gsfc.nasa.gov/registry/tpvwcs/tpv.html)

### Modello locale con conteggi e percentuali equivalenti

Il test usa 18 casi sintetici congelati, tre seed per caso e due rappresentazioni esatte degli stessi dati. Il modello ha prodotto 54 risposte nel formato atteso per rappresentazione. Le decisioni corrette sono 28 su 54 con i conteggi e 29 su 54 con le percentuali. Le decisioni differiscono in 7 dei 54 confronti appaiati. Non si sono osservati falsi ACCEPT nel campione. In entrambe le rappresentazioni, tutti i nove tentativi con valori sopra soglia sono stati respinti e quelli con soli dati mancanti hanno restituito REJECT anziché ABSTAIN. Il test usa un ordine fisso. I risultati riguardano il modello e i casi esaminati.

La replica ha invertito l'ordine delle due rappresentazioni in una seconda sessione, usando un seme già osservato per ciascun caso. Nessuna delle 36 decisioni è cambiata rispetto alla stessa rappresentazione, allo stesso prompt e allo stesso seme della prima esecuzione. Il confronto riguarda un solo seme per caso; ordine e sessione sono cambiati insieme.

[Riscontro del modello locale](BKL046-IA-Regole-Conteggi-Percentuali-20261213.json) · [Replica a ordine inverso](BKL046-IA-Regole-Conteggi-Percentuali-Ordine-Inverso-20261213.json)

### Verifica delle evidenze sui due replay del modello locale

Il verificatore storico ha ricalcolato il verdetto consultivo dalle misure dei 18 casi sintetici. Ha riprodotto il risultato atteso su tutte le 108 proposte della prima sessione e sulle 36 della replica. Le proposte del modello differiscono dal verdetto in 51 e 17 casi rispettivamente. In 18 e 6 risposte il modello aveva scelto REJECT, mentre la misura mancante richiedeva ABSTAIN. Il collaudo ha anche respinto un'impronta di evidenza alterata e una risposta legata a un seed diverso. Nessuna azione è stata autorizzata. La prova riusa casi noti e riguarda il comportamento consultivo su misure fissate. L'integrazione con le evidenze operative e le prove native restano aperte.

[Riscontro del replay della guardia](BKL046-IA-Guardia-Conteggi-Percentuali-20261213.json)

### ACS F606W con una stella esclusa alla volta

La scelta della variante e il punto zero usano solo le altre stelle. Nel campione NGC 288, il P90 dei residui sulla stella esclusa peggiora da 8,41 a 8,55 a raggio 6 e da 6,64 a 6,84 a raggio 20, in unità 100 × log(rapporto). Mantenendo le stesse 37 stelle per entrambi i raggi, a raggio 6 passa da 7,23 a 7,44. Lo spostamento fisso di −30 Å riduce invece il P90 a 6,33 a raggio 20 sul campione già misurato. Il confronto riguarda un solo campo e riusa le misure nei diversi insiemi di addestramento. La correzione di passabanda e la calibrazione assoluta restano da qualificare.

[Riscontro a stella esclusa](BKL046-NGC288-F606W-Passabanda-Stella-Esclusa-20261213.json)

### Verifica dello spostamento fisso su GO 9433 A8

Sul campo 30 Doradus, applicando lo spostamento fisso di −30 Å a due stelle con spettro Gaia XP, il contrasto assoluto passa da 8,082 a 7,995 con interpolazione lineare e a 7,993 con PCHIP, in unità 100 × log(rapporto). La terza sorgente è priva di flusso GSPC e manca nella risposta XP. Le due stelle utili sono su CCD diversi nella stessa esposizione. La correzione CTE indipendente, le incertezze fra CCD e la covarianza spettrale restano da valutare. Il confronto non qualifica una correzione di passabanda.

[Metadati degli spettri Gaia XP campionati](https://dc.zah.uni-heidelberg.de/tableinfo/gdr3spec.spectra) · [Riscontro del confronto](BKL046-GO9433-A8-F606W-Trasferimento-XP-20261213.json)

### Verifica F606W separata per CCD su GO 9433 A8

Nella stessa posa FLC, 219 nuove sorgenti superano i controlli dell’apertura a 5 pixel e hanno uno spettro Gaia XP utilizzabile. Sul CCD 1 (142 stelle) lo spostamento fisso di −30 Å aumenta il P90 assoluto da 12,141 a 12,159 con interpolazione lineare e a 12,171 con PCHIP. Sul CCD 2 (77 stelle) il P90 si riduce da 5,400 a 5,390 e 5,370 rispettivamente. Le cifre usano 100 × log(rapporto) e il punto zero mediano per ogni CCD e variante. La dispersione mediana mostra le stesse direzioni. L'effetto cambia segno fra CCD e resta piccolo sul P90. Un'unica esposizione e le incertezze non propagate lasciano aperta la qualifica della correzione.

[Metadati degli spettri Gaia XP campionati](https://dc.zah.uni-heidelberg.de/tableinfo/gdr3spec.spectra) · [Riscontro del confronto](BKL046-GO9433-A8-F606W-Passabanda-Per-CCD-20261213.json)

### Verifica delle due pose GO 9018 da cinque secondi

La registrazione assoluta a Gaia ha trovato da 3 a 5 associazioni iniziali per posa e CCD, contro le 24 richieste. Quella relativa dai picchi ha trovato 5 e 8 associazioni reciproche contro le 40 richieste dal codice prima dell'affinamento. La prova FFT sui tasselli ha trovato 5 tasselli di verifica affidabili sul CCD 1, con minimo 6. Sul CCD 2, nessuno dei 7 tasselli affidabili conferma la traslazione stimata entro un pixel.

Nei cataloghi HLA troncati la visita 02 contiene 1 riga con flag stellare 0 su 4 righe restituite. La visita 12 ne contiene 2 su 14. Nessuna corrispondenza reciproca fra le righe con flag 0 cade entro 0,3 secondi d'arco. Il catalogo è un controllo separato sulla scarsità di riferimenti. Le prove lasciano aperto il trasferimento fotometrico F606W dalle pose GO 9018 alla posa A8.

[Riscontro e impronte degli archivi](BKL046-GO9018-Controllo-Repliche-Cinque-Secondi-20261213.json)

### Trasferimento F606W da 1 a 10 secondi e sensibilità al flag 4096

Sui tre FLT della stessa coorte iniziale, la maschera DQ d'archivio lascia **zero coppie qualificate** fra la posa A8 da un secondo e ciascuna posa da dieci secondi. Il flag 4096 è presente nel nucleo dei picchi respinti con un candidato unico. STScI documenta che il flag di AstroDrizzle per raggi cosmici e artefatti viene propagato ai FITS calibrati.

Nella prova separata, neutralizzando solo il bit 4096 in memoria nelle due pose da dieci secondi, si misurano 123 e 89 coppie, con **60 sorgenti comuni**. Sulle 60 sorgenti, le mediane dei rapporti normalizzati delle visite 01/A8 e 95/A8 sono 1,00894 e 1,01065. Fra le due pose da dieci secondi la mediana è 0,99858. Tutte le aperture recuperate nelle due pose lunghe contengono pixel originariamente marcati 4096. Il confronto misura la sensibilità al flag e lascia aperta la validazione della fotometria sui pixel marcati e del trasferimento di flusso.

[Definizioni DQ di STScI](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions) · [Riscontro e impronte degli archivi](BKL046-GO9433-F606W-Trasferimento-DQ-Rendiconto-20261213.json)

### Capacità di acquisizione F06 dopo la compressione NTFS

Il piano QHY695A riserva 2.996.000.000 byte per le due sessioni e il pilota. La rilettura misura 3.461.373.952 byte liberi su O:, un margine di circa 0,43 GiB sul piano. H: e K: fisici hanno spazio per entrambe le sessioni. La verifica riguarda la capacità e non avvia acquisizioni.

[Riscontro di capacità](BKL051-QHY695A-Capacita-Dopo-Compressione-20261213.json)

### Verifica delle ali F606W su soli pixel con DQ zero

Sulle 60 sorgenti preselezionate, una griglia angolare comune e la maschera DQ integrale rendono misurabili le ali in tutte e tre le esposizioni per 8 sorgenti. Il rapporto segnale-rumore condizionale esclude 51 sorgenti e una ulteriore sorgente ha supporto comune insufficiente. I rapporti individuali sono conservati. La soglia di almeno 10 sorgenti per calcolare i quantili compare nel codice archiviato e manca nel JSON del protocollo.

Il controllo esclude il nucleo e rifiuta ogni campione con un pixel contribuente marcato. La selezione proviene dal confronto diagnostico precedente. PSF, incertezze correlate e trasferimento del flusso totale restano da qualificare.

[Fotometria ACS di STScI](https://hst-docs.stsci.edu/acsdhb/chapter-5-acs-data-analysis/5-1-photometry) · [Riscontro e impronte degli ingressi](BKL046-GO9433-F606W-Trasferimento-Ali-DQIntegro-20261213.json)

### Varianza delle somme di pixel nei bias e nei flat storici QHY695A

Su blocchi 32×32 a pieno campo, il rapporto tra varianza misurata e riferimento a pixel indipendenti varia da 0,98 a 1,05 nelle 25 coppie di flat per la prima origine della griglia. Nelle cinque coppie di bias lo stesso rapporto va da 0,80 a 28,65; l'origine spostata conferma l'eccezione (23,95). Le medie delle righe di blocchi spiegano il 97,7% e il 97,4% della dispersione di quella coppia nelle due griglie. Le coordinate della zona centrale nel riscontro sono relative al ritaglio. Per convertirle in coordinate del sensore occorre aggiungere 688 pixel in x e 540 in y. I risultati provengono da acquisizioni storiche distinte, senza dark appaiati. Non attribuiscono una causa al profilo spaziale e non qualificano gain o rumore di lettura.

[Riscontro e impronte degli ingressi](BKL051-QHY695A-Varianza-Blocchi-Rendiconto-20261213.json)

### Verifica per scatto del profilo per riga nei bias QHY695A

Nella coppia storica con la maggiore varianza a pieno campo, il primo scatto conservato si discosta dal profilo mediano degli altri otto di 3,88 ADU RMS, rispetto a 0,78 ADU del secondo. Spostando la griglia di 16 pixel si ottengono 3,47 e 0,77 ADU. Il confronto concorda con il segnale già individuato nelle coppie incrociate. Misura il profilo dei blocchi di righe dopo la centratura, con lo stesso riferimento per i due scatti.

L'ordine dei file identifica il primo scatto del gruppo archiviato. Stato termico, avvio, reset e causa del profilo restano indeterminati. Nessun fotogramma è stato escluso dai rapporti storici.

[Riscontro e impronte degli ingressi](BKL051-QHY695A-Bias-Profilo-Riga-Scatti-20261213.json)

### Scala geometrica MARS S08 e supporto DQ dell'ingresso ZTF

Sul ritaglio Orion, dalle dimensioni dichiarate nelle dieci tessere e dalla loro WCS risulta un passo geometrico stimato di 88,73–90,32 secondi d'arco per la griglia ridotta, pari a circa 35 intervalli attraverso il campo proiettato. La stima usa i metadati e non misura la risoluzione della correzione in PixInsight.

Il DQ originale coincide pixel per pixel con gli zeri positivi codificati. Orion ha il 93,15% di pixel validi, ma da 34 a 40 finestre complete sono interamente marcate sulle quattro griglie da 87 o 90 pixel. Il controllo M20 ha il 92,42% di pixel validi e nessuna finestra completa interamente marcata. Il controllo M20 riguarda solo il FITS d'ingresso, già dimostrato esterno alla copertura dell'atlante. Nessun dato pixel dell'atlante è stato decodificato.

[Riscontro e impronte degli ingressi](BKL046-MARS-ZTF-S08-Scala-e-Supporto-DQ-20261213.json)

### Confronto spaziale ZTF, VPHAS+ e SHASSA sul centro catalografico di M20

Su una posa ZTF r, 10.415 di 16.641 campioni soddisfano insieme i criteri DQ ZTF e confidenza VPHAS+ r. A pixel nativo SHASSA, VPHAS+ r riduce l'errore del piano spaziale in sette partizioni su sette. Aggiungere SHASSA dopo VPHAS+ r migliora quattro partizioni e peggiora le altre tre. Le due griglie 2 × 2 non raggiungono il supporto necessario per valutare le partizioni. La prova riguarda una sola posa e il supporto comune, con zero chiusure scientifiche.

[Riscontro e impronte degli ingressi](BKL046-M20-ZTF-VPHAS-SHASSA-20261213.json)


### Sensibilità dei master bias QHY695A allo scatto 0

Il confronto su otto scatti di verifica esclusi dai rispettivi master usa la stessa sequenza storica. Nel primo quarto delle righe, la sostituzione dello scatto 1 con lo scatto 0 aumenta l’RMS di riga di +0,707 ADU con il master medio e +0,400 ADU con il master mediano, in mediana sugli otto scatti. L’aumento dell’RMS per pixel è rispettivamente +0,054 e +0,083 ADU. Il compromesso lascia aperta la selezione del master da usare sul pilota Eagle.

[Riscontro e impronte degli ingressi](BKL051-QHY695A-Bias-Influenza-Master-20261213.json)

### Ripetibilità del confronto al centro di M20 su due epoche ZTF

Le due esposizioni ZTF r da 30 s del 9 maggio e del 6 giugno 2025 usano lo stesso rivelatore e quadrante. I filtri congiunti delle due pose e di VPHAS+ r lasciano 9.897 punti sui 16.641 pianificati. Nelle sette partizioni valutabili a pixel SHASSA nativo, l'aggiunta di VPHAS+ r riduce l'RMSE in entrambe le date. La riduzione mediana è 74,6% a maggio e 75,1% a giugno. SHASSA aggiunto dopo VPHAS+ r migliora le stesse tre partizioni e peggiora le altre quattro. Alle due griglie 2 × 2 manca supporto per la valutazione.

I modelli sono stimati separatamente per ciascuna posa e confrontati sulle stesse partizioni. Restano aperti il trasferimento tra epoche, la verifica su rivelatori distinti e la calibrazione del fondo assoluto.

[Riscontro e impronte degli ingressi](BKL046-M20-ZTF-VPHAS-Due-Epoche-20261213.json)

### Ripetibilità del confronto M20 su due rivelatori ZTF

Le quattro pose ZTF r da 30 s dei CCD 3 e 11 condividono 8.914 punti con scienza finita, DQ zero e confidenza VPHAS+ r sufficiente. Nelle sei partizioni valutabili a pixel SHASSA nativo, l'aggiunta di VPHAS+ r riduce l'errore in ogni posa, con riduzioni mediane del 69,4–69,9%. Dopo VPHAS+ r, SHASSA migliora due partizioni in tutte e quattro le pose e ne peggiora due in tutte. Le due griglie 2 × 2 restano prive di partizioni valutabili.

Campo, date, CCD e quadrante cambiano insieme tra le due coppie. I modelli sono stimati separatamente. La verifica riguarda il supporto comune al centro di M20. Restano da qualificare il trasferimento dei coefficienti, la PSF, il fondo assoluto e il recupero dei pixel mascherati.

[Riscontro e impronte degli ingressi](BKL046-M20-ZTF-Due-Rivelatori-20261213.json)

### Trasferimento condizionato dei coefficienti morfologici su M20

Sulle stesse sei partizioni spaziali, il coefficiente VPHAS+ r stimato sulla posa sorgente migliora il piano spaziale di riferimento in tutti i 48 confronti tra CCD 3 e CCD 11. Nella posa di destinazione si ristima il solo piano usando le celle di addestramento. Con la scala MAGZP la riduzione mediana dell'RMSE è 69,9%. Rispetto al trasferimento grezzo, la scala riduce l'errore in 24 confronti su 24 da CCD 3 a CCD 11 e in zero su 24 nella direzione inversa. Aggiungere SHASSA con MAGZP riduce l'errore rispetto al solo VPHAS+ r in 20 confronti su 48.

Le otto direzioni riusano quattro pose e lo stesso terreno. Il test applica il flusso relativo da MAGZP come diagnostica, senza correzioni di colore o PSF. Restano da qualificare il trasferimento dell'intero modello, il fondo assoluto e il risultato su altri bersagli.

[Riscontro e impronte degli ingressi](BKL046-M20-ZTF-Trasferimento-20261213.json)

### Residui ACS/F606W e colore sintetico XP su GO9433/A8

La verifica su 219 stelle della stessa posa usa partizioni spaziali per ciascun CCD. Dopo posizione e magnitudine Gaia G, aggiungere un colore sintetico da due intervalli XP riduce l'RMSE in tre quadranti su quattro su entrambi i CCD. Le variazioni mediane sono −0,720 e −0,924 nelle unità 100 volte il logaritmo del rapporto HST/GSPC. In un quadrante di ciascun CCD l'errore aumenta, pur entro i range individuali di G e colore del training.

Il predittore e la previsione GSPC condividono l'informazione Gaia XP. Il confronto non qualifica una correzione della risposta, una verifica indipendente della calibrazione o il trasferimento ad altre esposizioni.

[Riscontro e impronte degli ingressi](BKL046-GO9433-A8-F606W-Colore-XP-20261213.json)

### Persistenza del contrasto locale nei dark M51 F06

Dai 20 dark originali del 16 settembre 2026 si sono derivati quattro gruppi da cinque. Per durata, la selezione richiede il superamento della soglia locale in tre dei primi quattro dark. Il quinto verifica il superamento indipendentemente dalla selezione. Tutte le durate confermano 89 coordinate a 100 ADU e 66 a 200 ADU. Alla posa più lunga e soglia 100 ADU ci sono 343 conferme su 394 candidate e 178 superamenti non previsti fra 521 osservati. Lo spostamento ciclico di 53 colonne non produce sovrapposizioni e resta un controllo di posizione.

La prova storica riguarda le condizioni di una giornata. Il seriale della camera e la ripetibilità in sessioni indipendenti restano da qualificare prima dell'uso di una mappa difetti o di una correzione.

[Riscontro e impronte degli ingressi](BKL051-F06-M51-Dark-Persistenza-Pixel-20261213.json)


### Confronto delle coordinate persistenti tra dark e bias QHY695A

I 20 dark di settembre e i 10 bias da 1 ms di ottobre dichiarano lo stesso identificativo e le stesse impostazioni di lettura. Su 89 coordinate del riferimento dark a 100 ADU, 4 restano persistenti nei bias. A 200 ADU, si ritrovano 2 coordinate su 66. Negli header mancano le schede di origine della sottofinestra, quindi il confronto usa le coordinate dell'array. Tipo di acquisizione, data e durata cambiano insieme. La verifica del seriale fisico e una seconda sessione con dark di pari durata restano necessarie.

[Riscontro e impronte degli ingressi](BKL051-F06-M51-Dark-Bias-Persistenza-20261213.json)

### Fotometria integrata di G191B2B F606W fra configurazioni ACS

La coppia 9661 riproduce il risultato sul raggio primario di 20 pixel. Il confronto aggiunge quattro pose sature da due programmi diversi, con gain 2 e apertura WFC1-1K, rispetto all'unico riferimento pulito con gain 4 e WFC1-2K. Conservando i valori DQ 256 sul supporto comune, tre pose su quattro rientrano nella soglia diagnostica del 2% sui tassi in elettroni/s e quattro su quattro dopo il rapporto PHOTFLAM. Tutte riusano lo stesso riferimento.

Il risultato riguarda il segnale registrato integrato nelle aperture. Gain, apertura, programma ed epoca variano insieme. L'incertezza ERR resta formale e il risultato non ricostruisce il singolo pixel saturo né qualifica una correzione fra configurazioni.

[Riscontro e impronte degli ingressi](BKL046-G191B2B-F606W-Confronto-Configurazioni-20261213.json)

### Rapporti ACS di G191B2B con lo spettro ottico Oke

Le due scelte dell’anello di fondo delle misure ACS esistenti sono state rilette con una previsione da osservazioni ottiche Oke distribuite da ESO. Per F606W/F660N la previsione Oke è più alta del 2,28–2,37% rispetto ai due CALSPEC. Conservando i valori registrati DQ 256, gli scarti ACS rispetto a Oke vanno da −1,37% a −1,35%. Escludendoli, vanno da −15,33% a −15,29%. F658N/F660N rimane entro +0,17% da Oke.

La scelta dello spettro cambia il segno del piccolo scarto osservato con DQ 256 conservato. L'esclusione conserva un deficit maggiore con entrambe le basi spettrali. Il controllo usa una singola stella e lascia aperta la scala assoluta. [Origine e avvertenze ESO](https://www.eso.org/sci/observing/tools/standards/spectra/okestandards_rev.html)

[Riscontro e impronte degli ingressi](BKL046-G191B2B-ESO-Oke-20261213.json)

### Sensibilità dei rapporti ACS di G191B2B alle versioni CALOBS

A banda intera CALOBS 019, ricalibrazione storica dei dati Oke, prevede F606W/F660N a 1,65466, contro 1,66370 di ESO Oke e 1,62000 dello spettro storico STIS. IUE CALOBS 018 è fuori dal dominio ottico. Conservando DQ 256, gli scarti ACS sono da −0,83% a −0,81% contro CALOBS 019 e da +1,29% a +1,32% contro lo STIS storico. Escludendo DQ 256, lo scarto va da −15,33% a −13,00% fra i cinque riferimenti ottici.

Escludere gli intervalli segnalati dallo STIS storico mantiene il 94,73% del peso F606W e agisce solo sulle previsioni sintetiche, senza confrontare bande ridotte con i rapporti ACS misurati. Le versioni storiche condividono osservazioni o elementi della calibrazione. La scala assoluta resta aperta. [Provenienza CALOBS](https://www.stsci.edu/hst/instrumentation/reference-data-for-calibration-and-tools/astronomical-catalogs/calobs)

[Riscontro e impronte degli ingressi](BKL046-G191B2B-CALOBS-20261213.json)

### Contrasto locale e durata nei dark storici M51 F06

Le coordinate sono selezionate sui primi 16 dark e verificate sui quattro rimanenti alle stesse durate. Per le 92 coordinate selezionate a 100 ADU, il modello con pendenza e intercetta riduce l'RMSE rispetto a un livello costante in 91 casi. L'RMSE mediano passa da 1.049,27 a 61,53 ADU. A 200 ADU migliora in tutte le 69 coordinate, con mediane da 1.698,14 a 78,30 ADU.

Le soglie generano campioni sovrapposti. La prova verifica il contrasto alle durate già usate per la stima, in una sola giornata. Tempo della sequenza e temperatura possono covariare con la durata. Restano aperte la prova in una sessione indipendente, la calibrazione della corrente fisica di buio e la mappa difetti.

[Riscontro e impronte degli ingressi](BKL051-F06-Dark-Contrasto-Durata-20261213.json)

### Previsione del contrasto nei dark M51 F06 a durata esclusa

Per ciascuna delle quattro durate storiche, la selezione delle coordinate e la stima usano solo i dark delle altre tre. Il quinto dark della durata esclusa misura l'errore per tutte le coordinate selezionate, anche sotto soglia. Con soglia a 100 ADU, il modello affine migliora sul costante in 109/109, 90/92, 92/93 e 87/92 coordinate, dalla durata più breve alla più lunga. A 200 ADU i conteggi sono 77/77, 69/69, 69/69 e 66/69.

Per la posa più lunga, 11,24528 s, alla soglia di 100 ADU l'errore assoluto mediano è 2.400,33 ADU per il costante, 223,31 per l'affine e 109,67 per la retta passante per l'origine. Per le due durate interne, lo stesso errore mediano con il modello affine è 38,27 e 43,54 ADU.

Le acquisizioni appartengono alla stessa sequenza. Durata, ordine e temperatura possono covariare e le coordinate variano tra esclusioni. Restano aperte la scelta di un modello operativo, la misura della corrente fisica di buio e la mappa difetti su acquisizioni indipendenti.

[Riscontro e impronte degli ingressi](BKL051-F06-Dark-Durata-Esclusa-20261213.json)

### Preparazione della replica indipendente dei dark QHY695A

ARB e RQ hanno approvato la preparazione offline di 32 dark in due sessioni. Per ogni sessione le quattro durate sono bilanciate per posizione e transizione entro i blocchi. Le otto tabelle congelano 670 righe di coordinate e coefficienti stimate dai dark storici prima di raccogliere i nuovi FITS.

Il verificatore sintetico distingue quattro trasformazioni FITS–XISF con confronto integrale di 5.944.320 campioni e respinge cinque casi invalidi. I 20 XISF storici riportano N.I.N.A. 3.2.0.9001. L'orientamento rimane da attestare con una coppia della stessa esposizione e con evidenza indipendente che la conversione rappresenti quella storica.

Il prossimo ingresso resta il primo FITS reale di Eagle, seguito dal pilota. Le prove documentate qui riguardano il piano e il verificatore offline.

[Riscontro, revisioni e impronte](BKL051-F06-Replica-Dark-Preparazione-20261213.json)

### Collaudo del calcolo F06 sui dark di replica

Il calcolo per singolo fotogramma usa le coordinate e i coefficienti congelati. La durata nominale seleziona la tabella e quella effettiva determina le previsioni con pendenza. ARB e RQ hanno riprodotto otto confronti sui quattro D5 storici, con quattro trasformazioni reversibili di orientamento e tre controlli negativi.

Nei 20 XISF storici, gain 15, offset 132, modalità Normale, binning 1×1, geometria e temperatura impostata a −10 °C coincidono con il piano del pilota. Il sorgente della build N.I.N.A. 3.2.0.9001 indica l'ordine atteso dei campioni per gli stessi dati. Restano da verificare la provenienza e l'identità della camera, l'origine delle coordinate e il testimone FITS–XISF sulla stessa esposizione.

[Riscontro offline e impronte](BKL051-F06-Replica-Dark-Misura-20261213.json)

### Lacune DQ di Orion alla scala di riferimento S08

Su tutte le origini intere possibili, Orion contiene 291.058 finestre senza pixel DQ validi da 87×87 e 287.293 da 90×90. Il massimo quadrato vuoto è 509×509. Nel controllo M20 è 34×34 e nessuna finestra è vuota alle due larghezze. Le finestre sono sovrapposte, le larghezze derivano dai metadati e M20 è fuori dalla copertura S08 verificata. I conteggi descrivono gli ingressi ZTF. La griglia nativa e la risposta MGC restano da verificare.

[Riscontro DQ, ingressi e revisioni](BKL046-MARS-ZTF-Lacune-DQ-Orion-20261213.json)

### Confronto dell'identificativo Eagle con gli header storici F06

Il collaudo su FITS sintetico e 20 header storici verificati su due copie distingue la corrispondenza storica dalla corrispondenza con un'impronta fornita separatamente. Il confronto non emette identificativi o impronte della camera. ARB e RQ hanno riprodotto tre esiti e tre rifiuti. L'autenticità della fonte esterna e il primo FITS reale Eagle restano da verificare.

[Riscontro del confronto d'identità e revisioni](BKL051-F06-Eagle-Identita-Storica-20261213.json)

### Ingresso DECam del pilota MGC di Orione

Il confronto WCS campionato non trasferisce al DECam la lacuna DQ del FITS ZTF. Il FITS DECam originale del pilota contiene 8.376.324 campioni finiti, tra cui 3.971.731 negativi prima della calibrazione. L'alternativa di taglio a zero resta da verificare sui risultati della prova nativa.

Il prodotto scientifico NOIRLab dell'esposizione 728257 è identico pixel per pixel all'ingresso del pilota sul CCD N5. Immagine, DQ e pesi coincidono nei 1.089 punti WCS controllati. Nella mappa con dithering sottrattivo tutti i 73.509 pesi decodificati negativi sono entro l'intervallo compatibile con zero. Dei pixel con DQ diversa da zero, 33.218 conservano segno positivo oltre il limite di quantizzazione del peso.

Le quattro verifiche hanno ricevuto ARB e RQ offline. Il pilota conserva l'ingresso congelato. L'impiego della maschera e la risposta MGC restano da verificare.

[Riscontro, revisioni e impronte](BKL046-MGC-DECam-Orion-Custodia-DQ-e-Pesi-20261213.json)

### Sensibilità delle mediane alla selezione DQ a Orione

Tre selezioni di pixel sono state confrontate su due larghezze e due origini. Tutti i modelli quadratici sono valutati sulle stesse mediane DQ=0 delle celle escluse dalla stima. A griglia fissa lo scarto massimo di RMSE tra le tre selezioni e DQ=0 è 0,144 unità numeriche. Spostare l'origine cambia anche la copertura e la partizione delle celle.

Il massimo scarto locale osservato è +163,63 unità numeriche FITS. La finestra da 128 pixel parte da x=1856, y=1088 sul CCD N5 e contiene 270 campioni DQ 3 (saturazione) e 366 DQ 4 (scie di carica). I cambiamenti dopo esclusione di un solo codice non sono additivi. Il FITS non dichiara BUNIT e le finestre estreme sono state selezionate a posteriori.

Entrambi i riscontri sono approvati offline da ARB e RQ. Il confronto riguarda la stessa immagine prima di SPFC e non misura il fondo fisico o la risposta MGC.

[Grafico della finestra estrema](BKL046-MGC-DECam-Orion-Finestra-DQ-Estrema-R2-20261213.png) · [Riscontro e revisioni](BKL046-MGC-DECam-Orion-Effetto-DQ-20261213.json)

### Riconciliazione delle revisioni storiche del rendiconto

La verifica delle 87 revisioni fino al commit 67227530 ha confermato 72 coppie coerenti di archivi H e K. Quindici revisioni consecutive avevano ereditato il riferimento all'archivio SCM R6 e al suo predecessore. L'archivio SCM R6 corrisponde alla revisione che lo ha pubblicato per prima. Per le 15 revisioni successive sono stati conservati separatamente i file esatti di GitHub, le impronte e i predecessori del rendiconto. In 14 casi il predecessore è il padre Git diretto e nell'altro caso ci sono cinque commit intermedi.

La riconciliazione mantiene i commit storici e registra la corrispondenza documentale con le due copie fisiche. Zero chiusure scientifiche derivano da questo controllo.

[Riscontro e impronte degli snapshot](BKL046-BKL051-Riconciliazione-15-Revisioni-PR670-20261213.json)

### Verifica del profilo di riga nei dark storici F06

Su 16 dark M51 il profilo centrato di riga è stimato su una parte delle colonne e sottratto dal profilo misurato sulle altre, all'interno di otto differenze tra pose della stessa durata. In ciascuna suddivisione, metà del sensore oppure colonne alternate, l'RMS diminuisce in 14 confronti su 16. Le riduzioni mediane sono rispettivamente 9,96% e 9,74%. La coppia D1–D2 a 2,725 s peggiora in entrambi i versi e per entrambe le suddivisioni.

L'RMS descrive il profilo centrato calcolato con una media di riga troncata al 5% per coda. I due versi e le suddivisioni condividono le esposizioni e sono correlati. Restano da verificare il trasferimento tra acquisizioni indipendenti e l'impiego come correzione operativa.

[Riscontro e impronte degli ingressi](BKL051-F06-Dark-Trasferimento-Righe-20261213.json)

### Verifica del profilo di riga tra coppie distinte F06

Il profilo di riga stimato su D1−D2 è stato applicato a D3−D4 della stessa durata e viceversa. Per ciascuna suddivisione delle colonne, tutti i 16 confronti peggiorano rispetto al profilo senza sottrazione e rispetto all'uso di colonne distinte della stessa coppia. L'aumento mediano dell'RMS è del 49,65% tra le metà del sensore e del 50,07% fra colonne alternate.

Il risultato riguarda una sottrazione a coefficiente unitario su una sola sessione storica. Le misure condividono le stesse esposizioni. Il risultato esclude l'uso diretto del profilo osservato come correzione fra queste coppie e lascia aperta la replica indipendente.

[Riscontro e impronte degli ingressi](BKL051-F06-Dark-Righe-Tra-Coppie-20261213.json)

### Precisione FITS nella prova fotometrica 47 Tuc su visite indipendenti

Il kernel congelato, alimentato con i campioni FITS binari a 64 bit, riproduce le 30 ricette con errore assoluto massimo di 2,24×10⁻⁷ elettroni/s. Arrotondare i campioni normalizzati a 32 bit prima di ricostruire il flusso supera la tolleranza di 10⁻⁶ elettroni/s in tutte le 30 ricette. Lo scarto massimo simulato è 118,66 elettroni/s e riguarda il metodo che stima il nucleo dalle ali.

Il kernel originale rifiuta l'ingresso simulato. Una copia diagnostica continua oltre la prima violazione solo per conteggiare tutte le ricette. Resta da verificare la precisione effettiva del decoder PixInsight durante la prova ammessa da R4.

[Riscontro e impronte degli ingressi](BKL046-47Tuc-Precisione-Importazione-FITS-20261213.json)

### Rifiuto del risultato a precisione ridotta nel binding 47 Tuc

Con la prenotazione simulata e campioni a 64 bit, il binding restituisce il risultato delle 30 ricette. Un lettore simulato dichiara ancora 64 bit ma arrotonda i campioni a 32 bit. Se arrotonda anche i sei pixel di controllo, il controllo dei campioni rifiuta l'ingresso. Se conserva esattamente quei sei valori, il confronto numerico con il riferimento rifiuta comunque il risultato.

In entrambi i casi il binding non restituisce una ricevuta, rifiuta una seconda invocazione e chiude le risorse FITS e immagine. La prova copre il binding e il lettore simulato. Il decoder reale e il ciclo produttivo R4 restano da verificare.

[Riscontro e impronte degli ingressi](BKL046-47Tuc-Rifiuto-Precisione-Binding-20261213.json)

### Copertura nominale MARS S08 sul campo DECam Orion del pilota MGC

Sul FITS esatto del pilota DECam, 561 centri campionati su una griglia 17×33 cadono entro due tile in ciascuna delle cinque bande dell'atlante. Le tile coincidono con quelle trovate sul campo ZTF Orion, anche se le impronte DECam e ZTF sono distinte. La distanza minima campionata dal bordo di una tile equivale a circa 179 intervalli nominali della griglia ridotta.

Il controllo usa il WCS del FITS e i metadati geometrici dell'atlante. I risultati riguardano il campionamento e la geometria nominale. Servono ancora i pixel dell'atlante e la misura nativa per verificare il fondo e la correzione MGC.

[Riscontro e impronte degli ingressi](BKL046-MARS-S08-DECam-Orion-Copertura-20261213.json)

### Copertura geometrica continua MARS S08 sul pilota DECam Orion

Il WCS TPV del FITS esatto definisce un limite superiore di 0,491° per il raggio della calotta che racchiude il campo, compresi i bordi esterni dei pixel. Il pixel di riferimento è esterno al rivelatore e il limite delle componenti affini è ricavato dai quattro vertici del rettangolo. La calotta è interamente contenuta in almeno due tile già individuate in ciascuna delle cinque bande, con margine angolare minimo verificato superiore a 4,31°.

La dimostrazione riguarda i modelli geometrici dei metadati. I valori dei pixel dell'atlante e la risposta MGC restano da verificare nella prova nativa.

[Riscontro e impronte degli ingressi](BKL046-MARS-S08-DECam-Orion-Copertura-Continua-20261213.json)

### Sensibilità dei cinque controlli numerici MGC sul FITS Orion d'ingresso

Sul FITS DECam originale, prima di SPFC, il replay confronta cinque alternative con il risultato atteso dalla sottrazione di un modello sintetico a gradiente con curvatura. A un picco nominale di 10⁻⁶ nella scala numerica del FITS, la mancata correzione è distinguibile in 14 fasce e il segno opposto in 24, mentre la variazione di guadagno del modello dell'1% resta indistinguibile secondo le soglie del piano. Il primo livello provato che supera tutti e cinque i controlli è 10⁻⁴.

Il test dipende dalla forma e dai livelli sintetici e dalla codifica Float32. Il limite operativo resta da misurare sull'ingresso calibrato e sul modello effettivo della stessa invocazione PixInsight.

[Riscontro e impronte degli ingressi](BKL046-MGC-Orion-Limiti-Discriminazione-20261213.json)

### Custodia del primo FITS Eagle QHY695A

Il collaudo con FITS sintetico a pieno formato ha verificato il salvataggio e la rilettura di due copie identiche. Una seconda esecuzione riusa le copie integre e può completare una sola destinazione mancante. Una copia difforme resta disponibile per l'ispezione e fa interrompere il trasferimento. Il file d'origine rimane intatto.

La prova verifica l'importazione. Il primo scatto reale, la provenienza dell'identità della camera e la finestra effettiva di acquisizione restano da verificare prima del lotto pilota.

[Riscontro e impronte degli ingressi](BKL051-QHY695A-Custodia-Primo-FITS-20261213.json)
