# BKL-046 · Collaudo del preflight G191B2B con il custode R4

Due esecuzioni su DSG-Shared hanno prodotto lo stesso rapporto. Il collaudo carica per SHA-256 il codice R4 installato, usa un registro isolato e attende LEASE_READY dal custode. Il launcher verifica il soggetto archiviato, l'eseguibile installato e la prenotazione viva, usando chiavi di prova effimere.

La chiusura del canale senza identificazione del processo originale lascia la prenotazione trattenuta nella replica. Un secondo custode la rifiuta. Il registro canonico è rimasto invariato, senza richiesta di ammissione canonica o avvio di PixInsight. L'esecuzione nativa e la validazione scientifica G191B2B restano da verificare.

Il primo tentativo non caricava i moduli Node via UNC perché la risoluzione di package.json falliva. Il collaudo ripetuto ha usato copie locali dei moduli con impronte verificate. [Contratto di ingresso](../g191b2b-ingresso-launcher-20261203/README.md)
