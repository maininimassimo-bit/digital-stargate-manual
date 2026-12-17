# BKL-046 · SMP31 · Dipendenza dal riferimento di confronto

Si mantengono le 17 ricostruzioni delle otto pose da 800 s. Per
ogni posa lunga, il riferimento alternativo è la media di tre o
quattro pose da 30 s che non hanno contribuito al suo recupero.
Gli ingressi che non superano la calibrazione stellare sono
registrati nel JSON. Entrambi i riferimenti vengono confrontati sul
medesimo supporto e alla medesima PSF circolare, FWHM circa 1,69 arcsec.
La posa da 590,7106 s stabilisce ancora la griglia, ma il segnale
dei suoi pixel non entra nel riferimento alternativo. Le 51 misure
integrate originarie sono riprodotte entro 1e-12.

Entro 2,5 arcsec:

| Metrica | Riferimento da 590,7 s | Pose brevi escluse dal recupero |
| --- | ---: | ---: |
| Coseno mediano tra residui di pose lunghe | 0,989 | 0,598 |
| Coseno mediano dopo sottrazione delle medie radiali | 0,980 | 0,799 |
| Quota condivisa del residuo quadratico, prima della sottrazione | 96,1% | 59,5% |
| Area con lo stesso segno in tutte le pose, prima della sottrazione | 76,1% | 22,9% |

Il residuo RMS riferito alle pose brevi è tra il 21,5% e il 56,8%
di quello riferito alla posa da 590,7 s, confrontando la stessa
ricostruzione. Il cambio di riferimento modifica sia l'ampiezza
sia la coerenza del residuo. Questo identifica una dipendenza dal
riferimento, senza attribuirla a una causa fisica specifica.

Alcune pose brevi sono riusate tra gruppi. Le pose brevi escluse
sono indipendenti dalla singola ricostruzione come immagini,
ma condividono la calibrazione stellare e il regime di esposizione
breve. La prova non rende disponibile un riferimento nativo
non saturo della stessa posa da 800 s.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
6bb807b6e64fdb84876fbc0eb272fc1efe41499f23c4ef787685c365269e4cce.
