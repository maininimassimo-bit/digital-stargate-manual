# BKL-046 · SMP31 · Scarti spaziali delle ricostruzioni reali

Le 17 ricostruzioni con maschere DQ delle pose effettivamente sature
sono state ricalcolate e confrontate con la stessa posa separata da
590,7106 s, sul supporto comune e alla PSF del confronto originale.
Il flusso integrato riproduce le 51 misure pubblicate entro 1e-12
in errore frazionario. Le statistiche spaziali sono calcolate senza
adattare scala, centri o geometria al residuo nebulare.

| Raggio | Entro ±5% sul flusso integrato | Di questi, somma scarti assoluti >5% | Di questi, almeno un quadrante oltre ±5% |
| --- | ---: | ---: | ---: |
| 1,5″ | 0/17 | — | — |
| 2,5″ | 14/17 | 14/14 | 8/14 |
| 3,5″ | 15/17 | 15/15 | 11/15 |

Nei casi entro soglia integrata, la somma degli scarti assoluti
raggiunge il 14,67% a 2,5″ e il 17,22% a 3,5″, normalizzata al
flusso complessivo del riferimento. Per i quadranti, la normalizzazione
usa il flusso del rispettivo quadrante. La metrica per pixel include
rumore, ricampionamento, registrazione e differenze residue di PSF.
Le incertezze e la covarianza per pixel non sono stimate. Si conserva
un unico riferimento lungo e non si certificano struttura intrinseca
o artefatti causa per causa.

Due esecuzioni hanno restituito il medesimo SHA-256 per il JSON:
0a20be95d647776ed590c8b53dcf6d67360721ef592c31a55a1502467b8bf3c3.
