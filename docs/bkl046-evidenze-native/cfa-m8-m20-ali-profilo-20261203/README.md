# BKL-046 · M8–M20, replica delle ali stellari

La misura rilegge le pose CFA e le calibrazioni originali, conserva le larghezze dei kernel e usa le stesse maschere del confronto IC 1805. L’ala comprende i pixel tra 6 e 8 pixel nativi, il flusso totale è calcolato entro 8 pixel e l’anello di fondo va da 9 a 13 pixel. Delle 444 misure originarie, 436 hanno supporto comune sufficiente in tutte e tre le regioni. Le otto escluse restano nel rapporto.

| Stima del fondo e del flusso | Frazione mediana nell’ala, bilineare | Massimo tra gruppi del P90 dello scarto tra kernel, punti percentuali |
| --- | ---: | ---: |
| Mediana, flusso con segno | 1,801% | 0,183 |
| Piano locale, flusso con segno | 0,577% | 0,236 |
| Mediana, residui negativi azzerati | 1,931% | 0,123 |

La frazione nelle ali a raggio fissato in pixel dipende dal campo, dal campionamento e dalla stima del fondo. La sostituzione del fondo mediano con il piano locale cambia il valore mediano più dello scarto P90 tra kernel. Il confronto non separa il termine lineare dal cambiamento dello stimatore di livello nell’anello. Con lo stesso metodo, su IC 1805 il massimo P90 tra gruppi era 0,270 punti percentuali. La concordanza nel guscio campionato lascia aperte le ali più esterne, la comparabilità in scala angolare e le misure native.

Due replay riproducono il precedente rapporto e il nuovo risultato. Per riprodurre usare verifica.py con gli stessi argomenti del replay originale M8–M20, compreso un nuovo output. [Replica su IC 1805](../cfa-ic1805-ali-profilo-20261203/README.md)
