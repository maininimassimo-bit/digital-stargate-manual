# Verifica offline dell'ordine custode-padre nell'API probe R4

Il modulo comune fissato nei due descrittori storici è stato eseguito con il binding e l'adattatore originali verificati per impronta. Le letture di stato, i processi e gli I/O sono simulati in memoria. Nel caso positivo la sequenza osservata è custode, conferma di disponibilità, creazione del padre originale, identità del padre, conferma di associazione e solo allora lettura dello stato simulato.

Protocollo errato, rifiuto, messaggio malformato e chiusura del custode prima della disponibilità impediscono la creazione del padre. Un PID difforme sul canale identità e una conferma di associazione con un tempo di creazione diverso bloccano invece l'avanzamento dopo la creazione simulata, senza sostituire il padre. Nei sei casi negativi non si legge lo stato simulato. Due esecuzioni hanno prodotto lo stesso JSON.

Il collaudo ha usato sorgenti statici e nessun registro operativo. Nessun processo reale creato, nessuna ammissione richiesta e nessuna prova PixInsight.
