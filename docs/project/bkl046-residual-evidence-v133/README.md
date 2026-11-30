# BKL-046 · Sensibilità dei centri WFC3 alla mappa ERR

Ho riprodotto il centratore originale sulle due pose F606W di 47 Tucanae e verificato i centri nominali dei 424 riferimenti appaiati. Per ogni riferimento e posa ho generato 256 perturbazioni gaussiane indipendenti fra pixel, con ampiezza ERR, sulla SCI osservata. Il confronto riusa le stesse perturbazioni nei due rami. Il primo tiene fisso il picco intero. Il secondo lo seleziona di nuovo. Entrambi ricalcolano cielo, nucleo e centro mantenendo le condizioni DQ e di qualità.

| Chip | Coppie | Mediana del P90 simulato, fisso / riselezione | Scarti osservati entro il proprio P90, fisso / riselezione | Salti >0,25 px entro il proprio P90, fisso / riselezione |
|---|---:|---:|---:|---:|
| UVIS1 | 230 | 0,0185 / 0,0208 px | 15 / 52 | 0 / 12 su 21 |
| UVIS2 | 194 | 0,0203 / 0,0221 px | 18 / 38 | 0 / 7 su 12 |

Il P90 per coppia è calcolato sulla variazione simulata del vettore differenziale rispetto alla misura nominale, dopo il trasporto WCS. Tutte le coppie hanno almeno 128 realizzazioni valide in entrambi i rami. Il termine ERR diagonale con picco fisso è insufficiente a riprodurre le differenze; consentire il cambio di picco rende compatibili 19 grandi salti, su una coda osservata di 33. Il rapporto conserva le realizzazioni valide e i cambi di picco per ciascuna coppia.

La perturbazione è condizionata sui pixel già osservati. Il confronto valuta la sensibilità del misuratore e lascia fuori covarianza tra pixel, errore di registrazione ed eventuale bias del profilo. I conteggi entro P90 sono descrittivi, senza interpretazione come copertura calcolata su un modello generativo completo. Il replay produce lo stesso rapporto byte per byte. Nessun avvio di PixInsight e zero chiusure scientifiche.
