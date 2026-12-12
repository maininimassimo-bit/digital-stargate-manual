# DECam S12 — covarianza introdotta dal ricampionamento

BKL-046, asse NOISE_FLUX/1. Tre coppie fissate in v518, con scienza, DQ e varianza inversa verificati byte per byte. Le due WCS FITS portano una griglia di aperture della posa di riferimento nelle coordinate della seconda posa. Si misura solo la seconda posa, confrontando vicino più prossimo e interpolazione bilineare sulla stessa griglia e con lo stesso supporto valido. I raggi 8 e 12 e l’anello 18–24 sono quelli di v556. Le misure usano le strisce dispari come insieme di verifica.

La varianza diagonale dopo interpolazione somma le varianze dei pixel di uscita come se fossero indipendenti. La varianza composta raggruppa prima tutti i coefficienti riferiti allo stesso pixel originale e applica poi la varianza fornita dalla mappa di quel pixel. In questo modo include la covarianza introdotta dalla condivisione di pixel nativi, condizionatamente alla maschera osservata e all’ipotesi di covarianza iniziale diagonale. I controlli sintetici verificano sia la somma sia la differenza di due pixel interpolati e il caso del vicino più prossimo.

| Programma | Controlli per raggio | Sigma bilineare composto / diagonale, raggio 8 / 12 | Dispersione del fondo / sigma composto, raggio 8 / 12 |
| --- | ---: | ---: | ---: |
| 2020B-0253 | 430 | 1,468 / 1,474 | 1,397 / 1,608 |
| 2021A-0244 | 199 | 1,456 / 1,462 | 1,464 / 1,497 |
| 2021A-0923 | 293 | 1,493 / 1,498 | 1,482 / 1,526 |

Il sigma composto bilineare è mediamente più alto del 46–50% secondo le mediane delle verifiche. La dispersione empirica normalizzata scende da 2,08–2,39 con il calcolo diagonale a 1,40–1,61 con i coefficienti composti. Il rapporto mediano tra i due sigma è 1,000 per il vicino più prossimo in tutti e sei i gruppi. La dispersione residua dopo propagazione resta fuori dalla tolleranza ±10% per la bilineare. Restano da verificare la covarianza già presente nei pixel di ingresso e la copertura degli intervalli per i flussi delle sorgenti ricampionate.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `5108231bceac6c910cb17e827a709f0cfb187673f742fd7aa2de81a4b4b04f8e`.
