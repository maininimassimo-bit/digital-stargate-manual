# BKL-046 · regressione R18 R2 su pipe Windows

Su DSG-Shared, il banco ha eseguito l'adattatore R18 R2 identificato
dall'impronta del soggetto comune revisionato. Il processo testimone
usa pipe vere di Windows su stdin, stdout e stderr. Il padre originale
è rappresentato da un doppio di test. Il banco sostituisce soltanto
l'avvio del custode e registra i comandi alla scrittura.

Il controllo positivo ha completato BIND_ORIGINAL e RELEASE. Chiudendo
il lato di lettura prima di BIND_ORIGINAL, l'adattatore ha restituito
l'EPIPE originale e ha inviato un solo comando. Chiudendolo dopo il bind,
il primo RELEASE ha restituito EPIPE. Una seconda richiesta di rilascio
ha restituito lo stesso errore senza scrivere un altro comando. I
testimoni vengono chiusi dal banco e i due rapporti sono identici.

Il risultato verifica la gestione dell'interruzione sulla pipe reale.
La stazione privata con broker elevato e token ristretto richiede il
collaudo diagnostico separato già revisionato. Il banco non apre il
registro canonico, non richiede ammissione e non avvia PixInsight.

Per riprodurre, eseguire `collauda.cjs` con il Node fissato su DSG-Shared.
Tenere `testimone.py` accanto al banco e l'adattatore esatto nel percorso
della candidata R18 R2. Il banco verifica le impronte di entrambi gli
interpreti e dell'adattatore.
