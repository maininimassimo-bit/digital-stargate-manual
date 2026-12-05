# BKL-046 · Verifica del prodotto SPFC prima di MGC

Il callback candidato fissa il decoder XISF e i due FITS del piano DECam tramite SHA-256. Conserva in memoria i byte originali verificati e li confronta con il prodotto ricevuto dalla custodia. Il riscontro richiede 8.376.324 campioni uguali, verifica il segno degli zeri e controlla epoca, CCD, filtro e 1.089 coordinate del WCS ricostruito dalle keyword FITS.

Il collaudo ha usato il controller SPFC e la custodia NTFS del candidato con un trasporto simulato. Il prodotto sintetico Orion invariato ha ricevuto il riscontro entro 0,30 s su questa VM, con limite di 2 s. Un prodotto Orion con tutti i campioni negativi portati a zero aveva una nuova impronta valida ma è stato respinto con XISF_PIXELS_CHANGED. Passare M20 come prodotto di Orione ha causato XISF_OBSERVATION_METADATA. Per entrambi gli errori il controller ha omesso il riscontro e respinto un secondo tentativo. Il prodotto M20 corretto ha passato la verifica diretta del callback.

I due XISF conformi sono sintetici. Il callback è disponibile come componente separato per l’integrazione nel processo padre effettivo. Il collaudo non ha esercitato un trasferimento da una finestra PixInsight o un’ammissione R4. La presenza delle keyword FITS non attesta la soluzione astrometrica interna di PixInsight.

Per riprodurre, usare Python 3.12 con Astropy 7.2.0 e NumPy 2.3.5. Eseguire collauda.py rendendo importabile la sua cartella e passare la cartella di uscita, i pacchetti, la radice dell’archivio H: e la radice O: che contiene custodia e decoder fissati per hash.
