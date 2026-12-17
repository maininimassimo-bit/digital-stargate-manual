# BKL-046 · Consegna della chiave operatore al launcher MARS v12

Il primo collaudo nel kernel interattivo ha rilevato che la variabile `COMPUTERNAME` non era disponibile. Il passaggio ricava ora l’host dal sistema e l’identità e il profilo locale dal token Windows effettivo. Il collaudo è riuscito sia dalla shell sia dallo stesso kernel che ha osservato il testimone grafico.

Il test usa una chiave Ed25519 temporanea. La protegge con la stessa routine DPAPI dell'emittente v12, la recupera e verifica una firma di prova. Il codice respinge un blob alterato, una chiave pubblica diversa e il tentativo di preparare l'avvio quando mancano programma o controllo installati. Il riscontro contiene solo esiti.

Dopo l'installazione, `prepare` riceve la directory restituita dall'attivatore, verifica le ricevute, rilegge i dieci file protetti, controlla la scadenza e associa la chiave recuperata all'iscrizione della sequenza 1. La chiamata separata `begin` consegna la chiave al bootstrap di custodia approvato. Restano da verificare la rilettura dei file di produzione e il passaggio al launcher dopo l'installazione.

Il collaudo non ha emesso un'iscrizione di produzione, richiesto l'ammissione R4 o avviato PixInsight.
