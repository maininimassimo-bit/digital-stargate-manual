# BKL-046 · Verifica SPFC attraverso una pipe Windows reale

Un testimone Qt ha inviato la richiesta SPFC sulla pipe locale Windows. Il controller ha verificato l’identità Win32 del client, ha mantenuto lo XISF sotto custodia NTFS e ha applicato il decoder e i FITS congelati prima di rispondere. Il testimone ha ricevuto l’attestazione per tutti gli 8.376.324 campioni di Orione e per le 1.089 coordinate WCS. Il prodotto con campioni negativi azzerati ha ricevuto zero byte di attestazione. Lo stesso vale per il prodotto M20 presentato come Orione. Il controller ha respinto la ripetizione del tentativo nei due casi.

Gli XISF sono prodotti sintetici derivati dai due FITS reali. Il trasporto, il processo Qt, la verifica del PID e la custodia dei file sono reali. La validità del contesto di esecuzione è quella di una fixture. Il risultato qualifica il passaggio SPFC su tale canale e lascia aperta la replica firmata completa.

Separatamente, il coordinatore R4 esatto è stato eseguito contro una directory nuova di replica, mantenendo lo scanner reale. Ha rifiutato la prenotazione con PIXINSIGHT_ALREADY_PRESENT_NO_ADOPTION. In quell’intervallo il file canonico active.json ha conservato gli stessi byte. Nessuna ammissione canonica e nessun nuovo avvio PixInsight.

Riproduzione con Python 3.12. Passare a pipe.py una cartella di uscita vuota, il percorso dei pacchetti Astropy e NumPy, la radice dell’archivio H: e la radice O:. Le dipendenze operative e il precedente collaudo sono verificati con SHA-256 prima dell’uso.
