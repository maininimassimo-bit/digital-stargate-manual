# BKL-051 F06 · Dark a esposizione corrispondente per i flat M51 di settembre

Dal censimento storico di 1.775 header con dark nel percorso emergono 20 file acquisiti il 16 settembre 2026 con le impostazioni dichiarate dei flat M51. Sono quattro gruppi da cinque dark, uno per ciascuna durata dei flat di settembre. Camera dichiarata, binning, geometria, gain impostato, offset, setpoint e tempo di posa coincidono. I file e gli header sono stati riletti dagli originali indicizzati. Venti SHA-256 integrali distinti e gli hash degli header sono nel rapporto. Il seriale della camera resta da attestare.

Sono state misurate due coppie disgiunte di dark per durata, confrontate con le due coppie già misurate di flat per filtro. Il quinto dark di ciascun gruppo resta fuori dal calcolo. L'analisi conserva il frame intero e le nove regioni, con due differenze centrate per gruppo e senza esclusione di pixel. Per ogni flat impiegato il dark più vicino dista meno di quattro minuti.

| Filtro del flat | Esposizione comune | Semivarianza del dark sul frame intero | Quota della semivarianza osservata nel flat |
| --- | ---: | ---: | ---: |
| Blu | 2,32587 s | 368,40 ADU² | 0,310% |
| Green | 2,725 s | 368,20 ADU² | 0,300% |
| L-Pro | 1,66636 s | 368,39 ADU² | 0,303% |
| Red | 11,24528 s | 370,72 ADU² | 0,327% |

I dark contemporanei sostituiscono il bias di ottobre nel confronto descrittivo di settembre. Dopo aver sottratto media e semivarianza del dark, il rapporto tra semivarianza e segnale va da 3,800 a 3,815 sul frame intero. I quattro livelli provengono da filtri e durate diversi. Rimangono da misurare la linearità a livelli controllati, il guadagno, il rumore di lettura in elettroni e il trasferimento ai flat di marzo. Le due repliche producono lo stesso rapporto. Nessuna prova PixInsight è stata eseguita.
