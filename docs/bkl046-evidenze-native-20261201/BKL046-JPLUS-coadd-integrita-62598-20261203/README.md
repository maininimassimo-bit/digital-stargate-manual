# BKL-046 · Provenienza dei pixel J-PLUS DR2 nel campo 62598

I quattro coadd scientifici e le quattro mappe di peso complete sono stati recuperati da SIAP in formato FITS compresso e verificati per SHA-256. Per ogni file, CHECKSUM e DATASUM sono validi sia nell'HDU primario sia nell'estensione compressa.

Per ciascuno dei sedici ritagli già usati nella fotometria, si verifica che il WCS sia una traslazione intera del WCS dell'immagine originale. Tutti i 6.084 campioni di ogni ritaglio coincidono con la regione corrispondente nel file completo. Il confronto include 48.672 campioni scientifici e 48.672 campioni delle mappe di peso. Non è stato applicato alcun ricampionamento.

Gli otto ritagli scientifici conservano le schede CHECKSUM e DATASUM dell'immagine scientifica completa. Quelle schede non sono valide sui ritagli perché si riferiscono all'immagine intera. Le mappe di peso ritagliate non contengono le due schede. I file FITS ricevuti sono conservati nei loro byte originali su H:.

Riprodurre con Python 3.12, Astropy e NumPy. Eseguire verifica.py DIRECTORY_COADD DIRECTORY_RITAGLI DIRECTORY_PACCHETTI. scarica.py può riscaricare le immagini in una nuova directory indicando science o weight e le bande J0378, J0395, gSDSS, rSDSS. I manifest congelati identificano il file e l'impronta di riferimento.

Il riscontro consolida la provenienza dei pixel per il confronto precedente. Restano aperti la verifica fotometrica su altre osservazioni e gli esiti nativi PixInsight. [Servizio SIAP CEFCA J-PLUS DR2](https://archive.cefca.es/catalogues/jplus-dr2/vo_services.html).
