# BKL-046 · Trasferimento astrometrico dei centri F656N v706

Il test usa le due coppie di visite v702 a 30 Doradus e riproduce le aperture frazionarie v704. Il centroide della posa di riferimento viene proiettato nella prima posa con le WCS SCI complete. Sui blocchi di stima si calcolano una traslazione mediana e una correzione affine robusta. I blocchi di verifica sono esclusi da entrambi i fit. Gli scarti astrometrici sono misurati rispetto ai centroidi locali, che costituiscono un riferimento operativo con incertezza propria.

| Coppia | Mediana WCS → traslazione / affine (pixel) | P90 WCS → traslazione / affine (pixel) |
| --- | ---: | ---: |
| 20 / 27 ottobre | 0,076 → 0,060 / 0,061 | 0,489 → 0,508 / 0,516 |
| 22 / 26 ottobre | 0,054 → 0,055 / 0,054 | 0,144 → 0,141 / 0,140 |

La fotometria confronta il centroide locale con le due posizioni trasferite. Rimangono fisse l'apertura frazionaria, la mappa di area e la regola del fondo piano. Lo zero point di ogni metodo è stimato soltanto sui blocchi di stima. Il supporto è uguale per tutti i metodi, con 87 e 89 stelle di verifica.

| Coppia | Copertura diagonale locale / traslazione / affine | P90 assoluto log-flusso locale / traslazione / affine |
| --- | ---: | ---: |
| 20 / 27 ottobre | 42/87 · 42/87 · 42/87 | 0,377 · 0,387 · 0,387 |
| 22 / 26 ottobre | 52/89 · 55/89 · 54/89 | 0,265 · 0,264 · 0,264 |

Le correzioni globali modificano poco la fotometria nel campo misurato e non spiegano la sottocopertura. Per la prima coppia, la coda astrometrica è più ampia della mediana e non migliora con la correzione. Le distorsioni locali, il profilo della sorgente e il fondo sotto l'apertura restano da verificare.

Passare a posizioni.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. I FITS originali, Gaia e la mappa di area sono conservati su H:. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova nativa PixInsight e nessuna chiusura scientifica BKL-046. [Riferimento v704](../bkl046-f656n-30dor-apertura-frazionaria-v704/README.md)
