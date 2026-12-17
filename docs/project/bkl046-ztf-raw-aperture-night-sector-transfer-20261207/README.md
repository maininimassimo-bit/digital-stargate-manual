# BKL-046 · Trasferimento della correzione di varianza a notti e settori ZTF riservati

Il calcolo usa i rapporti di varianza sulle aperture dei grezzi ZTF CCD08 Q1 già riprodotti. Per ogni notte di verifica stima un fattore moltiplicativo per forma e correzione overscan. Nella verifica più restrittiva, dalla stima sono esclusi sia l'intera notte sia tutte le celle nello stesso settore del sensore della cella verificata. La griglia dei settori è 3×3. Il fattore è la mediana delle due mediane notturne, con uguale peso per notte. Il riferimento a rumore indipendente usa fattore uno. Il punteggio è il valore assoluto del logaritmo del rapporto fra varianza prevista e misurata.

| Apertura | P90 migliorato | Mediana migliorata |
| --- | ---: | ---: |
| 1×8 orizzontale | 11/12 | 12/12 |
| 8×1 verticale | 6/12 | 4/12 |
| 4×4 | 10/12 | 12/12 |
| 8×8 | 10/12 | 5/12 |

Ogni riga combina tre notti di verifica e quattro trattamenti overscan applicati agli stessi byte. Per 1×8 con tutte le 30 colonne overscan, il P90 passa dall'intervallo 0,0540–0,0596 a 0,0292–0,0387. Per 8×8 il P90 spesso migliora, mentre la mediana peggiora in sette confronti. La scelta del punteggio e la forma dell'apertura incidono sul risultato. Le 12 combinazioni per forma condividono esposizioni e non sono 12 osservazioni indipendenti. Il trasferimento riguarda lo stesso rivelatore, lo stesso campo e la stessa banda. Restano aperti il trasferimento ad altri rivelatori e la validazione nativa.

Riproduzione con Python 3.12. Passare a `trasferimento.py` i due rapporti JSON decompresso sulle aperture e sull'overscan e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 del JSON decompresso 0317b27fd758c391c61e6a50d62f1315f6ee91027e23c4ee8ca4a0e79f0960c7. PixInsight è rimasto chiuso.
