# BKL-046 MARS/ZTF v9 — tempi di raccolta e chiusura

Il padre attende i canali scientifici fino al termine già assegnato al gruppo dei supervisori. Il limite breve passato a close_native si usa per attendere l'uscita del processo dopo la chiusura. Il firmatario attende il primo messaggio entro cinque secondi e il successivo entro il termine del tentativo. Mantiene una sola lettura pendente durante l'attesa e ricontrolla identità e prenotazione. La conferma di ricezione dopo la seconda risposta ha ancora un limite breve.

Windows ha mostrato una differenza di nove millisecondi tra il timestamp emesso da Node e quello letto dal vault Python. Vault e osservatore usano ora GetSystemTimePreciseAsFileTime per i confronti UTC, mantenendo gli stessi limiti. L'osservatore conserva anche il controllo monotono.

Il collaudo con named pipe reale ha atteso 5,5 secondi prima di chiedere il permesso di chiusura e ha verificato entrambe le firme. Un secondo collaudo ha completato la raccolta di un canale scientifico ritardato usando il termine del gruppo. Restano il collaudo del servizio ristretto e l'ammissione R4 per la prova reale. Nessun avvio PixInsight.
