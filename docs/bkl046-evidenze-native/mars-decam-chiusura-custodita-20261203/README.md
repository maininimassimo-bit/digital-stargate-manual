# BKL-046 — evidenze di chiusura DECam custodite prima della firma

Il supervisore conserva in custodia NTFS la ricevuta terminale, la schermata e un manifesto prima della richiesta di chiusura. Un lettore Node separato rilegge le impronte delle richieste e delle risposte scientifiche, il manifesto e la schermata. Verifica l’identità della finestra tramite un osservatore Win32 e confronta i record R4 con la prenotazione corrente della replica. La chiusura rimane subordinata al consumo del permesso.

Nel replay integrato su DSG-Shared, Windows ha impedito una scrittura sulla schermata mentre il lettore Node la verificava. Un’impronta dell’immagine di processo difforme ha fermato la lettura. Il caso valido ha chiuso ordinariamente lo stesso testimone Qt e la replica R4 ha emesso il rilascio dopo l’uscita. I casi con profilo difforme e permesso scaduto hanno trattenuto le rispettive prenotazioni di replica.

I prodotti scientifici e i permessi di produzione sono simulati. L’osservatore Win32 ha lavorato nella sessione interattiva del test. Resta da qualificare il collegamento al servizio Windows con un osservatore vincolato a quella sessione. Nessuna esecuzione PixInsight o modifica al registro canonico.
