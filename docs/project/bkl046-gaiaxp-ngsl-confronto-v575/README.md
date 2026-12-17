# BKL-046 · Confronto di flusso Gaia XP e HST STIS NGSL v575

La coorte unisce le nove identità DR3 confermate in v574 alle osservazioni HST selezionate in v573. Il protocollo è stato fissato prima del confronto. GaiaXPy 2.2.0 ha calibrato ciascuna riga continua BP/RP con propagazione della covarianza. Gli integrali sono calcolati sui due reticoli nativi, con interpolazione lineare e senza rinormalizzare il flusso.

| Banda (nm) | Scarto assoluto mediano | Scarto assoluto massimo |
| --- | ---: | ---: |
| 400–500 | 0,91% | 11,57% |
| 500–600 | 2,47% | 12,37% |
| 600–700 | 0,90% | 7,02% |
| 700–800 | 0,58% | 8,63% |
| 800–900 | 0,85% | 16,97% |
| 900–950 | 0,83% | 3,85% |

HD123657 presenta i cinque scarti sopra il 5% e il massimo assoluto, pari a −16,97% rispetto a HST in 800–900 nm. Il rapporto tra l’incertezza formale Gaia con covarianza e quella calcolata dalla sola diagonale varia da 0,391 a 1,711. Le incertezze statistiche STIS sono riportate come stime diagonali. Le osservazioni sono distinte e l’indipendenza della scala di calibrazione resta da dimostrare. Il protocollo ha scopo descrittivo e il risultato lascia aperta la validazione scientifica.

I nove archivi ESA, pari a 14.936.835.975 byte, e le righe originali sono conservati su H: fisico. Il dossier pubblica codice, indici, impronte e risultati derivati. Una seconda esecuzione del confronto ha restituito lo stesso rapporto SHA-256 `34776fa36a9c408a4ec4f6d583e4bbe1de4bbe8ec93a25449dcb0a6d723380aa`.

- [Release Gaia DR3](https://www.cosmos.esa.int/web/gaia/data-release-3)
- [HST STIS NGSL v2](https://archive.stsci.edu/prepds/stisngsl/)
