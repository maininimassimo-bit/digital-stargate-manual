# BKL-046 · Verifica della cronologia FITS QHY695A

L'ingresso del protocollo a più dosi è destinato a fotogrammi originali di una sola camera con configurazione fissa. Il lettore precedente verificava l'ordine dentro ogni coppia. La correzione verifica anche l'intera sequenza di intervalli ricavati da DATE-OBS in UTC ed EXPTIME. Due pose consecutive possono condividere il confine e il controllo funziona con qualunque ordine delle coppie nel manifesto.

Tre casi prima accettati vengono ora respinti con CAMERA_EXPOSURE_OVERLAP. La regressione riproduce un flat sovrapposto a un dark di un'altra sessione, due dark sovrapposti di coppie diverse e due flat con lo stesso istante iniziale. Il confronto con il lettore precedente conferma i risultati identici per intervalli adiacenti, manifesto invertito e dose mancante conservata nel resoconto.

La correzione assume che DATE-OBS rappresenti l'inizio della posa con precisione sufficiente per ordinare gli intervalli. Occorre verificarlo sugli originali QHY695A e sul log sincronizzato del monitor indipendente. Il collaudo usa FITS sintetici e non qualifica il sensore o la sincronizzazione reale.

Con il runtime NumPy/Astropy già installato su DSG-Shared, eseguire in una cartella scrivibile. Il file di destinazione deve essere assente.

    python -I -S -B collauda.py O:/BKL046-ACS-WFC-runtime-7.2.0 . replica.json
