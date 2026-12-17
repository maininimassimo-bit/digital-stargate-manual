# BKL-046 · Rumore e ripetibilità fotometrica su GRW+70°5824

Ho riletto le 24 pose delle otto visite già ammesse, sei su UVIS2 e due su UVIS1. I flussi d’apertura coincidono esattamente con quelli congelati. Ho applicato ai raggi 5 e 10 pixel le stesse tre stime di GD153. Uso il piano ERR diagonale da solo o con una stima del fondo dall’anello tra 16 e 22 pixel. La variante per settori ricalcola la mediana escludendo a turno otto settori. La stima della variazione cromatica fra i due raggi conserva il termine di covarianza dei pixel e del fondo condivisi. [Controllo GD153](../bkl046-wfc3-gd153-dither-noise-v1/README.md)

Sulle singole misure di colore, l’ERR diagonale dà 5,37–5,77 mmag e la variante con fondo per settori 5,38–7,52 mmag. Ho confrontato per ciascun chip tutte le coppie di visite, sui tre colori a ciascuno dei due raggi. Ho sottratto la previsione del modello ufficiale alle date effettive prima di confrontare i residui. [Risposta alle epoche effettive](../bkl046-wfc3-grw70-epoch-throughput-v1/README.md)

| Chip | Raggio | Confronti di colore | Scarto oltre tre volte la stima combinata |
| --- | ---: | ---: | ---: |
| UVIS1 | 5 px | 3 | 2 |
| UVIS1 | 10 px | 3 | 2 |
| UVIS2 | 5 px | 45 | 9 |
| UVIS2 | 10 px | 45 | 5 |

Su UVIS1, fra ibbsc5 e ibbsy1, F438W − F606W cambia di 46,63 mmag a 5 pixel contro una stima combinata di 8,07 mmag. A 10 pixel, sulla stessa coppia, F606W − F814W cambia di 40,01 mmag contro 7,62 mmag. Le visite di GRW+70°5824 separano epoche, mentre il precedente controllo GD153 confrontava dither nella stessa visita. I conteggi condividono visite e confronti di colore e sono descrittivi. Il modello di rumore lascia aperte le componenti sistematiche, fra cui flat, energia racchiusa e covarianza spaziale, e non attribuisce la causa delle differenze. L’asse FILTER_COLOR/2 resta aperto. [Protocollo](protocollo.json) · [Rapporto](riscontro.json)
