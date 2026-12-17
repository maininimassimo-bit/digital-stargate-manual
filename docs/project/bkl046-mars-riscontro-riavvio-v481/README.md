# BKL-046 — Stato MARS dopo il riavvio di DSG-Shared

Il lettore del boot fissato per impronta restituisce 24. La revisione v478 riguardava il boot 23. Le impronte dell'intento, di active.json, della ricevuta di acquisizione e del record originale coincidono. La ricevuta di rilascio è assente. SCM riporta avvio manuale, fermo, PID 0 e Win32 1077. PixInsight è chiuso.

Il registro System conserva un intervallo contiguo a partire dalla registrazione della sonda e mostra un arresto richiesto e il successivo avvio. Il codice 1077 riguarda solo l'avvio corrente. La cronologia disponibile non è sufficiente per attribuire l'assenza di un avvio nel boot precedente. Il token ordinario non ha verificato l'assenza di marcatore e ricevuta nella directory protetta.

La prossima ispezione deve essere priva di una via di dispatch. Deve mantenere l'intento immutabile, acquisire la custodia amministrativa e controllare identità, ACL, configurazione SCM, inventario dei componenti e assenza di marcatore, risultato e ricevuta. Va conservata l'evidenza del passaggio tra i due boot. Una ripresa eventuale richiede revisione indipendente sul nuovo soggetto e la verifica che il marcatore esclusivo precedente sia assente. La prenotazione R4 resta trattenuta.

O: è ricomparsa come volume del disco 2 da 320 GiB. La rilettura di due ingressi fissati conferma le impronte del replay storico. Questa rilettura riguarda i due ingressi e non attesta l'integrità dell'intero file system.
