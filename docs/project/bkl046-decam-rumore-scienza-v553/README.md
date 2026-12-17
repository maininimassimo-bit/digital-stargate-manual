# DECam S12 — dispersione del fondo in aperture scientifiche

BKL-046, asse NOISE_FLUX/1. Misura sulle sei visite DECam r-band InstCal già fissate in v519. Si usano finestre centrali sulla griglia nativa, senza ricampionare. Per ogni tassello 64 × 64 vengono tenuti i pixel finiti con DQ 0, si stima un piano locale con due iterazioni e si escludono gli scarti oltre cinque dispersioni MAD. Sono ammesse solo le aperture con tutti i pixel validi dopo le esclusioni.

Per ogni tassello, la somma dei residui è divisa per la previsione di pixel indipendenti, data dalla dispersione robusta di un pixel moltiplicata per il lato dell’apertura. La dispersione robusta delle somme così normalizzate è misurata separatamente sulle file pari e dispari di tasselli. Il confronto usa le file pari come riferimento e le file dispari come verifica spaziale nella stessa esposizione.

| Lato in pixel | Dispersione rispetto al modello di pixel indipendenti | Rapporto tra verifica e riferimento | Visite entro ±10% |
| ---: | ---: | ---: | ---: |
| 4 | 1,154–1,221× | 0,974–0,999 | 6/6 |
| 8 | 1,317–1,464× | 0,965–0,992 | 6/6 |
| 16 | 1,533–1,843× | 0,957–0,994 | 6/6 |

Per lato 16 si contano 7.430–8.367 aperture per partizione e visita. La stabilità osservata riguarda la dispersione del fondo selezionato entro le singole visite. Il risultato include eventuali sorgenti deboli residue e gli effetti della stima locale del fondo. La calibrazione delle incertezze delle sorgenti e il confronto con le mappe di peso ufficiali restano aperti.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `154104656cd3a7bbcdab9037e62a573aeb3d4ce8a49887cb17ac48b82cfb24e3`.
