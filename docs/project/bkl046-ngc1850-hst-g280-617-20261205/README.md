# NGC 1850, controllo geometrico del grism HST G280 per 617

Il programma HST 11923 contiene la posa G280 di 600 s IBCH01VHQ e la posa diretta F606W G280-REF IBCH01VGQ immediatamente precedente. Gli inizi distano circa 118 s. Entrambe sono subarray del chip UVIS1 con lo stesso offset LTV. La posizione astrometrica propagata e associata al picco nell'immagine diretta. Il controllo valuta le soluzioni del grism nel sistema del chip intero e riporta il risultato nel subarray. I coefficienti di traccia e dispersione dei due ordini primi coincidono tra le due fonti archiviate. [Calibrazioni G280 STScI](https://www.stsci.edu/hst/instrumentation/wfc3/documentation/grism-resources/wfc3-g280-calibrations) ? [File GRISM_WFC3 fissati](https://github.com/npirzkal/GRISM_WFC3/tree/5b2801e88eb663d3b1f3528677b6392a0da1ab96/UVIS)

- L'ordine +1 pone H-beta a x = -19,6 pixel nel subarray e H-alfa a x = -143. Entrambi sono fuori dall'immagine.
- L'ordine -1 pone H-beta intorno a (645,9, 232,7) e H-alfa intorno a (760,1, 224,8), su silicio acquisito. Nella finestra diagnostica a H-beta sono validi 6 pixel centrali su 15. Il segnale misurato in quella finestra comprende il campo circostante.
- La traccia +1 prevista di un'altra sorgente della posa F606W passa entro 0,21 pixel da H-beta nell'ordine -1 di 617, a una diversa lunghezza d'onda dell'altra sorgente, circa 2630 A. Questo e un incrocio geometrico, senza stima del flusso contaminante. Il controllo usa fino a 360 picchi di luminosita della posa diretta e i soli primi ordini.

Il grism e della stessa giornata delle immagini HST nelle bande Balmer. L'unico ordine primo con copertura richiede un modello di contaminazione, pixel di qualita e una verifica del tracciato effettivo prima di estrarre uno spettro. Il campionamento del G280 limita anche la risoluzione di H-beta. [Manuale G280](https://hst-docs.stsci.edu/wfc3ihb/chapter-8-slitless-spectroscopy-with-wfc3/8-2-slitless-spectroscopy-with-the-uvis-g280-grism)

I FITS originali sono archiviati su H. Due esecuzioni hanno prodotto lo stesso rapporto, SHA-256 4367454e2789654fe5590e8b9526a227743dd205b03a766e08af0cd90f57b421. Gli URL dei FITS sono in acquisizione.json. Per riprodurre scaricare anche le due risposte 2021 e UVIS_G280_CCD1_V2.conf dal commit fissato e la configurazione ufficiale [CHIP1 V3.0](https://www.stsci.edu/~WFC3/grism-resources/G280/configuration/WFC3.UVIS.G280.CHIP1.V3.0.conf), con nome incrocio-stsci.txt.

    python -B geometria.py DIRECTORY_FITS_E_CALIBRAZIONI nuovo-riscontro.json
