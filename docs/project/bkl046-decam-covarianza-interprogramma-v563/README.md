# DECam S12 — trasferimento della covarianza fra programmi osservativi

BKL-046, asse NOISE_FLUX/1. Per ciascuno dei tre programmi InstCal in banda r, le sue due esposizioni sono escluse dalla calibrazione. Si fa la media dei kernel precedentemente stimati su fondo selezionato v562 nelle quattro esposizioni degli altri due programmi. I due programmi di calibrazione hanno uguale peso. Il controllo scalare diretto usa la media dei quattro fattori empirici per raggio. Si conservano le 627–728 aperture sulle strisce di verifica per visita e raggio, con rilettura dei FITS e riproduzione del riferimento diagonale v562.

| Modello | Raggio 8, entro ±10% | Raggio 12, entro ±10% | Totale |
| --- | ---: | ---: | ---: |
| Mappa diagonale ufficiale | 0/6 | 0/6 | 0/12 |
| Covarianza a 8 pixel, altri programmi | 4/6 | 3/6 | 7/12 |
| Covarianza a 24 pixel, altri programmi | 4/6 | 4/6 | 8/12 |
| Fattore diretto per apertura, altri programmi | 6/6 | 5/6 | 11/12 |

Con covarianza a 24 pixel la dispersione normalizzata sui programmi esclusi va da 0,823 a 1,038 a raggio 8 e da 0,891 a 1,155 a raggio 12. Il modello dello stesso raggio massimo stimato sulle strisce pari di ciascuna visita otteneva 10/12 in v562. Il fattore diretto per apertura ottiene 11/12 sia entro visita sia fra programmi, con un gruppo fuori tolleranza nella verifica fra programmi. Il fattore è specifico dell’estimatore di fondo e del raggio. La sua prestazione non determina come propagarlo a forme o profili fotometrici diversi.

Il test misura la trasferibilità fra questi tre programmi sullo stesso rivelatore e filtro. Restano aperte la qualificazione su sorgenti e la generalizzazione ad altri rivelatori, filtri e geometrie. Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `51cb110ff19ae2430b89fe3f32f93a0d99209a29139b1930fc2e524dedd8ed03`.
