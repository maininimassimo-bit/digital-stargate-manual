# BKL-046 — Selezione DQ e verifica indipendente su NGC 6440

Sono state lette le maschere DQ UVIS2 di 14 pose F656N in sette visite escluse dalle due prove precedenti. Sono state ordinate 84 coppie fra visite distinte. La lettura parziale degli HDU DQ è stata confrontata con Astropy su quattro FITS completi di controllo. SCI ed ERR delle nuove pose sono stati letti soltanto dopo aver fissato le due coppie sperimentali. [Archivio HST MAST](https://archive.stsci.edu/missions-and-data/hst)

Il raggio di 3 pixel attorno alla posizione proiettata produce 30 coppie con almeno 20 stelle per gruppo. Il filtro conservativo a 5,6 pixel riduce il migliore dei minimi a due stelle e lascia a zero il gruppo meno numeroso delle due coppie di controllo, che disponevano invece di 11 e 14 stelle effettive per il profilo. I due raggi sono verifiche di fattibilità basate sui DQ, non sostituti della misura fotometrica.

| Coppia nuova | Gruppi con DQ uguale a zero entro 3 px | Gruppi con ritagli fotometrici effettivi |
| --- | ---: | ---: |
| 7 e 12 settembre 2014 | 34 / 28 / 28 | 23 / 11 / 9 |
| 25 e 27 maggio 2014 | 30 / 25 / 29 | 15 / 13 / 11 |

Le coppie erano le migliori secondo il criterio fissato a 3 pixel, imponendo quattro visite distinte. Entrambe restano sotto la soglia del metodo congelato. La selezione per DQ stimata attorno alla posizione proiettata non basta a garantire il campione risultante dopo centratura e aperture. Per la prossima verifica serve un campo indipendente con più supporto effettivo, da misurare con gli stessi controlli prima della stima degli intervalli.

Le repliche della selezione e della misura hanno prodotto JSON identici. Le nuove pose e le letture parziali sono conservate su H:. Nessuna prova PixInsight è stata eseguita.
