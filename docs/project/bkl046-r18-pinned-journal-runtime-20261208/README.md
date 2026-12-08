# BKL-046, vincolo del runtime per il recupero del journal R18

Il banco controlla percorso assoluto e impronta già fissata di Node e Python del firmatario. Il catalogo della replica estende la verifica a 782 file, ossia Node e l'albero Python installato. Gli eseguibili, i file dell'albero Python e i tre sorgenti della prova restano aperti in sola lettura durante l'esecuzione. Il banco verifica anche la copertura del catalogo e rilegge l'identità delle directory alla fine.

I controlli respingono un manifesto modificato, un percorso estraneo, un'impronta difforme e un file con hard link. Su un file di replica, il tentativo di ottenere accesso in scrittura o cancellazione con l'handle ancora trattenuto restituisce Win32 32. L'ambiente di avvio esclude le variabili che possono alterare i loader di Node e Python. Conserva SYSTEMROOT e WINDIR puntati alla directory Windows prevista. Senza SYSTEMROOT, il primo test di avvio di Node non ha inizializzato il generatore crittografico. Con l'ambiente corretto, le esecuzioni hanno riprodotto i 14 casi del rapporto firmato di riferimento.

Il catalogo dei file Python è una fotografia dell'installazione presente, vincolata agli eseguibili già verificati. La qualifica riguarda l'albero letto e il processo testimone. Restano da qualificare la provenienza dell'intero runtime, le dipendenze di sistema, il bootstrap che avvia il controllo, il canale di fiducia e le ACL operative. Nessun aggiornamento dei file installati, nessuna ammissione canonica e nessun avvio PixInsight.

Riprodurre su DSG-Shared con Python del firmatario, opzioni -I -S -B e collauda.py. runtime.json deve accompagnare lo script.

[Attestazioni del journal](../bkl046-r18-signed-journal-evidence-20261208/README.md)

ARB e RQ hanno riprodotto il risultato su copie indipendenti in DSG-Shared. I verbali fissano le impronte del banco, del manifesto e del rapporto. RQ fissa inoltre quella del verbale ARB. Il prossimo controllo sulle ACL deve coprire anche l'inserimento temporaneo di un file fra i due inventari.
