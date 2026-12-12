# BKL-046 · Guida indipendente IC1805, raccordo e confronto per regione

La verifica accoppia le 96 misure con i residui osservabili della guida sui pixel esclusi dal fit. I record coincidono per regione, direzione, livello di troncamento e spostamento imposto. Si mantiene la soglia diagnostica 0,30 e si richiede un miglioramento simultaneo sul bordo e nei pixel troncati. [Esposizioni distinte](../bkl046-ic1805-independent-extended-clip/README.md) · [Residui della guida](../bkl046-ic1805-clip-guide-holdout/README.md)

| Metodo | Migliorano entrambi gli errori senza soglia | Migliorano fra i sette ammessi | Rapporto mediano rispetto al troncato, bordo e interno |
| --- | ---: | ---: | --- |
| Sostituzione rigida | 11 su 96 | 3 su 7 | 2,16 e 1,95 |
| Raccordo di un campione | 14 su 96 | 4 su 7 | 1,53 e 1,43 |

Per il raccordo l'errore della guida è più basso nel 74,9% delle coppie con esito opposto prese sull'intero campione. Escludendo una regione alla volta il valore aggregato varia tra 68,3% e 82,0%. Solo tre delle otto regioni contengono entrambi gli esiti e permettono il confronto interno. Le coppie non sono osservazioni indipendenti e la verifica non qualifica una soglia trasferibile.

Per riprodurre, usare verifica.py con separate.json del controllo dei residui, report.json delle esposizioni distinte e un nuovo output. Due esecuzioni hanno prodotto byte identici. Il troncamento è digitale. Nessun avvio PixInsight e nessuna chiusura scientifica.
