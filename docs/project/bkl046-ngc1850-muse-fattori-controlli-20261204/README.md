# BKL-046 · NGC 1850, modelli di estrazione sui controlli F673N/F656N

L’analisi ricalcola i tre controlli nei ritagli ESO usando le stesse 12 combinazioni di raggio, beta della PSF Moffat e grado del fondo già misurate per la coppia 617/61. I cinque modelli originali riproducono i conteggi sintetici archiviati. Tutte le 12 combinazioni permettono il confronto con tutti e tre i controlli in ciascuna visita.

| Visita | Scarto F673N/F656N della coppia 617/61 | Modelli nei quali la coppia supera tutte le differenze fra controlli |
| --- | ---: | ---: |
| 7 dicembre 2020 | −10,48% … −3,33% | 2/12 |
| 18 dicembre 2020 | −48,83% … −4,67% | 2/12 |
| 20 dicembre 2020 | −11,93% … −3,05% | 0/12 |

Il segno resta negativo in tutti i 36 confronti. L’ampiezza più sensibile si trova il 18 dicembre, passando dal fondo di primo al secondo grado con raggio 0,8″ e beta 2,5. Il cambiamento del logaritmo del doppio rapporto vale −0,579. La scomposizione lo attribuisce quasi interamente al termine F673N, pari a −0,582, mentre il termine F656N varia di −0,003. Sono cambiamenti del modello sugli stessi dati, senza nuova acquisizione.

I confronti con i controlli descrivono la sensibilità sul campione. Le stelle differiscono dalla 617 per luminosità. Lo spettro indipendente, la calibrazione relativa e la prova nativa restano aperti. Due esecuzioni hanno prodotto gli stessi rapporti.

Passare a verifica.py la radice dell’archivio coordinatore, i percorsi dei pacchetti Astropy/NumPy e SciPy e un output nuovo. Lo script scomponi.py rilegge la griglia delle estrazioni già archiviata e il nuovo confronto, con un nuovo percorso di uscita.

- [Confronto con i cinque modelli originari](../bkl046-ngc1850-muse-spettri-controlli-20261204/README.md)
- [Griglia di estrazione della coppia](../bkl046-ngc1850-muse-fattori-estrazione-20261203/README.md)
