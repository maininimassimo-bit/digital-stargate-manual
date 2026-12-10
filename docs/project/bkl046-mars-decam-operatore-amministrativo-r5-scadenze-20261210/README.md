# Controllore e operatore amministrativo DECam R5

Il controllore richiama l'avvio aggiornato del firmatario e consegna lo stesso mandato e passaggio di custodia al dispatcher operatore. Prima di consegnare o avviare, l'operatore verifica il manifest `3a48755453cb0d939bd313646219ebfd9e3f2ca9897c018693824fb448a904ce` e tutti i suoi file. Installazione, consegna e avvio usano la stessa osservazione HTTPS dell'attestazione pubblica del firmatario. L'operatore ricontrolla anche l'identità dei processi chiamanti durante l'attivazione.

Su DSG‑Shared, la replica NTFS ha verificato 51 file e i diritti del token ristretto. Ha respinto il manifest e il dispatcher storici e una modifica al budget nativo. Il collaudo del controllore ha rifiutato un'iscrizione diversa, il tempo di creazione del processo alterato e un chiamante FD3 difforme. Ha esercitato la sequenza di emissione del mandato e consegna all'operatore con chiamate SCM simulate.

Restano da collegare l'invocazione supportata del controllore, il manifest dell'intera composizione e la verifica a livello di composizione sul lato privilegiato. Nessun servizio di produzione è stato avviato. Nessuna richiesta di ammissione R4 e nessun avvio di PixInsight.
