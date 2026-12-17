# BKL-046 MARS/ZTF v9 — collaudo integrato della firma

L'emittente e il verificatore comunicano in processi Node distinti. L'emittente usa un callback limitato alla firma nel vault. Il processo Python del servizio media il callback, verifica la risposta dell'osservatore e fornisce al vault il permesso esatto. La named pipe Windows attribuisce richiesta e risposta ai processi attesi. Il verificatore client controlla di nuovo firme, scope e ordine, utilizzando il proprio registro delle iscrizioni consumate.

Nel laboratorio entrambi i permessi sono stati firmati con DPAPI CurrentUser e poi consumati dal verificatore indipendente. Il verificatore ha emesso una decisione di rilascio sulla prova d'uscita sintetica. Con un hash del comando diverso l'emittente ha respinto la richiesta prima di interpellare l'osservatore o accedere al blob.

I processi e la named pipe erano reali, le chiavi e la prenotazione erano di prova e i processi operavano nello stesso account. Restano il dispatch con i token effettivi tra Sessione 0 e sessione interattiva, la fiducia di produzione e la revisione del launcher completo. Nessun servizio di produzione avviato, nessuna ammissione canonica e nessun avvio PixInsight.
