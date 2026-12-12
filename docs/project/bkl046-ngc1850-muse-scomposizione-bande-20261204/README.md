# NGC 1850 · Scomposizione per banda del colore MUSE della coppia 617/61

La verifica rilegge i conteggi sintetici F502N, F656N e F673N delle quattro visite MUSE. Per ciascuno dei cinque modelli confronta, banda per banda, il rapporto di flusso della 617 rispetto alla 61 con quello del 6 febbraio 2021. Riproduce il doppio rapporto storico usando lo spettro intero e dopo sostituzione delle finestre larghe. Il logaritmo del doppio rapporto rosso/blu è la somma esatta dei termini rosso/F656N e F656N/blu.

| Visita UTC | Mediana dello scarto F502N | Mediana dello scarto F656N | Mediana dello scarto F673N | Modelli con variazione logaritmica maggiore in F673N rispetto a F502N |
| --- | ---: | ---: | ---: | ---: |
| 7 dicembre 2020 | +0,56% | −2,27% | −6,56% | 5/5 |
| 18 dicembre 2020 | −1,13% | +1,59% | −3,48% | 3/5 |
| 20 dicembre 2020 | −4,50% | +1,11% | −1,97% | 0/5 |

Il contributo dominante cambia con la visita. Lo stesso conteggio vale dopo la sostituzione delle finestre larghe. Il termine F673N/F656N è negativo in tutti i 15 confronti appaiati, anche dopo la sostituzione. Questa verifica riguarda il rapporto della coppia nelle estrazioni disponibili e non identifica quale stella o meccanismo produca lo scarto. Le cinque configurazioni riusano le stesse osservazioni. Restano aperti la calibrazione relativa di visita e il riferimento spettrale pubblicato.

Per riprodurre usare verifica.py con la radice dell’archivio coordinatore e un percorso di uscita nuovo. Lo script controlla impronte e coerenza con i risultati precedenti. Le due repliche sono identiche. Nessuna prova PixInsight.

[Confronto sulle quattro visite](../bkl046-ngc1850-muse-visite-estese-20261203/README.md) · [Sostituzione delle finestre spettrali](../bkl046-ngc1850-muse-finestre-coppia-20261203/README.md)
