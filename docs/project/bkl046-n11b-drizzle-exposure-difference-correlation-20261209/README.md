# BKL-046 | Correlazione spaziale nelle differenze di pose ACS di N11B

Otto FLC ACS/WFC costituiscono quattro coppie di esposizioni distinte, una per banda e visita. Per ciascuno dei tre ritagli, le due immagini di ogni coppia sono proiettate singolarmente con lo stesso motore Drizzle e la geometria Gaia già archiviata. I report di partenza sono riprodotti byte per byte dopo la misura. L'analisi sottrae i due tassi e rimuove un piano dall'anello tra 0,55″ e 0,70″, limitandosi ai pixel validi in entrambe le immagini.

Mediana della correlazione di Pearson a **0,05″** di distanza angolare, su 12 misure per combinazione.

| Scala di uscita | Pixfrac | Orizzontale | Verticale |
| --- | ---: | ---: | ---: |
| 0,025″/pixel | 0,7 | −0,012 | +0,022 |
| 0,025″/pixel | 1,0 | +0,073 | +0,092 |
| 0,05″/pixel | 0,7 | +0,090 | +0,136 |
| 0,05″/pixel | 1,0 | +0,179 | +0,248 |

A questa distanza, il passaggio da pixfrac 0,7 a 1,0 è associato a una correlazione maggiore in tutti i 12 confronti appaiati per ciascuna direzione e scala. A 0,10″ il quadro cambia. Per esempio, con scala 0,05″/pixel e pixfrac 1,0, le mediane scendono rispettivamente a −0,132 e −0,008.

I confronti riusano quattro coppie in tre ritagli. La maschera comune è fissata fra esposizioni all'interno di ciascuna configurazione e varia tra configurazioni. Per il confronto isolato di pixfrac serve quindi anche l'intersezione fra le due configurazioni. Le differenze possono includere residui di registrazione, PSF e struttura del cielo oltre al rumore. Il risultato misura la correlazione residua nel campione osservato e lascia aperte la covarianza propria del rivelatore, l'incertezza delle aperture su più campi e la prova nativa con PixInsight.

Riproduzione con `python -I -S -B misura.py BASELINE_DQ PIANO_ERR RUNTIME_ASTROPY RUNTIME_DRIZZLE ARCHIVIO OUTPUT.json`. Le due esecuzioni hanno prodotto lo stesso JSON.