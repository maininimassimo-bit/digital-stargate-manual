# BKL-046 — Collaudo Node e R4 v600

Su DSG-Shared, Node ha avviato il padre Python originale e il custode R4. Il padre ha trasmesso PID e FILETIME via FD3 e ha atteso il messaggio di continuazione prima di creare il testimone. I file active, acquired, original e released sono quelli generati dal coordinatore nell'area di prova O:. Sono stati usati il codice installato del coordinatore e quello dell'adattatore senza modificarli. Il banco indirizza esclusivamente il processo custode verso il registro di prova.

Il caso completo ha emesso una ricevuta di rilascio. Il padre con uscita 7 e la custodia parziale hanno mantenuto le rispettive prenotazioni di prova, senza ricevuta di rilascio. Il conteggio dei reperti era fornito dal test. Nessun avvio PixInsight e nessuna richiesta di ammissione di produzione.

Il banco chiude esplicitamente lo stdin del custode sul percorso di errore successivo a ORIGINAL_BOUND. L'adattatore installato non espone ancora una chiusura esplicita di quel canale al chiamante. Prima di qualificare il launcher, serve rendere verificabile la fine del custode anche in quel percorso, conservando la prenotazione e senza inviare RELEASE.
