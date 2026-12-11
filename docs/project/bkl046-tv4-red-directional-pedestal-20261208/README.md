# BKL-046 · Fondo direzionale su flat RED TV4 a esposizione riservata

Si riproducono integralmente i dati della covarianza RED con 14 originali MRI. Sul rivelatore si fissano nove riquadri centrali disgiunti e somme su aperture 8×8. Per ogni riquadro di verifica il fondo è predetto con otto riquadri disgiunti, con due della stessa riga o con due della stessa colonna. Ogni modello usa lo stesso insieme di campioni di verifica. La varianza dei flat è interpolata dalle esposizioni 13,5, 103,5 e 1003,5 ms. Ciascuna coppia bias usa l'altra coppia bias per la varianza.

| Mezzo pixel su entrambi gli assi | Senza correzione | Altri otto | Riga | Colonna |
| --- | ---: | ---: | ---: | ---: |
| Flat 33,5 ms | 7,100% | 7,029% | 7,015% | 7,370% |
| Flat 303,5 ms | 8,022% | 7,370% | 7,384% | 7,370% |
| Due coppie bias aggregate | 7,150% | 7,391% | 6,845% | 7,745% |

La tabella riporta quote oltre 1,96 sigma stimate sul campione. Sui flat la riga riduce di una sola apertura la quota rispetto agli altri otto riquadri a 33,5 ms e la aumenta di una a 303,5 ms, su 7.056 per esposizione. L'errore mediano del fondo d'apertura con la riga è 2,085 DN contro 3,611 DN a 33,5 ms e 3,027 DN contro 2,858 DN a 303,5 ms. Nessuna direzione prevale su entrambe le esposizioni e su entrambi gli indicatori. I risultati riguardano una serie di laboratorio e non identificano la causa delle differenze fra serie o una copertura nominale del 95%.

Il programma e la replica riproducono gli stessi byte. Per riprodurre usare misura.py con runtime NumPy, kit della covarianza RED, kit flat RED additivo, kit dell'acquisizione indipendente TV4 e un nuovo output. La directory support contiene le dipendenze del lettore vincolate dal protocollo di origine. Nessuna prova PixInsight o chiusura scientifica.
