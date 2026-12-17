# Cause di perdita di supporto nelle maschere M20

Il controllo usa le stesse quattro immagini e maschere a 1800 arcosecondi e le stesse stelle appaiate. Riproduce le esclusioni dovute ai pixel nell'apertura e nell'anello di fondo per guardie di raggio 1 e 2 pixel. I bit 1 e 11 individuano rispettivamente pixel associati a una rilevazione SExtractor e alla posizione di una sorgente rilevata tramite PSF. [Definizioni delle maschere ZTF, sezione 10.3](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=78)

| Coppia | Guardia | Aperture incomplete | Fondo insufficiente | Supporto superato |
| --- | ---: | ---: | ---: | ---: |
| 2018-06-19 / 2018-06-22 | 1 | 0 | 24 | 41 |
| 2018-06-19 / 2018-06-22 | 2 | 0 | 54 | 11 |
| 2018-07-08 / 2018-07-09 | 1 | 0 | 26 | 35 |
| 2018-07-08 / 2018-07-09 | 2 | 0 | 54 | 7 |

Il bit 1 contribuisce a tutte le esclusioni per fondo insufficiente. Con la guardia di 2 pixel, il controllo ipotetico in cui si omette soltanto quel bit farebbe superare il criterio geometrico a 44 sorgenti della prima coppia e 50 della seconda. Questo indica dipendenza dalla maschera delle sorgenti vicine. Il controllo non calcola fotometria sui pixel riammessi, e l'ammissione reale continua a richiedere la maschera originale.

Per riprodurre usare i dossier del controllo M20 a 1800 arcosecondi e a raggio 2. Passare alla riga di comando la radice dei dossier e un file di uscita nuovo. Le due esecuzioni hanno prodotto lo stesso SHA-256 e59eb117923212423f63e56d26bc6c4eb80922bfbc8bd6ebe575dda79816b3bd.
