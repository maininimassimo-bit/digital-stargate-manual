# BKL-046 — Correzione fotometrica su CCD esclusi

Ho stimato un fattore di scala fra le due pose di ciascun campo IGAPS. Per ogni CCD di verifica ho usato soltanto le stelle degli altri CCD. La stima del termine empirico di ripetibilità usa un'ulteriore esclusione a rotazione all'interno della calibrazione. La varianza del fondo dopo la correzione tiene conto della covarianza sulle quattro regioni locali originali.

| Campo | Stelle | Differenza assoluta mediana, prima → dopo la scala | Entro due sigma, fondo corretto | Entro due sigma, fondo + termine empirico |
|---|---:|---:|---:|---:|
| 7299 | 64 | 9,26% → 1,52% | 4 | 51 |
| 7585 | 147 | 5,14% → 1,92% | 10 | 131 |
| 2127 | 326 | 2,39% → 1,96% | 27 | 283 |
| 3079 | 155 | 18,50% → 1,71% | 9 | 146 |

La correzione riduce la differenza mediana per tutti i campi. La varianza del solo fondo corretto colloca 50 stelle su 692 entro due sigma. Aggiungendo la dispersione empirica scalata con il flusso, vi rientrano 611 stelle, pari all'88,3%. I campi vanno dal 79,7% al 94,2%. La correzione è stimata su CCD separati ma appartenenti alle stesse due pose. Il termine empirico può includere rumore della sorgente, centraggio, PSF ed effetti di scala residui e non permette di attribuire questi contributi.

Il collaudo ha riprodotto i due rapporti byte per byte. Il prossimo controllo richiede nuove coppie di pose per misurare la trasferibilità del termine empirico. NOISE_FLUX/3 resta aperto. PixInsight è rimasto chiuso.