# BKL-046 MARS DECam · canale Windows per la prova dell'osservatore

L'osservatore interattivo serve la prova su una named pipe Win32 locale. Il nome è vincolato all'iscrizione e distinto dal canale dei mandati. Il servizio si collega con permessi di lettura e scrittura dei messaggi. Entrambi i lati verificano PID, FILETIME, sessione e immagine del processo atteso. Il servizio conferma una prova solo dopo la verifica della firma e della sfida. Una sfida verificata è consumata e non può essere verificata di nuovo.

Su DSG-Shared, due processi distinti hanno scambiato tre prove firmate per una finestra Qt verificata con Win32. Un FILETIME difforme ha impedito lo scambio. Una risposta riusata sulla seconda sfida è stata respinta senza conferma. La lettura dell'ora tra Python e Node ammette 32 ms di differenza sull'istante di emissione. La scadenza resta a cinque secondi e il verificatore crittografico usa la finestra esatta.

Il collaudo ha usato il token interattivo, una chiave effimera e riferimenti R4 simulati. Restano da qualificare la configurazione del broker con il SID reale del servizio in sessione 0 e l'innesto nell'esecuzione protetta. Il registro R4 canonico è rimasto privo di ammissione e PixInsight chiuso.
