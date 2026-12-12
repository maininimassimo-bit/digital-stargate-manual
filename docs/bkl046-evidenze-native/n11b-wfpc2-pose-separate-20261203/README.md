# BKL-046 · Replica del contrasto N11B nelle due pose WFPC2

I FITS calibrati di `u3me0101r` e `u3me0102r` contengono le due pose F656N da 500 s della visita HST 6698. La misura usa soltanto il rivelatore WF3, con DQ uguale a zero, errore finito e positivo ed esclusione Gaia di 0,8″. Le due pose e le tessere DeMCELS sono confrontate sugli stessi punti del cielo. [Programma HST 6698](https://archive.stsci.edu/proposal_search.php?id=6698&mission=hst) · [Confronto sul prodotto combinato](../n11b-wfpc2-demcels-confronto-20261203/README.md)

| Apertura intera | Prima posa WFPC2 | Seconda posa WFPC2 | Copertura di apertura e anello |
| --- | ---: | ---: | ---: |
| 3″ | −0,00825 conteggi/s | −0,00783 conteggi/s | 90,93% e 91,41% |
| 5″ | +0,00362 conteggi/s | +0,00495 conteggi/s | 94,67% e 91,41% |

Il segno coincide fra le due pose e con DeMCELS in tutti i 20 confronti, comprese le esclusioni per quadrante. I valori assoluti delle differenze fra pose sono 0,00042 e 0,00133 conteggi/s per le aperture complete da 3″ e 5″. Sono differenze osservate fra due pose della stessa visita. Le regioni e le tessere ripetono parte dei dati e il confronto non stima un intervallo di confidenza o un flusso assoluto.

Il verificatore riusa la griglia congelata di N11, controlla SHA-256 e identità dei due FITS e registra gli URL di MAST. I due FITS sono verificati su H:. Nessuna prova PixInsight.
