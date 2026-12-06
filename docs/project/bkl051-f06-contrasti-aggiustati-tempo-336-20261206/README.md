# Contrasti F06 e aggiustamento temporale nel banco da 336 pose

Si ricalcolano i pesi esatti sui 24 blocchi connessi di ogni sessione senza modificare la lista congelata. Si confrontano quattro aggiunte, applicate soltanto all'analisi: termine lineare nel tempo trascorso, termini lineare e quadratico, deriva quadratica prima della differenza fra prima immagine e mediana, e tutti e tre insieme. I tempi sono quelli del banco sintetico. Vengono verificati entrambi i modelli, con e senza indicatore del primo blocco.

| Termini aggiunti | Contrasti stimabili per sessione e modello | Peggior fattore di varianza | Minimo dei gradi di libertà residui |
| --- | ---: | ---: | ---: |
| Lineare nel tempo trascorso | 8 | 3,47× | 4 |
| Lineare e quadratico nel tempo trascorso | 8 | 6,02× | 3 |
| Quadratico prima della differenza con la mediana | 8 | 1,26× | 4 |
| Tutti i termini | 8 | 7,03× | 2 |

Il rapporto verifica in aritmetica razionale che i contrasti aggiustati annullino le componenti inserite. Il fattore di varianza è riferito al contrasto equivalente del modello senza termini aggiunti, con rumore unitario uguale. Nessuna risposta è stata esclusa. Questo test documenta il costo dell'aggiustamento proposto nel banco sintetico. Restano da verificare i tempi osservati, l'incertezza e le esclusioni prima di adottare una variante per dati fisici.

Passare a contrasti.py la radice dei dossier F06 e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256 5251b70b7375b70ce31ac1d49fbaba10cc0f5042c7bf06d8e33d60e2d53c1331.
