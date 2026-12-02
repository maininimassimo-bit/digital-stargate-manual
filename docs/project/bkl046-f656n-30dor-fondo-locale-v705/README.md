# BKL-046 · Modelli di fondo locale sulle aperture F656N v705

Sulle stesse esposizioni di 30 Doradus si confrontano un piano pesato da ERR, una superficie quadratica con gli stessi pesi e un piano robusto di Huber. Restano fissi i centroidi, le aree frazionarie, i pixel validi e l'anello di fondo da 7 a 10 pixel. Il modello Huber usa otto aggiornamenti con soglia 1,345 volte la scala robusta dei residui normalizzati per ERR. La sua varianza è propagata condizionando ai pesi finali, quindi non comprende l'incertezza della scelta dei pesi.

Il replay riproduce campioni e metriche v704 prima di confrontare le tre alternative. Il confronto usa un insieme comune per tutti i modelli, con due sorgenti di stima escluse nella prima coppia per flusso non positivo in almeno una variante. Lo zero point di ogni metodo è stimato soltanto in quei blocchi di stima comuni. Le stelle di verifica restano 87 e 89.

| Coppia e modello | Copertura diagonale | Semiampiezza nominale mediana | Mediana assoluta log-flusso | P90 assoluto log-flusso |
| --- | ---: | ---: | ---: | ---: |
| 20 / 27, piano | 42/87 | 0,0512 | 0,0437 | 0,378 |
| 20 / 27, quadratico | 48/87 | 0,0960 | 0,0802 | 0,444 |
| 20 / 27, Huber | 43/87 | 0,0507 | 0,0430 | 0,381 |
| 22 / 26, piano | 52/89 | 0,0500 | 0,0374 | 0,265 |
| 22 / 26, quadratico | 53/89 | 0,1005 | 0,0587 | 0,361 |
| 22 / 26, Huber | 54/89 | 0,0499 | 0,0358 | 0,270 |

Il fondo quadratico aumenta l'incertezza propagata e peggiora sia la mediana sia il P90 degli scarti in log-flusso. Huber cambia poco la dispersione e aumenta la copertura di una o due stelle. Il confronto riguarda soltanto l'estrapolazione locale dall'anello scelto. Firme del fondo sotto l'apertura, geometria astrometrica e profilo della sorgente restano possibili contributi. Nessun modello raggiunge la copertura del 95% nominale.

Passare a fondo.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. I FITS, la mappa di area, la selezione Gaia e i rapporti precedenti sono verificati da SHA-256. Due esecuzioni hanno prodotto JSON identici. Nessuna prova nativa e nessuna chiusura scientifica BKL-046. [Riferimento v704](../bkl046-f656n-30dor-apertura-frazionaria-v704/README.md)
