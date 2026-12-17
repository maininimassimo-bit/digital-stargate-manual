# BKL-046 · Candidata per i checksum del testimone FITS

La candidata riceve i byte e il digest del FITS grezzo. Genera un nuovo flusso con CHECKSUM e DATASUM solo se entrambe le card mancano. Verifica che le altre card e i blocchi dati siano identici. Due esecuzioni sul testimone producono gli stessi byte. Il verificatore MARS già fissato accetta la copia e rifiuta ancora una WCS alterata dopo il ricalcolo dei checksum.

Per ripetere il collaudo, passare a collauda.py quattro argomenti in ordine. La directory del runtime Astropy, il verificatore verifica.py del fascicolo, la directory del testimone e sigillo.py. Il test usa copie temporanee e rilegge l'originale. [Verifica statica del writer](../mars-fits-checksum-modulo-20261203/README.md)

La candidata è offline. Prima di un eventuale uso serve una revisione del collegamento fra ricevuta del produttore originale, digest del FITS grezzo e digest della copia. La prova d'esportazione richiede l'ammissione R4.
