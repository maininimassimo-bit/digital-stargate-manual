# BKL-046 · Compatibilità congiunta dei due contrasti A826

Il controllo riproduce il risultato precedente e usa le stesse mappe ESO, due proiezioni celesti e tre aperture. Ogni canale può usare una combinazione convessa indipendente delle pose valide. I contrasti a ±1,25 e ±2,50 Å devono condividere il valore del canale centrale. Un secondo controllo richiede anche il flusso centrale osservato nel cubo finale, entro la tolleranza numerica di 0,05. Una fixture verifica che due contrasti singolarmente fattibili possano richiedere valori centrali incompatibili.

| Campionamento, supporto per canale | Spaxel centrali validi | Entrambi i contrasti fattibili con un centro comune | Entrambi compatibili con il centro osservato |
| --- | ---: | ---: | ---: |
| Bilineare | 24 | 9 | 3 |
| Più vicino | 25 | 15 | 11 |

Nel bersaglio non compaiono incompatibilità nuove fra i due contrasti già fattibili separatamente. Nelle corone il requisito di un centro comune respinge ulteriori 15 e 26 spaxel con campionamento bilineare, e 9 e 25 con campionamento per vicinanza. Riprodurre il flusso centrale restringe ancora il risultato. Il rapporto riguarda gli intervalli dei voxel storici dopo il ricampionamento. I pesi effettivi delle tabelle di pixel, la reiezione cosmica e la causa dello scarto restano aperti.

- [Confronto precedente per contrasto](../bkl046-30dor-a826-supporto-per-canale-20261205/README.md)

Le due esecuzioni hanno prodotto lo stesso SHA-256 **15ba3a677e109f826be5aadd740058650ba86d23a996db1f05a90eacf692fb73**.
