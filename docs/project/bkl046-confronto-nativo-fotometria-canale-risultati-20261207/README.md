# BKL-046 · Invio dei risultati fotometrici al supervisore

Il client divide ciascuna ricevuta completa in blocchi da al massimo 4.096 byte. Il server ricompone i byte originali dopo il rilascio degli handle della visita, verifica il digest legato a richiesta, prenotazione, campo, visita e tabella e controlla la lista delle stelle. La chiusura dell'intera sessione richiede tutte e 14 le ricevute. La verifica numerica e della tabella approvata avviene successivamente nel verificatore lato supervisore.

I frame prodotti in JavaScript sono stati riprodotti su una pipe Windows con il server Python. Nella stessa sessione sono passati i 28 FITS e i risultati di 616 stelle, con massimo quattro blocchi per visita. Sono stati respinti un payload alterato, un offset errato e la chiusura incompleta. Le due prove hanno prodotto gli stessi digest.

Per riprodurre usare node prepara.cjs <pacchetti-testimone> <nuovo-file-frame> con pacchetti.json dell'archivio Rilettura-Supervisore. L'archivio H/K include già frame.json. Eseguire python -I -S -B verifica.py <radice-fonti> <directory-temporanea> frame.json <nuovo-rapporto>.

La prova usa frame testimone e pipe reali. Restano da verificare la connessione prodotta dal launcher sotto ammissione canonica e l'origine delle misure nel runtime PixInsight.