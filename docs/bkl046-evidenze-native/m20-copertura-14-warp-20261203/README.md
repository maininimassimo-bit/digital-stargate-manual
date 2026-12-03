# BKL-046 · M20, copertura delle quattordici esposizioni singole Pan-STARRS1

Verifica delle cinque esposizioni singole escluse dal filtro preliminare sull'intersezione delle quattro esposizioni DECam. Per ogni notte DECam si mantengono i campioni validi in RAW e InstCal di entrambe le esposizioni e si richiedono quattro vicini FITS finiti in Pan-STARRS1. La soglia resta di otto campioni per sottotessera e otto sottotessere comuni al centro e alla zona periferica.

| MJD Pan-STARRS1 | Massimo in [0,1] | Massimo in [1,1] |
| --- | ---: | ---: |
| 56068.50457 | 2 | 3 |
| 56175.25006 | 0 | 0 |
| 56175.25986 | 0 | 0 |
| 56532.28205 | 5 | 6 |
| 56532.29196 | 5 | 7 |

I conteggi coincidono nelle due notti DECam. Sono limiti superiori perché l'applicazione delle ulteriori maschere Pan-STARRS1 e dei vincoli SkyMapper può solo ridurre il supporto sullo stesso reticolo. Il confronto per notte già pubblicato ha sottoposto le altre nove esposizioni al filtro completo. Nessuna delle quattordici esposizioni singole censite soddisfa quindi il criterio di copertura nelle due zone selezionate. Lo stack supera la soglia ma aggrega più epoche. Rimane aperta la replica indipendente per singola esposizione.

Per riprodurre, passare a verifica.py il runtime Python con Astropy e NumPy, una cartella di uscita, il file punti-per-notte.json e la cartella con copertura-rimanente.json e i FITS. Lo script verifica le impronte del file dei punti, dell'indice e di tutti i quindici FITS usati.
