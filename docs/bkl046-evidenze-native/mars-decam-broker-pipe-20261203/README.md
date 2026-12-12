# BKL-046 — canale Windows dedicato al firmatario DECam

Il firmatario candidato usa un indirizzo Win32 distinto dal broker storico. Il canale è locale, con una sola istanza, rifiuto dei client remoti e permessi specifici per l’operatore. I due endpoint conservano handle ai processi attesi e ricontrollano PID, FILETIME, sessione e immagine. L’avvio e la chiusura sono ricevuti nello stesso ordine dal processo firmatario, con una connessione e una conferma separate per ciascuna azione. L’attesa per la prossima azione è vincolata alla validità dell’iscrizione. La conferma richiede la verifica del permesso.

Il collaudo con processi separati ha consegnato e confermato entrambi i permessi validi. Un FILETIME difforme su ciascun lato e un’azione fuori sequenza hanno impedito l’emissione. Una firma alterata è stata respinta senza conferma.

Il test usa l’account interattivo, firme temporanee e osservazioni scientifiche simulate. Restano da qualificare il token e l’ACL del servizio, il legame al servizio attraverso SCM e le fonti effettive della finestra e della prenotazione. Il registro R4 canonico è rimasto invariato e PixInsight chiuso.
