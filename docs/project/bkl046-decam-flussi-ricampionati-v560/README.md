# DECam S12 — incertezza fotometrica dopo ricampionamento

BKL-046, asse NOISE_FLUX/1. Tre coppie InstCal in banda r, fissate in v518. La prima esposizione rimane sulla griglia nativa in entrambi i confronti. Nella seconda, le aperture vengono misurate sia sulla griglia nativa sia sulla griglia della prima posa, usando interpolazione bilineare e lo Jacobiano locale delle WCS per il rapporto delle aree dei pixel. Il rapporto misurato varia fra 0,99917 e 1,00153. Si mantengono le stesse sorgenti di riferimento e di verifica di v556, incluse tutte le 256 sorgenti di verifica per raggio.

Per ogni variante il fattore fotometrico fra pose è stimato sulle sole strisce pari. Le strisce dispari sono usate per la verifica. Sui flussi ricampionati si confrontano la varianza diagonale in uscita e la varianza ottenuta raggruppando i contributi che provengono dallo stesso pixel nativo. Il flusso e il residuo sono identici fra questi due modelli. La propagazione è condizionata alla maschera osservata e assume una covarianza iniziale diagonale.

| Programma | Raggio | Dispersione normalizzata nativa | Bilineare diagonale | Bilineare composta |
| --- | ---: | ---: | ---: | ---: |
| 2020B-0253 | 8 | 1,684 | 1,716 | 1,493 |
| 2020B-0253 | 12 | 1,334 | 1,391 | 1,173 |
| 2021A-0244 | 8 | 1,264 | 1,380 | 1,157 |
| 2021A-0244 | 12 | 1,401 | 1,437 | 1,181 |
| 2021A-0923 | 8 | 1,023 | 1,352 | 1,149 |
| 2021A-0923 | 12 | 1,143 | 1,439 | 1,262 |

La propagazione della covarianza aggiunta dal ricampionamento aumenta il sigma combinato mediano del 16–19%. Migliora tutti e sei i confronti bilineari, ma nessuno rientra in ±10% dalla dispersione unitaria. I P95 del residuo di flusso sono 2,75–4,27% in nativo e 3,05–4,59% dopo ricampionamento. Restano aperti il modello di covarianza nei pixel originali e la separazione fra effetti sul profilo, rumore del fondo e rumore delle sorgenti.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `e7b1b489d58f70615e45e1fe7c412e759aff266fb67a0dc2b445cd5a46a7ac5d`.
