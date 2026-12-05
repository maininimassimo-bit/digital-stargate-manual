# Finestre FITS immagine per la combinazione A826

La combinazione storica legge quattro tabelle di pixel prima di ricostruire il cubo. Il ritaglio prepara una finestra spettrale prima di caricare tali tabelle nella ricetta. Seleziona le righe con lunghezza d'onda finita, conserva il loro ordine e le colonne originali, aggiorna i soli limiti X/Y/lambda dell'intestazione primaria e lascia invariati WCS ed EXPTIME. I prodotti selezionati vengono scritti su disco per colonna e riletti prima della pubblicazione locale del FITS. Una discrepanza dell'impronta in ingresso interrompe l'operazione.

Il collaudo usa i valori misurati del set AIP sulla griglia celeste sintetica già impiegata nel test del bordo drizzle. Da 22.708 righe seleziona 14.563 righe nella finestra di 6560,61377–6578,11377 Å, con margine di 3,125 Å attorno ai dieci piani centrali. Blocchi da 997 e 16.384 righe restituiscono gli stessi indici e valori. Le sette colonne coincidono byte per byte con l'estrazione indipendente del collaudo precedente. Un'impronta di ingresso difforme viene respinta prima della scrittura.

Il test misura la conservazione dei dati e dei metadati con la finestra. Restano da verificare sulle quattro pose A826 le trasformazioni WCS, l'EXPTIME effettivo, la reiezione cosmica, i bordi del ricampionamento e il confronto con il cubo ESO. Il rapporto non dichiara equivalenza scientifica.
## Coordinate native e pesatura

La rilettura del log storico lega le quattro voci PIXTABLE_REDUCED ai rispettivi stadi muse_scipost e ai puntamenti nell'archivio. Tutti gli EXPTIME letti dai grezzi sono 600 s e i rapporti di peso sono 1. Il SOF storico contiene soltanto le quattro tabelle ridotte. Per la prova su finestra si dovrà fornire un OUTPUT_WCS fisso con la griglia del riferimento, anche nelle prove che escludono una posa.

Il sorgente MUSE 2.8.7 distingue le tabelle individuali PIXTABLE_REDUCED, che la combinazione richiede in coordinate native in radianti, dalle tabelle posizionate in coordinate celesti in gradi. Il selettore ora richiede il formato nativo di default. I limiti X/Y/lambda, IFU e slice e l'eventuale indice finale della singola esposizione vengono aggiornati. Il test aggiuntivo ha verificato colonne, limiti e indice di riga su una fixture sintetica con unità in radianti e il rifiuto del formato in gradi in modalità nativa. La prova A826 resta da eseguire sui file reali di muse_scipost.
## Griglia comune per i cinque canali OH

La finestra artigianale di prova viene sostituita, per il confronto A826, da un OUTPUT_WCS ottenuto dal cubo pubblico ADP.2016-07-14T14-17-17.826. Conserva i 319 × 321 pixel spaziali e usa 11 piani, cinque canali centrali da 6566,23877 a 6571,23877 Å e tre piani di guardia per lato. I piani DATA e STAT del riferimento vengono copiati dal cubo ESO e riletti byte per byte. Su 99 verifiche della trasformazione WCS, lo scarto massimo dopo la scrittura è zero nelle coordinate spaziali e 1,06 × 10⁻²² m su AWAV.

Il comparatore controlla l'impronta, la forma del cubo, i parametri WCS e le unità. Produce differenze di copertura, flusso e varianza sui cinque canali e confronta il contrasto OH sul bersaglio e sulle due corone già fissate. Sul riferimento confrontato con se stesso usa tutti i 25 spaxel del bersaglio e restituisce differenza mediana zero. Una perturbazione di sette unità nel canale centrale restituisce sette. Una variazione di CRPIX1 e un'impronta errata sono respinte. I FITS sono archiviati su H con le impronte nella ricevuta. Il collaudo riguarda il confronto, mentre l'esecuzione delle cinque combinazioni reali resta aperta.
## Legame con le quattro tabelle ridotte

Prima di preparare le combinazioni, il verificatore incrocia consegna, ricevuta del guest e archivio di ciascuna posa. Controlla l'identificativo canonico, le 24 tabelle IFU attese, gli hash della consegna e della tabella ridotta, i puntamenti e i tempi letti nei grezzi. Richiede lo stesso modello del cielo per tutte le pose. Il rapporto associa le tabelle alla sequenza intera e alle quattro esclusioni.

Il collaudo usa ricevute e FITS simulati con posizioni e tempi letti dai grezzi A826. Accetta quattro pose distinte e respinge un ingresso mancante, uno scambio di pose e una calibrazione del cielo difforme. Il confronto della prima posa ora usa lo stesso identificativo della ricevuta della ricetta, con un caso che respinge la ricevuta della seconda posa.
## Pacchetto comune per le cinque combinazioni

Il preparatore applica una finestra con margine di 3,125 Å ai cinque canali centrali. Registra le impronte delle quattro finestre e della griglia di uscita. Scrive cinque SOF con gli ingressi nell'ordine storico, uno per il lotto intero e quattro a esclusione singola. Ogni SOF usa lo stesso OUTPUT_WCS. La ricevuta fissa le opzioni candidate già ricavate dal log, inclusi peso per EXPTIME, drizzle a 0,6 e reiezione mediana a 10 sigma.

Il collaudo ha riletto tutti i 14 membri del TAR e confermato il ritaglio sui quattro piccoli ingressi sintetici. Una dichiarazione con impronta errata è stata respinta prima di creare il pacchetto. Restano da eseguire le cinque ricette sulle tabelle A826 rigenerate e da confrontare le uscite con il ritaglio ESO.
## Rilettura del pacchetto di combinazione

Il lettore verifica l'impronta della ricevuta, l'intero TAR, i 14 membri previsti e il contenuto dei cinque SOF. Controlla che l'uscita grigliata sia la stessa e conserva l'ordine delle tabelle. I file vengono preparati in un'area di lavoro che diventa la destinazione soltanto dopo tutte le verifiche.

La prova sulle quattro tabelle di collaudo ha confermato tutti i membri. Il lettore ha respinto una modifica al TAR, un nome duplicato e un SOF con una posa scambiata anche quando le impronte del TAR e del SOF erano state aggiornate. Il test copre la consegna dal lato ricevente sul sistema attuale. Le cinque ricette scientifiche restano da eseguire nel guest con le tabelle rigenerate.
## Modulo MUSE della combinazione

Il pacchetto Debian amd64 archiviato su H contiene muse_exp_combine.so con SHA-256 a3ec0729ffacc9ff3221ce2c647484a55d0340920e25d24387704a5d964ceee3. Sono presenti le dipendenze compilate per pesatura, combinazione delle tabelle e caricamento dell'OUTPUT_WCS. Le impostazioni di default verificate per EXPTIME, drizzle e reiezione cosmica coincidono con il log A826. Due letture hanno prodotto lo stesso rapporto con SHA-256 10005b19a5d833cef775ae4c3814983756f00da0e69d779601d4adf92274d43c. Prima dell'esecuzione resta da confermare l'impronta del modulo installato nel guest e da confrontare le uscite reali.
## Esecuzione sequenziale nel guest

Il programma controlla l'impronta di muse_exp_combine, le versioni Debian e la ricevuta della consegna riletta. Avvia la combinazione completa e poi le quattro esclusioni, una alla volta. Verifica nel log l'ordine d'ingresso, il peso per EXPTIME, drizzle e reiezione cosmica, e registra le impronte dei tre prodotti di ciascun passaggio. La ricevuta del lotto viene scritta dopo tutti e cinque i passaggi.

Il collaudo con processi simulati ha verificato l'ordine completo. Nei casi di uscita diversa da zero, ordine delle pose difforme e prodotto mancante, l'esecuzione simulata si è arrestata prima del caso successivo. Il collaudo non ha eseguito il modulo MUSE nel guest né confrontato l'output scientifico.
## Rilettura delle uscite e confronto

Il lettore richiede tutti e cinque i marcatori di completamento nell'ordine previsto, il trasferimento integrale e le ricevute legate alla consegna e all'impronta del modulo. Controlla l'inventario dei 27 membri, gli hash dei tre FITS di ogni caso e le intestazioni FITS. Avvia il confronto dei cinque cubi sulla stessa finestra ESO prima di promuovere la directory di archivio.

Il collaudo ha usato il ritaglio ESO come cubo in un TAR di prova, con altri prodotti e marcatori simulati. Ha confrontato i cinque casi con differenza zero sui 25 spaxel del bersaglio. Un'impronta del trasferimento difforme e l'assenza del marcatore di un caso sono state respinte prima della pubblicazione su disco. La prova non include prodotti rigenerati dal guest.
## Avvio isolato e trasferimento dal guest

L'immagine NoCloud lega la ricevuta, l'impronta del pacchetto e i componenti che verificano, eseguono e trasferiscono i risultati. Il bootstrap richiede tre dispositivi distinti, con sorgente in sola lettura, disco di lavoro da 12 GiB e disco di uscita da 8 GiB. La consegna in ingresso resta su un dispositivo separato dal boot. Dopo le cinque combinazioni, il bootstrap scrive i 27 file di risultato e pubblica il marcatore terminale insieme alla dimensione e all'impronta del TAR.

Il collaudo ha riletto sette membri dell'immagine, verificato la sintassi Bash e respinto una ricevuta con impronta difforme, una libreria ISO alterata e una modifica al TAR. La prova non include l'avvio del guest o dati MUSE rigenerati.
## Controllo di avvio su DSG-Shared

Il launcher Windows verifica che le quattro finestre della consegna derivino dalle quattro tabelle attese e rilegge le impronte del TAR e della ISO NoCloud. In modalità di ispezione non crea dischi, directory di lavoro o processi QEMU. Il ramo di esecuzione verifica inoltre lo spazio, il margine di memoria, il binario QEMU e la catena del disco Debian di riferimento. Usa un overlay nuovo, un ingresso in sola lettura e nessuna interfaccia di rete.

L'ispezione del pacchetto di prova è riuscita. Una ricevuta di riferimento modificata, una ISO alterata e un TAR troncato sono stati respinti. L'avvio effettivo del guest rimane da eseguire sulle pose A826 rigenerate.
## Effetto dell'esclusione di una posa sul residuo OH

Il confronto usa gli stessi pixel celesti validi nei cinque cubi rigenerati e nel riferimento ESO. Per ciascuna esclusione riporta anche il supporto appaiato e i pixel persi rispetto alla combinazione completa. Su ciascuna delle due coppie di canali laterali misura il cambiamento di contrasto e la variazione del residuo assoluto rispetto a ESO. Un residuo assoluto più piccolo significa un accordo migliore nel campione comune. Le misure sono descrittive e non stimano una significatività o un effetto causale.

Nel collaudo con perturbazioni note sul ritaglio ESO, le mediane misurate sono state −7, +7, 0 e 0. La perdita di uno spaxel in un caso ha ridotto il supporto comune da 25 a 24; il file modificato dopo la ricevuta è stato respinto. L'attribuzione sui dati A826 rigenerati resta aperta.