# BKL-046 N11B · Custodia Windows delle evidenze

Il launcher rileva l'identificativo della cartella su O: durante la preparazione. Dopo la pubblicazione, il supervisore riapre e trattiene la catena delle directory e i tre file con handle Windows che condividono la sola lettura. Riconosce la stessa cartella, rifiuta i reparse point e richiede file regolari con un solo link, sullo stesso volume e con dimensioni entro i limiti. Le riletture usano gli stessi handle. I metodi read_receipt e read_pjsr_log si collegano al supervisore di verifica incrociata.

Il collaudo ha usato file temporanei su O: e un secondo processo Windows. Ha verificato il rifiuto di scrittura ed eliminazione durante la custodia, di un writer ancora attivo, dei file mancanti, vuoti, troppo grandi o con hard link, e della cartella sostituita. Dopo la chiusura degli handle la scrittura era di nuovo disponibile.

La custodia protegge la finestra temporale del controllo. La provenienza del contenuto si verifica tramite i binding R4, il certificato della trascrizione, la ricevuta numerica e l'osservazione della finestra. Restano da collegare e collaudare i callback Windows del supervisore completo e la persistenza finale. Nessun accesso al registro canonico e nessuna esecuzione PixInsight durante il test.
