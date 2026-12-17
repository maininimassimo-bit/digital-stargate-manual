# BKL-046 — Orione, trasferimento del rapporto di covarianza tra coppie di pose

Le coppie ACS/WFC F658N da 150 s e 509 s si alternano come unica coppia di stima e unica coppia di verifica. L'obiettivo è prevedere il rapporto tra deviazione standard di apertura completa e diagonale nel controllo Monte Carlo esistente. Si confrontano rapporto unitario, mediana per scala/raggio/pixfrac, e regressione per lo stesso gruppo con Pearson stimato dalle differenze reali al ritardo 0,05″. Le valutazioni usano le stesse sorgenti e configurazioni entro ogni coppia. [Controllo Monte Carlo originale](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/399f7a9d88595be3ebdcc55de605fd5532c3bd70)

| Coppia tenuta fuori | Casi | Errore mediano, rapporto unitario | Mediana per configurazione | Regressione con Pearson |
| --- | ---: | ---: | ---: | ---: |
| 150 s | 136 | 42,19% | 5,97% | 7,85% |
| 509 s | 40 | 40,58% | 5,71% | 6,07% |

Il predittore Pearson cade fuori dall'intervallo osservato nel gruppo di stima in 64 casi su 136 e 20 su 40. Nel sottoinsieme di 16 risultati ottenuti con la propagazione lineare, la regressione con Pearson riduce l'errore mediano in una coppia su due. Il numero di osservazioni indipendenti è due coppie, con possibili sorgenti ricorrenti. La valutazione è a posteriori e riguarda il trasferimento di una correzione modellata. La covarianza fisica del rivelatore e il confronto nativo PixInsight rimangono aperti.