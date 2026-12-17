# BKL-046 · NGC 288, effetto della maschera AstroDrizzle sulle aperture FLT

Il confronto usa le 64 combinazioni congelate di otto stelle e otto pose lunghe F606W. Conserva SCI, gli altri bit DQ, le posizioni, le mappe PAM, le due pose brevi di riferimento e i due anelli di fondo. Sostituisce il bit 4096 prima con le maschere del replay AstroDrizzle sui prodotti FLC pubblicati e poi lo azzera in memoria. Questa seconda variante riproduce esattamente i record già ottenuti con i FLT CALACS standalone.

| Maschera usata sulle pose FLT | Misure valide | Entro il 5% nei quattro confronti per misura |
| --- | ---: | ---: |
| 4096 originale FLT | 41/64 | 41/41 |
| 4096 dal replay AstroDrizzle su FLC | 41/64 | 41/41 |
| Senza bit 4096 | 51/64 | 51/51 |

Sui 16 chip il bit 4096 compare in 624.963 pixel nelle maschere FLT originali e 641.189 nel replay FLC. L’intersezione è di 590.933 pixel e l’indice di Jaccard è 0,875. Restano 34.030 pixel esclusivi delle maschere FLT e 50.256 esclusivi del replay FLC. L’accordo pieno già osservato tra il replay FLC e i suoi FLC di partenza si riferisce a quella coppia di prodotti.

Le due maschere conservano le decisioni in tutti i 64 casi e riproducono l’intero record in 49. Fra i 41 casi accettati, 16 degli 82 flussi calcolati sui due anelli cambiano, con scarto relativo massimo dello 0,02494%. I dieci recuperi ottenuti azzerando il bit rimangono esclusi con entrambe le maschere. I risultati riguardano il campione selezionato. Resta aperto se i flag sui singoli pixel identifichino eventi fisici e come agirà il metodo nativo PixInsight.

Il verificatore riceve, nell’ordine, la directory della fotometria di riferimento, la directory con i FITS originali, la directory del replay AstroDrizzle, il rapporto CALACS, il rapporto del confronto su tutto il rivelatore, le dipendenze Python NumPy e Astropy e un nuovo percorso di uscita JSON. Sono state verificate le 20 maschere e le ricevute nei due archivi su H. Due esecuzioni con le copie dei dati su H e O hanno prodotto lo stesso rapporto. [Confronto integrale dei prodotti FLT](../bkl046-ngc288-calacs-dq-intero-rivelatore-20261204/README.md)
