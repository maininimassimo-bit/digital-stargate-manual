# DECam S12 — covarianza stimata sul fondo selezionato

BKL-046, asse NOISE_FLUX/1. La forte sovrastima v561 era emersa da un confronto fra tasselli con esclusione iterativa degli scarti e aperture di fondo selezionate con filtri aggiuntivi. Qui si stimano le autocovarianze soltanto su aperture delle strisce pari che soddisfano gli stessi filtri di basso contrasto e qualità applicati alle aperture di verifica. La stima usa il nucleo e i pixel accettati dell’anello, sottrae un piano e applica le stesse finestre di Bartlett e la stessa propagazione di v561. Le strisce dispari, i conteggi e le dispersioni diagonali di riferimento di v561 sono riprodotti.

| Raggio | Pesi diagonali ufficiali | Covarianza fino a 8 pixel | Covarianza fino a 24 pixel | Fattore empirico diretto in apertura |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 1,456–1,661 | 0,950–1,129, 4/6 | 0,807–1,010, 5/6 | 1,012–1,076, 6/6 |
| 12 | 1,564–1,867 | 1,049–1,205, 2/6 | 0,891–1,091, 5/6 | 0,946–1,126, 5/6 |

La dispersione osservata è divisa per il sigma previsto. I conteggi indicano le visite entro ±10% dall’unità. Per la covarianza fino a 24 pixel, passano 10/12 verifiche contro 0/12 nella costruzione v561. Il fattore scalare diretto, stimato sulle aperture di calibrazione dello stesso raggio, passa 11/12. Le correlazioni adiacenti nelle misure di calibrazione scendono a 0,034–0,075 in x e 0,038–0,076 in y. Ciascuna visita fornisce 632–737 aperture di calibrazione.

Oltre al filtro sul contrasto, cambia il supporto su cui viene stimato il piano e l’autocovarianza. Il confronto verifica l’effetto congiunto di queste scelte e non attribuisce il miglioramento a un singolo filtro. Il risultato è interno alle singole visite e riguarda il fondo. Rimangono da verificare la copertura su sorgenti e la validità con WCS e programmi osservativi indipendenti.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `2a0fc1e6b8a19105a3c1c420266758ca82261d886179c274451c0884349ac399`.
