# BKL-046 — Sensibilità della ricomposizione ACS17656 alla registrazione subpixel

Sulle due pose F606W da 150 s con scia DQ 256, ogni posa breve da 40 s viene registrata rispetto alle ali pulite della posa lunga. Il fit usa un anello tra 5 e 11 pixel, esclude i pixel entro 2 pixel dalla scia e mantiene fisso il supporto al variare degli spostamenti. La scala resta quella imposta dai tempi di esposizione. Nei due scambi guida/riferimento i valori del nucleo del riferimento breve sono esclusi dalla stima di allineamento.

Il primo confronto usa una griglia da −1 a +1 pixel per asse con passo 0,125. Poiché alcuni minimi raggiungono il bordo, il controllo supplementare ripete l'analisi da −2 a +2 pixel. La ricomposizione e il confronto a pixel interi usano lo stesso supporto per ciascuna griglia.

| Posa principale, raccordo 3 px | Scarto di flusso nei due scambi | Supporto |
|---|---:|---:|
| Centratura intera, supporto della griglia ±1 | −8,69% a −5,97% | 316/317 |
| Subpixel con griglia ±1 | +1,51% a +2,35% | 316/317 |
| Subpixel con griglia ±2 | +0,52% a +2,37% | 313/317 |

La griglia più larga conserva l'esito entro il 5% anche con supporto ridotto. La seconda posa lunga resta a 303 pixel su 317, sotto il 97% richiesto. Le pose condividono la sorgente e i due riferimenti. La registrazione del riferimento usa le ali della stessa posa lunga e l'interpolazione bilineare può modificare la forma del nucleo. Il risultato dimostra sensibilità alla registrazione entro questo caso, senza qualificare il metodo su altri campi o stabilire la causa fisica dello scarto. Nessuna esecuzione nativa o chiusura scientifica.

[Confronto a pixel interi](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/3e6610559f193baefec72cf7b3915e74e80165d3/docs/project/bkl046-acs17656-observed-saturated-recomposition-v1)
