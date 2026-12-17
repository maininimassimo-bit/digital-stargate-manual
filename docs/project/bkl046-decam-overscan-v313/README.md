# BKL-046 — Sensibilità al metodo di stima dell'overscan

Il master bias richiesto da BIASFIL è identificato come DEC14A_20140714_862256b-Z-20140715T185917_ci[S12]. I tre tentativi di ricerca nel catalogo hanno avuto timeout. Nessun prodotto bias è stato acquisito. Il test indipendente confronta quindi quattro varianti di overscan sui tre grezzi M83 con il riferimento v312 a mediana per riga. Mantiene identiche maschere, geometria e aperture per tutte le 12 misure.

| Stima dell'overscan | Massimo contrasto differenziale, solo overscan | Massimo dopo il master flat |
| --- | ---: | ---: |
| Intera striscia, mediana di riga | 0,8257 mag | 0,4059 mag |
| Metà vicina all'area attiva | 0,8911 mag | 0,4494 mag |
| Metà lontana dall'area attiva | 0,7368 mag | 0,4234 mag |
| Mediana di riga filtrata su 65 righe | 0,7584 mag | 0,3920 mag |
| Mediana globale per amplificatore | 0,7584 mag | 0,3897 mag |

Tutte le varianti conservano l'effetto favorevole del master flat sul massimo, con un residuo ampio. La massima variazione di un flusso dopo il flat rispetto alla baseline è 5,93%. La sensibilità alla stima di overscan è misurabile e non risolve l'attribuzione del residuo. Restano da verificare il master bias effettivo e le altre componenti della riduzione. Il rapporto di base v312 e la replica v313 sono identici byte per byte ai rispettivi riferimenti.
