# BKL-046 — flusso DECam con firma DPAPI e riscontro indipendente d’uscita

Il processo padre R4 di replica ha richiesto i permessi al firmatario Node dal proprio canale Python. Il firmatario ha letto lo startup sotto custodia prima dell’avvio e le evidenze terminali e grafiche prima della chiusura. I due permessi del caso nominale sono stati firmati da una chiave Ed25519 temporanea con custodia DPAPI del token interattivo, verificati e consumati.

Un osservatore Win32 distinto ha aperto il processo Qt prima della chiusura e ha attestato l’uscita sullo stesso handle. Solo dopo l’uscita è stato accettato il riscontro da Node. La replica del coordinatore ha poi rilasciato la prenotazione. Il profilo alterato ha impedito Orion. Nel caso di rifiuto simulato per scadenza, è rimasto emesso il solo permesso di avvio e la finestra non è stata chiusa dal launcher. Entrambe le repliche negative hanno trattenuto le rispettive prenotazioni.

Le firme di revisione, deployment e iscrizione sono fixture. I prodotti scientifici sono simulati. Il firmatario non è stato eseguito con il token effettivo del servizio SCM. PixInsight e il registro canonico R4 non sono stati usati per l’esecuzione.
