# BKL-046 MARS · Riscontri dei tre ingressi sulla stessa pipe Windows

Il lettore del padre candidato accetta in sequenza il FITS originale di Orion, la variante con gradiente e la variante con gradiente e sorgenti. Per ciascun messaggio confronta operazione, richiesta, prenotazione, sessione, nonce, descrittore, invocazione e le impronte del FITS, dello XISF calibrato e della risposta. Controlla l'ammissione e l'identità del processo originale, compresi il tempo di creazione e il PID attribuito alla connessione da Windows, prima e dopo la lettura. Una risposta alterata o la perdita di ammissione blocca la sequenza.

Su DSG-Shared un processo Qt distinto ha trasmesso i tre riscontri sulla stessa pipe Win32. I sei casi negativi hanno verificato il rifiuto di un braccio scambiato, un FITS scambiato, uno XISF diverso, byte di risposta alterati, ammissione revocata e PID estraneo. Il padre ha respinto anche il replay dopo il completamento.

Il collaudo usa il manifesto congelato, messaggi sintetici e ammissione simulata. Restano da collegare il prodotto in custodia e il produttore PJSR al nuovo formato, poi da qualificare la sequenza dal padre ammesso. [Verifica SPFC dei tre ingressi](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/2d73f19e439fa2d43f8bf975b993a3057d987ffe)
