# NGC288 · Legame del testimone FITS alla prenotazione R4

Il modulo collega l'operazione candidata, l'archivio della sonda e le impronte del piano e dello script al frame R4 già autenticato dal processo padre. Verifica i record attivo, acquisito e originale, oltre a sessione, PID e ora di creazione del processo individuato tramite l'handle originale. Il ticket delimita la sola lettura dei FITS.

Due esecuzioni hanno prodotto rapporti identici. I dieci casi respinti includono una modifica della sessione Windows, un processo riutilizzato o già terminato, byte estranei al pacchetto, un ticket alterato e l'uso del record MARS canonico come prenotazione del test. Il test ha riletto il record canonico senza modificarlo.

Il modulo verifica l'evidenza ricevuta. L'integrazione con il processo padre deve ancora fornire un frame autentico, legare l'handle reale e acquisire la console della sessione ammessa. Nessun avvio PixInsight o richiesta di ammissione.
