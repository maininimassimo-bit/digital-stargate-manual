# BKL-046 | Pixfrac con supporto identico nei residui ACS di N11B

Il controllo ripete le differenze fra pose già misurate e restringe entrambi i valori di pixfrac ai pixel validi in tutte e quattro le proiezioni di ogni coppia. Per lo stesso campo, griglia e distanza i due residui usano gli stessi pixel, lo stesso disegno del piano e le stesse coppie di vicini. L'anello comune contiene 872–917 pixel alla scala 0,025″/pixel e 229–236 pixel alla scala 0,05″/pixel. [Controllo precedente e ingressi congelati](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ca1fb55827b38b1959359f7bcf86349de500d789)

| Scala | Distanza angolare | Direzione | Aumenti della correlazione su 12 misure | Differenza mediana di Pearson, pixfrac 1,0 meno 0,7 |
| --- | --- | --- | ---: | ---: |
| 0,025″/pixel | 0,05″ | Orizzontale | 12 | +0,058 |
| 0,025″/pixel | 0,05″ | Verticale | 12 | +0,057 |
| 0,05″/pixel | 0,05″ | Orizzontale | 12 | +0,090 |
| 0,05″/pixel | 0,05″ | Verticale | 12 | +0,101 |
| 0,025″/pixel | 0,10″ | Orizzontale / verticale | 3 / 5 | −0,012 / −0,007 |
| 0,05″/pixel | 0,10″ | Orizzontale / verticale | 2 / 5 | −0,016 / −0,004 |

Il risultato a 0,05″ persiste eliminando le differenze di copertura. La semivarianza diminuisce con pixfrac 1,0 in tutte le combinazioni misurate a entrambe le distanze. A 0,10″ la correlazione cresce solo in una parte delle misure: la semivarianza e la correlazione normalizzata descrivono proprietà diverse.

Il campione riusa quattro coppie di pose in tre ritagli. La prova tiene fissi il campo, la geometria e il supporto nel confronto, mentre i residui includono possibili contributi di registrazione, PSF e struttura del cielo. Restano aperti la covarianza propria del rivelatore, l'incertezza su campi esterni e il confronto con PixInsight.

Riproduzione con `python -I -S -B misura.py RISCONTRO_PRECEDENTE BASELINE_DQ PIANO_ERR RUNTIME_ASTROPY RUNTIME_DRIZZLE ARCHIVIO OUTPUT.json`. Il programma riproduce byte per byte il riscontro precedente prima di scrivere il nuovo. Due esecuzioni hanno prodotto lo stesso nuovo JSON.