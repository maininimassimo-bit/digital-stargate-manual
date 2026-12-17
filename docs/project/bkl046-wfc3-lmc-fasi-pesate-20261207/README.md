# WFC3 LMC · Geometria indipendente e confronto pesato sullo stesso supporto

Nelle cinque pose F606W della visita GO-17905 nessun nodo della griglia centrale ricade in almeno quattro pose sul medesimo chip. Anche estendendo la griglia, il conteggio sul medesimo chip resta zero. La copertura riappare quando ogni posa può contribuire dal suo unico chip valido. Delle 577 e 612 posizioni geometricamente comuni alle cinque pose, rispettivamente sui due piani di riferimento, 72 e 73 superano anche i controlli DQ 3×3 e di rumore.

| Piano di riferimento | Nodi validi in tutte e cinque le pose | Sopra soglia con i cinque quartetti, pesi di rumore | Cinque pose, pesi uniformi | Cinque pose, pesi di rumore |
| --- | ---: | ---: | ---: | ---: |
| UVIS1 | 72 | 31–37 | 60 | 59 |
| UVIS2 | 73 | 31–36 | 55 | 53 |

Ciascuna riga confronta gli stessi nodi. Su questo campo l'aggiunta della quinta posa cambia il rapporto tra valori singolari più dei pesi di rumore, sulla soglia diagnostica 0,1. La conclusione è condizionata alla qualità dei pixel e alla trasformazione WCS del singolo campo. Resta da misurare la sensibilità ai residui di registrazione fra chip e da eseguire il confronto CFA nativo a scala comune.

Per riprodurre, eseguire fasi-lmc.py e copertura.py passando la directory del banco WFC3 LMC, il file pesi.py dello studio precedente e la directory delle dipendenze Astropy. I due riscontri finali sono stati riprodotti byte per byte.
