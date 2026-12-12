# BKL-046 MARS · Catena Orion/M20 fino al rilascio R4 in replica

Il collaudo esegue il codice R4 installato in un registro temporaneo isolato. Il coordinatore della replica lega il padre Python originale per PID e tempo di creazione. Il padre osserva l'handle del coordinatore, rilegge i record della sua prenotazione e usa quella stessa prenotazione nei messaggi Orion e M20 sulla pipe.

Dopo la verifica degli artefatti e del riscontro terminale, l'operatore attende l'uscita reale del padre originale e verifica il rilascio nella replica. Il caso valido ha lasciato una ricevuta verificata. Uno XISF alterato, un riscontro terminale estraneo o un'uscita con codice 17 hanno mantenuto la rispettiva prenotazione, senza ricevuta di rilascio. Due esecuzioni hanno prodotto lo stesso rapporto.

L'inventario dei processi, il modello e la diagnosi sono simulati. Il codice del coordinatore, l'identità di processo, la pipe e gli handle dei file sono reali. Il record attivo canonico è stato riletto con gli stessi byte. Nessuna ammissione canonica o esecuzione PixInsight. [Collaudo Orion e M20 sullo stesso testimone](../bkl046-mars-ztf-catena-integrata-20261204/README.md)
