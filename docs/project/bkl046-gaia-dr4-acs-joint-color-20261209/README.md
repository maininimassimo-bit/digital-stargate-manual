# BKL-046 | Confronto congiunto dei colori Gaia DR4 e ACS

I tre rapporti ACS della prova sui due standard Gaia contengono due colori indipendenti. Il controllo usa la covarianza formale dei tre flussi integrati su dodici pose e ricalcola la distanza congiunta scegliendo tutte e tre le possibili coppie di rapporti logaritmici. Il risultato è invariante alla scelta della coppia. Per ciascuna stella, 200.000 simulazioni gaussiane dei flussi verificano l'approssimazione lineare.

| Sorgente | Chi quadrato con 2 gradi di libertà | Probabilità di coda formale | Monte Carlo |
| --- | ---: | ---: | ---: |
| GD71 | 8,052 | 0,01785 | 0,01819 |
| GD153 | 2,782 | 0,24887 | 0,24862 |

GD71 mostra una discrepanza congiunta maggiore di GD153 nelle ipotesi del test. La probabilità è condizionata alla covarianza osservativa Gaia e al modello trattato come fisso. Restano da propagare le incertezze CALSPEC e del modello, le sistematiche delle bande ACS e la dipendenza fra sorgenti. I dati Gaia provengono da ESA e sono elaborati da DPAC. [Covarianza di partenza](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/eda5d477b245f57b8dffb40f8428bc4e98c28bca)

Due esecuzioni hanno prodotto lo stesso JSON. Riprodurre con misura.py COVARIANZA MODELLO OSSERVATO USCITA, usando i tre rapporti fissati in misura.py e il runtime ACS con OPENBLAS_NUM_THREADS=1.