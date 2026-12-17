# BKL-046 — Verifica UVIS sulle esposizioni F814W riservate

Per SN 2004et e SN 2009ib, la terza esposizione F814W sostituisce la seconda e la prima resta il riferimento comune. Il codice ha riprodotto esattamente i punteggi originali prima di leggere le nuove esposizioni. I modelli locali ed esterni sono ricostruiti solo dai blocchi di stima e calibrazione delle coppie iniziali. Sulle nuove misure si calcola soltanto il punteggio. Il campionatore mantiene le maschere DQ d'archivio e la covarianza completa del ricampionamento.

| Campo | Raggio | Campo esterno, coppia iniziale su aperture coincidenti | Campo esterno, nuova coppia su aperture coincidenti | Campo esterno, nuova coppia su tutte le aperture |
| --- | ---: | ---: | ---: | ---: |
| SN 2004et | 3 px | 229/231 | 227/231 | 328/333 |
| SN 2004et | 5 px | 256/270 | 247/270 | 326/357 |
| SN 2004et | 9 px | 257/265 | 251/265 | 344/366 |
| SN 2009ib | 3 px | 197/207 | 202/207 | 292/300 |
| SN 2009ib | 5 px | 238/245 | 235/245 | 310/325 |
| SN 2009ib | 9 px | 266/276 | 264/276 | 351/366 |

Le 2.047 valutazioni sulle aperture nuove includono 1.494 confronti con le stesse coordinate nella coppia iniziale. Il modello condizionato al gradiente calibrato sull'altro campo raggiunge il 95% nominale in quattro condizioni aggregate su sei. SN 2004et resta sotto la soglia per i raggi di 5 e 9 pixel, anche sul sottoinsieme coincidente. Il blocco peggiore scende al 60%. Poiché le due coppie di ciascun campo condividono la prima posa, il confronto isola il cambio di una posa nella stessa visita. Per attestare la copertura tra visite servono coppie senza esposizioni condivise.

Due ricalcoli su DSG-Shared hanno prodotto gli stessi byte. Il programma misura.py riceve una nuova directory di output con il protocollo, la radice del materiale su O e quella degli archivi su H. L'asse NOISE_FLUX/3 resta aperto. Zero esecuzioni native e zero chiusure scientifiche. [Prova sulle coppie iniziali](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ce166b57c106baab284bf0480b2708e84d3fabe7)

Rapporto SHA-256 `3ada2438ccafe7a0a3115bcee1ca29436c47f0aa3f96135155c1894729537c60`. Fascicolo `BKL046-UVIS-covarianza-F814W-esposizioni-riservate-v1.zip` verificato su H fisico. SHA-256 `af508166a887b6e756ef384723ed24a052c34ce416bcbfd9bd2986b75812a51b`.
