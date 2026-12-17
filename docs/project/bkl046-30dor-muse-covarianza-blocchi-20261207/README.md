# BKL-046 · Trasferimento della covarianza MUSE su blocchi riservati

Nel cubo ESO di 30 Doradus, 72 aperture non sovrapposte sono valutate in due finestre. Ogni previsione usa la covarianza stimata nel blocco spaziale opposto e nell’altra finestra. Tutte le aperture della griglia hanno superato il requisito di copertura. Il protocollo fissa prima della misura tre ampiezze e tre modelli, per 432 confronti apertura-finestra-ampiezza.

| Apertura | Errore mediano assoluto STAT | Con covarianza spaziale | 90º percentile con covarianza |
| --- | ---: | ---: | ---: |
| 1×1 | 10,4% | 11,7% | 28,8% |
| 3×3 | 37,8% | 22,9% | 53,2% |
| 5×5 | 52,1% | 30,4% | 59,7% |

Il modello spaziale migliora le mediane per 3×3 e 5×5. Per 3×3 il 90º percentile peggiora dal 52,0% al 53,2%. Nessuna combinazione raggiunge entrambe le soglie diagnostiche del protocollo, 10% alla mediana e 25% al 90º percentile. Il trasferimento riguarda un solo cubo e può risentire di righe deboli o residui del cielo. Il controllo lascia aperto NOISE_FLUX/3.

Per riprodurre, eseguire `verifica.py` con il runtime NumPy/Astropy, il FITS ESO `ADP.2016-07-14T14-17-17.826`, `protocollo.json` e il nuovo percorso del rapporto. Due riletture dello stesso cubo hanno prodotto ricevute identiche.