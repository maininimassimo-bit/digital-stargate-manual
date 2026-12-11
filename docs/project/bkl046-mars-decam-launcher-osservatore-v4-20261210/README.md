# BKL-046 MARS DECam — launcher con osservatore e firma DPAPI

Il launcher legge da GitHub l'attestazione del titolare utilizzando il verificatore fissato. Prima di chiedere la prenotazione rilegge i dieci file dell'osservatore e richiede che il soggetto revisionato includa l'impronta di questo manifest. Il manifest comprende l'osservatore avviato prima del servizio, il relay con il limite temporale verificato, la custodia DPAPI, la lettura locale e il riscontro Win32.

Dopo il collegamento al padre originale, il launcher consegna all'osservatore la lettura locale della finestra, la prenotazione e la scadenza derivata dal mandato verificato. L'osservatore può usare la firma DPAPI solo in quella sequenza. Il collaudo ha riletto i dieci file, respinto una modifica di un byte in una replica e confermato che un'attestazione mancante o incompatibile impedisce di proseguire all'acquisizione.

Questo è il lato launcher del candidato. Il verificatore SCM in uso deve ancora essere allineato alla stessa impronta del manifest e collaudato con il servizio ristretto in Sessione 0. La rilettura autenticata ha confermato che le impronte del trust sono coerenti e che manca l'attestazione del titolare. Nessuna acquisizione R4 o esecuzione PixInsight.
