# BKL-046 · Sensibilità alla copertura IFU nel confronto OH A826

Il controllo usa le mediane appaiate per ciascuna delle 24 unità di campo integrale (IFU). Ricalcola la mediana a pari peso per IFU dopo averne escluse una, due o quattro. Per ciascun confronto valuta anche la sottrazione della media delle mediane ai due lati della riga, a −8 e +8 Å. Le finestre hanno coperture per slice diverse; la sottrazione è un controllo descrittivo per IFU.

| Contrasto centrale | Minimo e massimo con quattro IFU escluse (conteggi/s) |
| --- | ---: |
| Posa 4 meno posa 1 | +0,764 a +1,018 |
| Posa 4 meno posa 2 | +0,553 a +0,929 |
| Posa 4 meno posa 3 | +0,346 a +0,404 |

Il segno della mediana centrale resta positivo per ciascuno dei dieci confronti nei 10.626 sottoinsiemi da 20 IFU. Resta positivo anche con la sottrazione delle finestre laterali. Il controllo misura la sensibilità alla rimozione di gruppi del rivelatore. I sottoinsiemi si sovrappongono e non costituiscono repliche indipendenti né un intervallo di confidenza. Restano da verificare la convergenza del modello fisico del cielo e il confronto sui cubi.

Due esecuzioni hanno prodotto rapporti byte-identici. Il verificatore riceve il rapporto integrale su quattro pose con impronta fissata e un nuovo output. [Confronto integrale su quattro pose](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/06fed5da36bba44537c8b88ba9d3e11c0a167703)
