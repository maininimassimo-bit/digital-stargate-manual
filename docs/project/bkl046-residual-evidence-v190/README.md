# BKL-046 · Consegna all'helper dopo l'avvio PJSR

Il bootstrap PJSR v2 avvia l'helper con un nonce specifico e attende la consegna del supervisore. Prima del frame zero confronta PID, nonce, prenotazione, descrittore e generazione con quelli del lancio. Il client pipe rilegge poi il digest della consegna dall'endpoint. La ricevuta PJSR incorpora l'identità del padre e dell'helper, il digest dell'annuncio e della consegna, la generazione, il digest dei 12 byte e l'uscita a zero dell'helper.

Due esecuzioni con API PJSR simulate e scrittura reale su disco hanno prodotto lo stesso rapporto. Il caso valido ha scritto soltanto layout.f32le. Helper estraneo, consegna mancante, nonce precedente e prenotazione estranea sono stati respinti prima di ogni frame pipe. Tutti i 12 scenari hanno registrato zero chiamate a DrizzleIntegration.

Il supervisore di produzione deve implementare awaitHelperHandoff usando il verificatore Windows del checkpoint precedente, pubblicare la consegna e verificare la ricevuta terminale prima della chiusura ordinaria. La prova configurata su PixInsight richiede la revisione del launcher completo e l'ammissione R4.
