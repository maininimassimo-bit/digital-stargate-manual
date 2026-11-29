# BKL-046 · Consumo dell'enrollment e collegamento R4 per IGAPS

L'enrollment viene consumato con una creazione esclusiva per identificativo di richiesta. La ricevuta conserva il soggetto e l'impronta dell'enrollment e viene sincronizzata e riletta. Una seconda istanza Node rifiuta il riuso, anche quando cambia l'impronta associata alla stessa richiesta.

Il bridge invoca l'adattatore R4 con il protocollo FD3 e l'operazione IGAPS. L'adattatore lega il padre originale e conserva il suo oggetto ChildProcess. Il bridge controlla la ricevuta e rilegge il registro tramite il verificatore Windows. Il binding restituito contiene le impronte dei record, il PID e l'istante di creazione del padre.

Il collaudo fissa il codice installato di R4 e il suo adattatore. Nella sola copia di prova dell'adattatore sostituisce il percorso d'ingresso con uno shim che chiama R4 sul registro replica. Due repliche confermano l'ammissione del testimone, il rifiuto in contesa prima di avviare un secondo padre, il rifiuto di un rilascio anticipato e il rilascio dopo l'uscita ordinaria. Il primo tentativo di preparazione, interrotto per uno stream mancante, resta documentato nella replica iniziale.

Il consumo e il bridge sono disponibili per il launcher autenticato. Restano da legare in un unico candidato il flusso di autorità, l'enrollment, l'ammissione, il bootstrap e la verifica post-uscita. Nessun avvio PixInsight e nessuna modifica al registro canonico.
