# M20 ZTF · Verifica dello zero affine con stelle spazialmente intercalate

Il controllo riproduce il banco PSF e confronta due gruppi spazialmente intercalati di 15 stelle su RA e su Dec. Si stimano larghezza locale e zero fotometrico esclusivamente sulle 15 stelle di calibrazione. Le due strategie di partizione usano le stesse trenta stelle e le stesse dieci visite.

| Modello PSF | Piano affine con mediana assoluta minore, semipiani → intercalato | Piano affine con P90 minore, semipiani → intercalato |
| --- | ---: | ---: |
| Empirica | 6 → 10 su 20 | 3 → 10 su 20 |
| Gaussiana, larghezza del log | 3 → 8 su 20 | 4 → 8 su 20 |
| Fattore fisso di Orione | 3 → 6 su 20 | 5 → 10 su 20 |
| Fattore locale | 4 → 7 su 20 | 5 → 9 su 20 |

Le occorrenze riservate con leva superiore al massimo della calibrazione scendono da 100 a 40 su 300. Il piano affine migliora più confronti con le stelle intercalate, senza superare lo zero scalare in una maggioranza di casi per alcun modello. La scelta della partizione cambia insieme la posizione e la composizione del campione; il confronto non attribuisce tutta la differenza alla sola leva. Restano aperti la verifica su ulteriori visite indipendenti e il confronto PixInsight nativo.

Due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre passare a intercalato.py le directory del censimento M20, delle fonti M20 iniziali, del recupero delle visite M20, della larghezza di Orione, della verifica di larghezza su M20 e del confronto affine a semipiani.
