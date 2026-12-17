# BKL-046. Origine delle perdite di copertura ACS17656

Il test riproduce le impronte sullo stesso disco di 317 pixel. Usa le geometrie già fissate, senza riadattamento, e conteggia l'effetto delle maschere DQ prima e dopo l'interpolazione bilineare. Tiene separati il confronto congiunto FLT/FLC e quello in un solo prodotto con la sua geometria numerica. La soglia minima resta 308 pixel (almeno 97%).

| Posa da 150 s | Congiunto, intero | Congiunto, subpixel | Solo FLT, intero → subpixel | Solo FLC, intero → subpixel |
|---|---:|---:|---:|---:|
| jfdp02vfq | 310 | 294 | 316 → 315 | 310 → 294 |
| jfdp02vdq | 300 | 296 | 303 → 302 | 305 → 299 |

Nella prima posa il confronto congiunto raggiunge la soglia prima del ricampionamento, poi perde 16 pixel. La seconda è sotto soglia già sulle maschere originali. Nel primo caso la seconda guida FLC con geometria FLC esclude individualmente 16 pixel, di cui sei che nessun'altra maschera esclude. Nel secondo la maschera FLT lunga esclude tre pixel che resterebbero validi nelle altre maschere. I conteggi per maschera non si sommano perché le esclusioni si sovrappongono.

La prima posa soddisfa il solo requisito di supporto quando valutata in FLT con la sua geometria. Questo non qualifica il confronto fra prodotti né recupera i pixel mancanti. Il rapporto separa idoneità della copertura e accuratezza della ricomposizione. Nessuna prova PixInsight.

Riproduzione su DSG-Shared con Python 3.12, NumPy 2.3.5 e Astropy 7.2.0. Passare a misura.py, nell'ordine, BKL046-ACS17656-ricomposizione-CTE-v1.zip, directory delle dipendenze, BKL046-ACS17656-01-scorta-gain2-v1, BKL046-ACS17656-CTE-nucleo-v1, BKL046-ACS17656-registrazione-ricomposizione-v1, BKL046-ACS17656-ricomposizione-reale-v1, BKL046-ACS17656-supporto-comune-v1, protocollo e nuovo percorso di rapporto. Le due esecuzioni hanno prodotto rapporti byte-identici.
