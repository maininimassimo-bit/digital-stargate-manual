# BKL-046 MARS DECam — osservatore pronto prima della finestra

L'osservatore può aprire la pipe dopo il collegamento al servizio, anche quando la finestra scientifica non esiste ancora. Il collegamento iniziale fissa l'operazione, la prenotazione, la sessione e il padre originale. Alla prima richiesta proveniente dal processo verificato, l'osservatore legge i dati correnti da una fonte locale indipendente. La risposta firmata viene trasmessa solo se i dati restano identici alla seconda lettura.

Su DSG-Shared tre richieste sono state confermate con una finestra di prova, processi distinti e la pipe Win32. Quando l'impronta della schermata è cambiata durante la firma, nessuna risposta è stata confermata. Sono stati verificati anche i casi di identificativo temporale errato, risposta riutilizzata e firma alterata.

Il codice è candidato alla revisione del nuovo manifest dell'osservatore. Il collaudo usa una prenotazione simulata e chiavi effimere. La prova in Sessione 0 e l'ammissione R4 per PixInsight restano da eseguire.
