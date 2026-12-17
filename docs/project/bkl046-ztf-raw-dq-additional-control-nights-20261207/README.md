# BKL-046 — Bit DQ su due notti di controllo aggiuntive

Il confronto usa il 19 giugno e l’8 luglio 2018 come controlli del 22 giugno per i CCD 08, 12, 14 e 15 Q1. Riusa la posa del 22 giugno esaminata nel confronto con il 9 luglio. Queste sono nuove notti di controllo, senza una seconda posa brillante indipendente. Le regole di accoppiamento WCS, supporto DQ, stima di varianza e correzione di overscan e quantizzazione sono quelle già congelate. Si conservano i risultati di tutte le otto coppie data–CCD.

| Controllo | Celle di cielo sommate sui quattro CCD | Riduzione con esclusione dei soli bit 1 e 11 (DN²) | Rapporto residuo con il modello Poisson nominale con DQ=0 |
| --- | ---: | ---: | ---: |
| 19 giugno | 429 | 6,88–16,23 | 0,99–1,05 |
| 8 luglio | 472 | 10,59–30,56 | 1,12–1,36 |

Gli intervalli coprono le mediane sui quattro CCD e sulle due direzioni, non sono intervalli di confidenza. Escludere soltanto tutti gli altri bit presenti cambia le mediane di meno di 0,07 DN². La predominanza dell’effetto dei bit di sorgente si ripete nelle due notti. Il rapporto residuo segue invece la coppia di notti e il CCD. Il risultato non identifica la causa del residuo e non misura il guadagno indipendentemente.

Il manifest identifica le otto nuove maschere su H:. Il codice verifica le impronte del protocollo precedente e ripete le sue quattro selezioni. Due esecuzioni hanno prodotto byte identici per il rapporto. Nessuna esecuzione PixInsight o chiusura scientifica.

- [Confronto con il 9 luglio e definizioni delle selezioni](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/5d4f87173efd1954ae062855f42f64f094173805/docs/project/bkl046-ztf-raw-noise-dq-bit-contrast-20261207)
