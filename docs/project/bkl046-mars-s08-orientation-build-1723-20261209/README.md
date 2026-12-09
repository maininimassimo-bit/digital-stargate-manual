# BKL-046 | Geometria MARS s08 e confronto PixInsight 1723

Il controllo usa i FITS ZTF codificati di Orion e M20 vincolati dal soggetto canonico della sonda di orientamento. Verifica le impronte del soggetto, del piano, dei due FITS, del binario PixInsight e del file MARS DR2 s08. Le 363 tessere TAN nelle cinque bande sono lette dai metadati. I reticoli 33×33, 129×129 e 257×257 includono i bordi. I cinque punti WCS del piano per ciascun FITS coincidono con le coordinate precalcolate.

| Campo | Punti coperti in tutte le bande, reticolo 257×257 | Punti WCS del piano coperti |
| --- | ---: | ---: |
| Orion | 66.049 su 66.049 | 5 su 5 |
| M20 | 0 su 66.049 | 0 su 5 |

Orion è il caso geometricamente positivo per s08. M20 è il controllo negativo per questo file e richiede un riferimento separato per una prova MGC scientifica. Il controllo riguarda la proiezione geometrica dei metadati e non decodifica l'atlante. Due esecuzioni hanno prodotto lo stesso JSON. [MARS DR2 e MultiscaleGradientCorrection](https://pixinsight.net/dev/index.php?articles/mars-dr2.18/)

La build PixInsight 1723 introduce Gaia DR4/SP per SpectrophotometricFluxCalibration quando il database è disponibile. L'eseguibile installato coincide ancora con l'impronta del piano che identifica la build 1719. Il protocollo propone due confronti separati: prima 1719 e 1723 con lo stesso DR3/SP, poi DR3/SP e DR4/SP a build 1723 fissa. Ogni prova dovrà dimostrare la release effettivamente usata e conservare hash dei moduli, selezione stellare, coefficienti di calibrazione e ricevute. La build 1723 richiede un proprio pacchetto qualificato e una nuova ammissione per le eventuali prove native. [Note ufficiali della build 1723](https://pixinsight.net/dev/index.php?articles/pixinsight-1-9-6-build-1723-released.35/)

Per riprodurre, eseguire verifica.py con il runtime ACS e gli argomenti VERIFICATORE_TESSERE VERIFICATORE_RETICOLO CATALOGO PIANO SOGGETTO ESEGUIBILE USCITA. I pin sono riportati nel codice e nel protocollo.