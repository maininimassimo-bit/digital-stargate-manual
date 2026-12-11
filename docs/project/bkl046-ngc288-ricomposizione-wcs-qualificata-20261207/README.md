# BKL-046 · Ricomposizione NGC288 con WCS qualificata

Le due pose brevi usano i pixel ricalibrati e la WCS MAST in memoria, con il fit Gaia verificato su stelle riservate. Le 23 coppie sorgente-posa gia escluse restano escluse. Le 41 restanti producono 164 configurazioni, delle quali 124 non superano il 97% di copertura dopo l'allineamento. Le 40 misurabili provengono da 11 coppie sorgente-posa, due sorgenti e sette pose lunghe. Tutti i metodi usano gli stessi pixel e lo stesso riferimento Gaia.

| Metodo | Errore mediano assoluto di flusso | Entro 5% | Residuo mediano al bordo, e-/s |
| --- | ---: | ---: | ---: |
| Somma diretta | 1,78% | 36/40 | 401,82 |
| Raccordo con Gaia | 2,44% | 25/40 | 113,16 |
| Raccordo con fit delle ali | 4,22% | 24/40 | 176,50 |

Il raccordo Gaia riduce il residuo al bordo rispetto alla somma diretta in tutti i 40 confronti. Riduce l'errore assoluto di flusso rispetto al raccordo sulle ali in 12/40, pur riducendone la mediana. Sul criterio di flusso, la somma diretta conserva il risultato migliore in questo campione. Le configurazioni condividono guide e riferimenti. Restano aperti la copertura di altri nuclei, i profili estesi e la prova nativa.

Riprodurre da DSG-Shared con Python 3.12 e OPENBLAS_NUM_THREADS=1, eseguendo misura.py con un percorso di uscita nuovo. Conservare i pacchetti ACS originali e il riscontro WCS fissato nello script. Due esecuzioni hanno prodotto gli stessi byte.