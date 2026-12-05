# BKL-046 · Intervalli del flusso stellare con termine relativo v700

Il confronto usa gli stessi pixel, la stessa fotometria F656N UVIS2 e le stesse regioni disgiunte del test v699 a tre pixel. Riproduce esattamente il numero di sorgenti, il moltiplicatore calibrato e la copertura v699 prima di stimare il modello alternativo. Lo zero point rimane la mediana dei rapporti logaritmici calcolata sui blocchi di stima.

Il modello di confronto moltiplica la deviazione diagonale per un rango empirico. L'alternativa aggiunge in quadratura un termine costante nella scala log-flusso. Il termine è stimato soltanto sui blocchi di stima, eguagliando la mediana dei residui assoluti standardizzati alla mediana assoluta normale. Il fattore d'inflazione del 95% nominale è scelto sui blocchi di calibrazione. La verifica misura copertura, semiampiezza e punteggio d'intervallo in scala log-flusso. La scelta del termine costante è diagnostica, senza attribuzione a uno specifico meccanismo strumentale.

| Coppia con la posa 2015-c | Copertura scalare → termine relativo | Semiampiezza mediana scalare → termine relativo | Punteggio medio scalare → termine relativo |
| --- | ---: | ---: | ---: |
| 2015-a | 38/38 → 38/38 | 0,224 → 0,080 | 0,452 → 0,168 |
| 2015-b | 36/37 → 37/37 | 0,234 → 0,159 | 0,568 → 0,367 |

I termini stimati sono 0,0171 e 0,0182 in log-flusso. Il moltiplicatore calibrato resta più variabile, da 2,26 a 4,43. Trasferendo termine e moltiplicatore da a verso b, con lo zero point misurato nel gruppo di stima di b, l'alternativa copre 34/37, contro 36/37 del modello scalare trasferito. Nell'altro verso entrambi coprono 38/38. La riduzione dell'ampiezza migliora il punteggio in entrambi i trasferimenti osservati, ma non garantisce la copertura nominale.

Le due coppie sono della stessa visita, condividono la posa 2015-c e 18 stelle nei campioni di verifica. I risultati restano una diagnosi fuori dai blocchi di stima e calibrazione, senza evidenza di trasferimento fra visite o strumenti indipendenti. Nessuna prova nativa e nessuna chiusura scientifica BKL-046.

## Riproduzione

Passare a incertezza.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python. Il codice e il rapporto v699 sono vincolati tramite SHA-256 e il relativo lettore verifica anche i FITS e la mappa di area. Due esecuzioni hanno prodotto lo stesso JSON. [Misura di riferimento v699](../bkl046-ngc1850-f656n-flussi-ripetuti-v699/README.md)
