# WFC3 LMC · Soglia di convenienza della quinta posa

Il confronto estende il modello di errore quadratico a tutte le ampiezze di rumore. Per ognuno dei 18.705 scenari nodo/vettore, l'errore atteso ha una parte dovuta al residuo di registrazione e una parte proporzionale al quadrato del rumore. Il punto di incrocio con il miglior quartetto compatibile si ricava dai tre confronti diretti. Nelle configurazioni provate, la varianza con cinque pose è strettamente inferiore a quella di ciascun quartetto compatibile.

| Grandezza ricostruita | Migliore con cinque pose a rumore nullo | P90 della soglia | P95 | P99 | Massimo osservato |
| --- | ---: | ---: | ---: | ---: | ---: |
| Componente costante | 10.454 | 0,568 | 0,822 | 1,590 | 6,982 |
| Media delle quattro componenti | 11.375 | 0,394 | 0,595 | 1,200 | 4,804 |

Il 90° percentile è descrittivo di queste combinazioni e fissa l'ampiezza relativa oltre la quale la quinta posa favorisce circa il 90% dei casi del modello. Le ampiezze sono normalizzate alla scala del segnale ipotizzato. I quantili aggregano scenari dipendenti e riguardano un'unica perturbazione per volta. Restano aperti la verifica CFA a scala comune e il confronto con residui simultanei.

Sono stati riprodotti il rapporto precedente e i conteggi ai tre livelli di rumore originali. Due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre, passare a soglia.py la cartella del modello di ricostruzione e, nell'ordine, i sette argomenti usati per incertezza.py.
