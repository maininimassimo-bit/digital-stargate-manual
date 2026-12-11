# BKL-046 · Raccordo Gaia scelto senza il riferimento breve

Il replay usa la WCS MAST e le ancore Gaia qualificate, con i pixel brevi ricalibrati. Nelle 164 configurazioni ammesse alla prova, si costruisce il supporto dai soli pixel della posa lunga e della guida. Si sceglie il raccordo piu largo che modifica il flusso di apertura entro il 2%. Il riferimento breve entra solo dopo la scelta e non cambia la soglia del 97%.

Sono possibili 100 scelte. Il riferimento consente di verificarne 44, da 11 coppie sorgente-posa, due sorgenti e sette pose lunghe. Nelle 44 verifiche il metodo sceglie 30 raccordi da 3 pixel, due raccordi netti e mantiene 12 somme dirette.

| Metodo sullo stesso supporto | Scarto mediano assoluto di flusso | Entro 5% | Residuo mediano al bordo, e-/s |
| --- | ---: | ---: | ---: |
| Somma diretta | 1,92% | 40/44 | 404,57 |
| Raccordo fisso da 3 px | 2,44% | 29/44 | 113,16 |
| Strategia con limite del 2% | 2,37% | 38/44 | 133,68 |

La strategia conserva gran parte della riduzione del residuo al bordo, mentre la somma diretta resta piu accurata per l'errore mediano del flusso. Il criterio originale su sorgenti e pose e ereditato, e le configurazioni condividono guide e riferimenti. Nessuna prova PixInsight.

Riprodurre da DSG-Shared con Python 3.12 e OPENBLAS_NUM_THREADS=1, eseguendo valuta.py con la radice dei pacchetti ACS. Il codice di registrazione e fissato per impronta. Due esecuzioni hanno prodotto gli stessi byte.