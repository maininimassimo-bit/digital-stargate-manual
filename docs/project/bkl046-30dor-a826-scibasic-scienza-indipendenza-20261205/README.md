# BKL-046 · Calibrazione di base A826 prima del modello del cielo

La prova ha eseguito due volte muse_scibasic con MUSE 2.8.7 sul grezzo reale MUSE.2014-08-19T09:10:05.503, IFU 24. Le liste SOF differivano soltanto per SKY_LINES e SKY_CONTINUUM. La variante di controllo conteneva i due prodotti diagnostici del pilota, senza attribuire loro validità scientifica.

Entrambe le invocazioni hanno restituito codice zero. La rilettura ha verificato l'archivio trasferito e gli SHA-256 dei singoli FITS. Le undici estensioni confrontate sono identiche byte per byte, inclusi i dati, la varianza, le maschere di qualità e la tabella di flat. Coincidono inoltre le intestazioni scientifiche selezionate per WCS, unità di misura, tempo di esposizione e metadati ESO.

Il risultato qualifica l'anticipo della calibrazione di base con questo runtime e fissa il riscontro della prova appaiata. La prova copre un IFU della prima posa. La ricostruzione delle quattro pose integrali e il confronto con il cubo storico restano aperti. Il guest per le quattro calibrazioni ha avviato la lettura del pacchetto da 17 ingressi con due esecutori. muse_scipost attende il modello del cielo integrale convergente.

[Pacchetto delle quattro pose](../bkl046-30dor-a826-scibasic-quattro-pose-20261205/README.md)
