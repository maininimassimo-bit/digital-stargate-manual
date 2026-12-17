# BKL-046 | Cattura nella stessa sessione Windows prima di R4

La candidata v9 limita le richieste Computer Use in corso. Il rilascio del budget interrompe l'attesa e blocca l'accettazione di risultati tardivi. Il preflight cattura due volte la console e la finestra di un testimone con nonce nuovo e confronta sessione, PID e HWND. Il launcher richiede l'attestazione firmata prima di entrare nel coordinatore.

Con il punto di ingresso e le scadenze operative, la firma del preflight nella sessione 2 precede di 452 ms l'acquisizione nel registro isolato. Il testimone Qt si è chiuso regolarmente e il registro di prova ha rilasciato. Il backend che elenca finestre ma rifiuta la cattura si è fermato prima dell'acquisizione. Il registro, le chiavi e l'inventario sono di prova. Il rapporto è stato riprodotto dai file archiviati su H.

Rilette 81 impronte sorgente e otto installate per ciascun piano e 2.288 file del testimone Qt. Riesame ARB richiesto. Nessuna ammissione canonica e nessun avvio PixInsight. Restano aperte le due qualifiche console native e Gaia 221.
