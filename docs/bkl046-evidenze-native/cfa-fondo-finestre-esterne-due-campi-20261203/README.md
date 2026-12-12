# BKL-046 · Fondo CFA su finestre esterne all’anello

Il replay conserva gli ingressi e il profilo bilineare dei due campi. I quattro stimatori usano l’anello da 9 a 13 pixel. La verifica usa quattro finestre 3 × 3 alle coordinate relative (±11, ±11), tutte distinte dai pixel usati per la stima. Le finestre con copertura incompleta restano escluse.

| Campo | P90 del residuo mediano assoluto nelle finestre esterne, ADU | P90 della variazione della frazione d’ala correggendo il livello con la finestra esterna, punti percentuali |
| --- | --- | --- |
| IC 1805, mediana / media / tagliata / piano | 12,87 / 24,07 / 17,25 / 20,73 | 2,04 / 2,86 / 2,18 / 3,21 |
| M8–M20, mediana / media / tagliata / piano | 113,67 / 142,62 / 105,38 / 200,40 | 7,12 / 13,52 / 7,36 / 19,71 |

La mediana ha entrambi gli scarti minori su IC 1805. Su M8–M20 la media tagliata riduce il residuo esterno rispetto alla mediana, mentre la mediana riduce leggermente la sensibilità della frazione d’ala. Per la sensibilità i metodi sono confrontati sulle stesse 1.024 e 854 finestre rispettivamente. Le finestre sono esterne al fit, ma possono includere stelle vicine, segnale diffuso e ali dello stesso profilo. Gli ADU non sono confrontati tra strumenti. La misura resta un controllo di trasferimento spaziale e non una calibrazione indipendente del cielo.

Per riprodurre usare verifica.py con IC1805 o M8_M20 seguito dagli argomenti del replay originale del campo e da un nuovo percorso di output. [Verifica entro l’anello](../cfa-fondo-quadranti-due-campi-20261203/README.md)
