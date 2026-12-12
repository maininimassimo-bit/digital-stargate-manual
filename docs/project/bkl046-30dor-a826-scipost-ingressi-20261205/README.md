# BKL-046 · Ingressi delle quattro post-elaborazioni A826

Il grafo v2 documenta 32 ingressi SOF in ordine per ciascuna delle quattro pose. L'inventario verifica su storage H le dimensioni e le impronte delle sei calibrazioni statiche distinte. Per ciascuna posa controlla l'associazione delle 24 tabelle IFU al produttore della posa stessa, oltre all'associazione di SKY_LINES e SKY_CONTINUUM al singolo produttore del cielo.

Le due esecuzioni hanno prodotto lo stesso JSON, con SHA-256 1d3e5a75ddb2ad33289f9af151dcbf79a4707a2a74e5d3964bf52d148ca5626c. Cinque alterazioni del grafo sono state respinte senza produrre l'inventario. I casi rimuovono un IFU, duplicano un IFU, usano un IFU di un'altra posa, scambiano il nome del prodotto del cielo e alterano l'impronta di una calibrazione statica.

Le tabelle generate e il modello del cielo richiedono le rispettive ricevute dei lotti A826. Il controllo riguarda inventario e calibrazioni statiche. La ricetta muse_scipost non è stata eseguita durante questa verifica.

## Vincolo sui prodotti generati

Il verificatore legge l'impronta e l'header FITS della tabella, poi confronta ARCFILE, DATE-OBS, EXTNAME e gli intervalli IFU con la posa attesa. Il campione reale della prima posa A826 ha confermato CHAN24. Le prove respingono il campione quando cambiano posa attesa, IFU atteso o impronta, e respingono il modello pilota reale non convergente a due IFU.

Il riscontro distingue le quattro pose. Una singola posa può essere dichiarata pronta per il confronto controllato dopo la verifica delle sue 24 tabelle e dei due prodotti di un fit del cielo convergente a 24 IFU. Il rapporto del cielo deve essere legato all'impronta del manifesto completo e allo stesso grafo. Questo controllo non esegue la ricetta e non stabilisce l'equivalenza scientifica.

## Spazio di lavoro per una posa

Il log storico registra 9.358,79 MB di tabelle in ingresso per ciascuna posa e 37.424,86 MB per l'insieme delle quattro tabelle ridotte usate a valle. Sommando gli ingressi di una posa, il payload di un cubo DATA/STAT/DQ alla forma registrata e la media delle quattro tabelle ridotte si ottengono circa 21,6 GiB per posa. La media serve a pianificare lo spazio. Restano esclusi OBJECT_RESAMPLED, IMAGE_FOV, le copie di trasferimento e gli overhead. C: aveva 21,48 GiB liberi al controllo.

Per la prima prova si dimensiona un disco di lavoro su H con capacità virtuale iniziale di 40 GiB e si misurerà il picco di spazio. La prova QEMU ha scritto due pattern distinti a 8 MiB e 39 GiB, ha eseguito il flush e li ha riletti in un nuovo processo. QEMU ha riportato zero errori di struttura e l'immagine sparsa occupava 512 KiB come lunghezza del file. Il test copre scrittura, riapertura e indirizzamento su H. Restano da misurare la saturazione e le prestazioni durante la ricetta completa.

## Trasferimento e primi prodotti della prima posa

Il confezionatore crea un archivio TAR con i 32 ingressi della posa conclusa e due file di accompagnamento, SOF ordinato e impronte SHA-256. Verifica gli ingressi mentre li legge. Il riscontro di consegna è scritto dopo l'archivio e identifica il manifesto a cui si riferisce. Il collaudo ha trasferito e riletto una tabella FITS A826 reale da 389.401.920 byte. Un payload alterato è stato respinto e la posa incompleta è stata rifiutata prima della creazione della cartella di consegna.

Il lotto reale ha consegnato i primi due IFU della posa MUSE.2014-08-19T09:10:05.503. I due FITS archiviati contengono 13.881.775 e 13.875.353 righe. Le intestazioni e le impronte rileggono rispettivamente CHAN01 e CHAN02 della stessa posa. Il primo pacchetto completo resta in attesa delle altre 22 tabelle e del modello convergente del cielo.

## Ricetta Debian candidata

Ho verificato archivio sorgente, patch Debian, pacchetto amd64 ed ELF di muse_scipost per MUSE 2.8.7. Il sorgente dichiara subtract-model e sdpCube, e i valori predefiniti per la reiezione cosmica e il ricampionamento coincidono con quelli riportati per tutte e quattro le pose storiche. Il ramo subtract-model carica le righe e il continuo del cielo. Il simbolo per la lettura delle LSF storiche è presente nel binario e il file scientifico previsto contiene 48 record per ciascuna delle 24 estensioni CHANxx.SLICE_PARAM. [Pacchetto Debian Bookworm](https://packages.debian.org/en/source/bookworm/cpl-plugin-muse) · [Sorgenti Debian](https://sources.debian.org/src/cpl-plugin-muse/2.8.7%2Bdfsg-3/recipes)

Il riscontro fissa l'impronta da verificare nel guest prima dell'esecuzione. Il confronto copre queste opzioni e la struttura della LSF, mentre la sottrazione effettiva del cielo, il ricampionamento e la parità scientifica richiedono i prodotti della prima posa completa.

## Rilettura degli ingressi nel guest

Il ricevitore ricontrolla l'impronta del plugin Debian, il SOF ordinato e il manifesto di consegna. Estrae soltanto i 32 membri attesi e verifica l'impronta di ogni file e del flusso TAR. Produce la ricevuta soltanto al termine.

Il collaudo eseguito sull'host ha usato il plugin del pacchetto ufficiale, un FITS reale dal lotto corrente e 31 file di prova. Ha riletto 32 membri e respinto le alterazioni del plugin, del SOF e del contenuto FITS. La verifica all'interno del guest resta da eseguire con gli ingressi della posa completa.

Il lotto corrente ha inoltre consegnato IFU 03 e 04 della prima posa, con 13.966.844 e 13.889.743 righe rispettivamente. Le riletture di intestazioni e impronte associano i quattro prodotti disponibili alla stessa posa.

## Esecuzione della posa e trasporto dei risultati

Lo script Linux verifica i dispositivi dedicati e gli ingressi prima di avviare muse_scipost con le opzioni storiche. Tiene traccia di memoria, swap e spazio durante la ricetta. Richiede i quattro prodotti attesi, registra le impronte e scrive i risultati su un disco d'uscita dedicato. Il TAR usa PAX per rappresentare file oltre il limite USTAR, utile per la tabella ridotta di circa 9,36 GB stimata dal log storico.

Il collaudo ha verificato la sintassi Bash e una scrittura con rilettura di 8 KiB. Ha respinto stream vuoti, disallineati e oltre capacità, e ha verificato l'intestazione PAX per una tabella della dimensione attesa. La ricetta completa, il picco di spazio e il trasferimento di un prodotto reale oltre 8 GiB restano da misurare.

## Immagine di avvio della posa

Il generatore ISO NoCloud verifica SOF e impronte degli ingressi, poi lega all'immagine la ricevuta della consegna e i tre componenti da eseguire nel guest. Il collaudo su un trasferimento sintetico da 32 membri ha riletto byte per byte gli otto file dell'ISO e ha respinto un SOF alterato. L'avvio dell'immagine nel guest con una consegna scientifica resta da fare.

## Avvio dal sistema Windows

Il launcher verifica che il rapporto della posa leghi 24 tabelle e i due prodotti del cielo alla consegna, poi controlla l'immagine ISO e il TAR. Il guest ricalcola l'impronta del TAR ed esegue le verifiche di contenuto. I dischi ospitati su H hanno capacità virtuali dedicate di 40 GiB per il lavoro, 48 GiB per lo swap e 32 GiB per l'uscita. Il launcher misura RAM e commit disponibili prima dell'avvio e verifica che non sia già in corso un'altra post-elaborazione.

La prova sintetica senza avvio ha accettato il pacchetto di test in sola ispezione e ha rifiutato il manifesto alterato, l'ISO modificato e il TAR troncato prima di creare il guest. L'avvio completo dipende dalle tabelle e dal cielo qualificati.

## Rilettura e archiviazione delle uscite

Il verificatore legge il risultato dal disco del guest dopo il marcatore terminale, controlla il TAR e le impronte dei singoli file, lega il risultato alla consegna e verifica i FITS. Il rapporto registra la forma delle estensioni DATA e STAT e controlla che il log mostri il caricamento dei 24 IFU. L'archivio definitivo viene nominato solo dopo le verifiche di contenuto.

La prova sintetica ha riletto quattro FITS e ha respinto una terminazione incompleta, una modifica al disco e una ricevuta estranea. Il confronto con il cubo ESO pubblicato resta una verifica scientifica separata.
## Identità temporale della seconda posa

Il nome ufficiale MUSE.2014-08-19T09:21:26.136.fits e il DATE-OBS 2014-08-19T09:21:26.135 differiscono di 1 ms nell'originale ESO. I 20 FITS IFU già archiviati della posa riportano la stessa coppia e l'IFU corretto. La verifica del lotto usa ora l'header originale con impronta verificata per ciascuna posa e confronta separatamente ARCFILE e DATE-OBS.

Il collaudo ha riletto i 20 header, ha verificato anche l'intero SHA-256 del FITS IFU 01 e ha respinto una copia di prova con DATE-OBS ricavato dal nome. Il modello del cielo e l'esecuzione di muse_scipost restano a valle.
## Verifica e consegna per singola posa

La selezione di una posa conserva l'ordine del lotto ma rilegge soltanto le sue tabelle. Gli stadi non esaminati restano esplicitamente fuori dalla verifica e non risultano pronti. La prova reale ha riletto tutto il contenuto dei 24 FITS IFU della prima posa, confermando ciascuna impronta. La post-elaborazione resta in attesa del modello del cielo convergente e verificato.

La consegna dei 32 ingressi viene scritta prima in una directory temporanea, poi pubblicata nel percorso finale dopo la verifica di tutte le impronte e la scrittura della ricevuta. Nel collaudo, un'alterazione sull'ultimo ingresso ha provocato un rifiuto senza lasciare un pacchetto incompleto. Il retry sullo stesso percorso ha accettato e riletto tutti i 32 membri di prova.
## Riuso della verifica di una posa

Il controllo può riutilizzare un rapporto precedente mediante la sua impronta. Verifica che il rapporto riguardi la posa richiesta, che i 24 IFU corrispondano ai file archiviati per identità e dimensione e che ogni impronta coincida con la ricevuta individuale. La lettura completa dei FITS viene poi ripetuta durante la scrittura del TAR. Il modello del cielo convergente resta necessario prima di dichiarare la posa pronta.

La prova riutilizza le 24 verifiche reali della prima posa. Un'impronta di rapporto errata, un rapporto per un'altra posa e un archivio troncato sono stati respinti. Nessuna post-elaborazione è stata avviata.