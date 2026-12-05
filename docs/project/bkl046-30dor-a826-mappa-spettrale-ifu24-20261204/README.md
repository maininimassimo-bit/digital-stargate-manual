# BKL-046 · 30 Dor A826, mappa spettrale dei pixel marcati nell'IFU 24

Il calcolo rilegge integralmente i quattro grezzi. Riproduce la regola di marcatura presente nei sorgenti ESO MUSE 1.6 e 1.6.2: valore superiore a 65.500 ADU o inferiore a FLT_EPSILON, che nei dati interi corrisponde a zero. I tre conteggi degli avvisi coincidono esattamente. Nella prima esposizione, 8.039 pixel marcati su 17.909.760 restano sotto la soglia dell'avviso, pari allo 0,1% del rivelatore. [Distribuzioni ESO MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/) · [Calibrazioni legate al log A826](../bkl046-30dor-a826-mappa-calibrazioni-20261204/README.md)

Dopo il ritaglio da prescan e overscan, le polinomiali TRACE_TABLE assegnano i pixel alle slice. WAVECAL_TABLE fornisce la lunghezza d'onda prima delle correzioni successive. Nel bin largo 1,25 Å centrato a 6568,74 Å si ottengono questi conteggi su tutto l'IFU 24.

| Esposizione (UTC) | Pixel marcati nell'intero grezzo IFU 24 | Sopra 65.500 ADU nel bin | Zeri nel bin |
| --- | ---: | ---: | ---: |
| 09:10:05.503 | 8.039 | 574 | 795 |
| 09:21:26.136 | 48.709 | 510 | 862 |
| 09:32:45.366 | 47.604 | 482 | 815 |
| 09:44:05.439 | 41.888 | 481 | 609 |

Anche l'esposizione priva di avviso contiene pixel marcati vicino al canale della depressione. Il risultato copre l'intero IFU 24. Per attribuire la depressione ai pixel marcati occorre ancora proiettarli sul cielo, ricostruire il ricampionamento e verificarne il contributo ai 25 spaxel. [Misura nei cubi delle singole esposizioni](../bkl046-30dor-a826-grezzi-ifu24-20261204/README.md)

Il calcolo è stato replicato su H con lo stesso rapporto. Il verificatore accetta nell'ordine una nuova destinazione JSON, la radice dell'archivio coordinatore e il percorso di Astropy/NumPy. Nessun avvio di PixInsight e nessuna chiusura scientifica.
