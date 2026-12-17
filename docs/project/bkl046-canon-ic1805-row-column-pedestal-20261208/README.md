# BKL-046 · Controllo indipendente del fondo di riga e colonna su Canon EOS 40D

Il controllo usa otto coppie cronologiche di flat RAW indipendenti dall'ASI2600MC, a ISO 100 e 2,5 s. Il riquadro di verifica resta escluso dal calcolo del fondo. La maschera e la varianza sono calcolate senza usare la coppia verificata. Ciascun metodo è valutato sulle stesse somme. Le 2.340 righe storiche delle pose non illuminate ISO 800 sono riprodotte e restano controlli di configurazione distinta.

| Flat, fase a mezzo pixel sui due assi | Quota oltre 1,96 sigma |
| --- | ---: |
| Senza fondo predetto | 72,31% |
| Tutti gli altri riquadri | 5,34% |
| Stessa riga del sensore | 5,47% |
| Stessa colonna del sensore | 5,08% |

La colonna dà una quota leggermente più bassa rispetto alla stima con tutti gli altri riquadri in tutte e otto le coppie. Il vantaggio della stessa riga osservato sull'ASI2600MC non si ripete in questa serie. La diversa ripresa non isola l'effetto della camera da quello dell'illuminazione, delle impostazioni o della sequenza. Le misure usano un solo livello illuminato e riusano i medesimi originali per riquadri, parità e fasi. Il controllo non qualifica guadagno, dose o copertura nominale del 95%.

Le due esecuzioni dagli stessi ingressi coincidono byte per byte. Per riprodurre usare misura.py con runtime NumPy, kit Canon IC1805, directory runtime VC verificata, kit del rumore Canon a coppie escluse, rapporto riga/colonna ASI2600MC e nuovo output. I protocolli verificano i file di origine. Nessuna prova QHY695A o PixInsight.