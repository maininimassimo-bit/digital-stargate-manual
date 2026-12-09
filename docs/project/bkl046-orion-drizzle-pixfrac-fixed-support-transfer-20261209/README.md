# BKL-046 | Trasferimento del confronto Drizzle da N11B a Orione

La prova usa quattro FLC ACS/WFC F658N di Orione. Le due coppie, da 150 s e 509 s per posa, provengono da programmi diversi. Sono riusate le selezioni fotometriche già archiviate, pari a 17 sorgenti nella coppia breve e cinque in quella lunga, con tre in comune. Il controllo precedente è stato riprodotto byte per byte. Nel nuovo confronto, le pose sono proiettate con il loro WCS sullo stesso centro celeste della prima posa, senza ricentrare ogni immagine sul proprio picco.

Si applica la misura già usata su N11B. Per ogni scala, le differenze tra pose condividono l'intersezione dei pixel validi delle quattro proiezioni a pixfrac 0,7 e 1,0. Il piano è stimato sullo stesso anello fra 0,55″ e 0,70″. [Metodo a supporto identico su N11B](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/eccf1938dc818f40d36cc9db4f8f5510a4d2c5c3)

| Coppia | Scala | Aumenti della correlazione a 0,05″, per ciascuna direzione | Differenza mediana orizzontale | Differenza mediana verticale |
| --- | --- | ---: | ---: | ---: |
| 150 s | 0,025″/pixel | 17/17 | +0,053 | +0,063 |
| 150 s | 0,05″/pixel | 17/17 | +0,099 | +0,093 |
| 509 s | 0,025″/pixel | 5/5 | +0,087 | +0,089 |
| 509 s | 0,05″/pixel | 5/5 | +0,102 | +0,106 |

Il segno della differenza di Pearson, calcolata come pixfrac 1,0 meno 0,7, si trasferisce da N11B a Orione a 0,05″. A 0,10″ il segno varia tra sorgenti. I rapporti mantengono le esclusioni del campione precedente e i risultati individuali. Rimangono da verificare la generalizzazione su più coppie e campi, la covarianza propria del rivelatore e il confronto con PixInsight.

Riproduzione con `python -I -S -B misura.py BASE_ORIONE METODO_N11B ARCHIVIO RUNTIME_ASTROPY RUNTIME_DRIZZLE RUNTIME_SCIPY OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.