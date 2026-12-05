# BKL-046 · Invio della richiesta SPFC dal produttore PJSR

Il produttore candidato invia sulla stessa pipe la richiesta di verifica dello XISF appena salvato. Prima di procedere controlla la SHA-256 della richiesta, il campo, le impronte del FITS e dello XISF, il numero di campioni e la tolleranza WCS. La risposta finale deve riportare la stessa dimensione e la stessa SHA-256 dello XISF già verificato.

Due repliche con API PJSR e operazioni scientifiche simulate hanno esercitato Orion e M20 sulla stessa pipe. Impronta della richiesta errata, WCS fuori soglia e lettura incompleta hanno impedito MGC. Una dimensione cambiata nella risposta finale ha impedito l’attestazione, anche dopo MGC simulato.

Il controllo utilizza i callback esistenti per le operazioni native. Restano da qualificare la custodia effettiva del file salvato, la pubblicazione nativa delle risposte e la classe File sulla build installata. Nessuna ammissione canonica e nessuna chiusura scientifica.
