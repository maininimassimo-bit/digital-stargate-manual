# M42 — confronto Square con riferimento spettrofotometrico Gaia DR4

Le quattro combinazioni di pixfrac e flat provvisorio condividono supporto, apertura e fondo. Lo stesso spettro Gaia DR4 proiettato nella risposta Canon 40D pubblicata è usato come riferimento. Ciascuna ricostruzione ha un punto zero calcolato sulle stesse 16 stelle di fit. Il confronto usa le stesse 21 stelle di verifica.

| pixfrac | Flat | Mediana dello scarto assoluto, mag | P90, mag |
| --- | --- | ---: | ---: |
| 0,7 | senza | 0,032 | 0,269 |
| 1,0 | senza | 0,035 | 0,272 |
| 0,7 | provvisorio | 0,033 | 0,277 |
| 1,0 | provvisorio | 0,038 | 0,278 |

Il passaggio a pixfrac 0,7 riduce il P90 di meno di 0,004 mag e migliora lo scarto assoluto individuale per 8 stelle su 21 senza flat, 9 con flat. Due rapporti coincidono. Il riferimento usa una risposta pubblicata per 40D, senza la risposta misurata dell'insieme fotocamera e ottica del dataset. Nessuna qualifica fotometrica o avvio PixInsight. [Risposta da laboratorio](../bkl046-m42-gaiadr4-canon40d-20261205/README.md)
