# BKL-046 · Trasferimento degli offset fotometrici tra M20 e Orione ZTF

Il confronto usa 30 stelle comuni a dieci visite M20 e 79 comuni a quattro visite di Orione. Per ogni visita e suddivisione spaziale vengono valutate le stesse stelle con la calibrazione originaria, con una correzione stimata su altre stelle della visita e con una correzione stimata solo nel campo esterno.

| Campo di verifica | PSF | Originale | Offset dall'altro campo | Offset specifico per visita |
| --- | --- | ---: | ---: | ---: |
| M20 | Empirica | 0,198 | 0,094 | 0,098 |
| M20 | Gaussiana | 0,220 | 0,086 | 0,101 |
| Orione | Empirica | 0,102 | 0,095 | 0,031 |
| Orione | Gaussiana | 0,213 | 0,045 | 0,026 |

La tabella riporta la mediana delle mediane dell'errore assoluto verso PS1, in magnitudini. Da Orione a M20 l'offset esterno migliora tutte e 40 le verifiche di ciascun profilo rispetto alla calibrazione originaria. In direzione opposta migliora 10/16 verifiche empiriche e 12/16 gaussiane; la correzione specifica per visita migliora tutte le verifiche di Orione. L'offset esterno proviene da tutte le stelle comuni del campo di stima, la correzione locale da un semipiano. Le partizioni riusano stelle e visite e non costituiscono campioni indipendenti. Il riferimento PS1 lascia aperti i termini di colore, l'accuratezza assoluta in banda ZTF e il confronto nativo.

Per riprodurre passare a trasferisci.py, nell'ordine, il riscontro stellare M20 ampio e il suo PS1, poi il riscontro stellare Orione e il suo PS1. Gli SHA-256 sono fissati nel codice. Due esecuzioni hanno prodotto lo stesso JSON.