# BKL-046 · Ingresso riproducibile DECam con engine v8

L’assemblatore rilegge due ZIP e otto moduli con impronta fissata, produce la libreria da 14 sorgenti e la abbina ai riferimenti del tentativo. I riferimenti comprendono campo, FITS, percorso di lavoro, slot Orion/M20, ampiezza della risposta già fissata nel trasporto, identità del genitore e prenotazione R4.

Due repliche hanno prodotto gli stessi byte. Il collaudo ha controllato la sintassi JavaScript con Node, verificato il passaggio del FILETIME senza perdita di precisione e respinto un sorgente modificato, una SHA-256 di libreria errata, l’uscita M20 scambiata con quella Orion e una prenotazione difforme.

La libreria ha l’unica direttiva #engine v8, mentre il binding del collaudo è sintetico e non è autorizzato per PixInsight. Restano da congelare il piano operativo, la configurazione Gaia e XSPD del profilo isolato e il launcher padre, e da sottoporli a revisione prima dell’ammissione R4.
