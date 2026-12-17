# BKL-046 · IC 1805, ricostruzione dopo il taglio G1/G2

Il replay rilegge l’archivio RAW e riproduce il risultato originale prima di confrontare le aperture ricostruite. Il taglio G1/G2 entro 0,30 pixel conserva 1.066 ingressi stellari tra quelli usati dalla ricostruzione. Il controllo assume lo stesso numero di ingressi per stella e metà e li distribuisce in modo uniforme lungo la sequenza di associazioni disponibili. Il controllo e il taglio condividono 814 ingressi. Restano fissi i kernel e le larghezze gaussiane originali.

Le finestre con supporto completo scendono da 256 a 207–208 per parità. Restano 198–200 finestre comuni a tutti e tre gli stack e 30 aperture stellari comuni. Il confronto usa queste finestre comuni anche per la baseline.

| Nucleo | Deposito filtrato | Bilineare con dispersione inferiore su 8 casi, tutti gli ingressi / taglio / controllo |
| --- | --- | --- |
| 3 × 3 | 1,00 px | 2 / 6 / 4 |
| 3 × 3 | 0,70 px | 3 / 6 / 4 |
| 5 × 5 | 1,00 px | 4 / 3 / 4 |
| 5 × 5 | 0,70 px | 4 / 3 / 3 |

Con il taglio, il massimo tra gruppi del P90 di differenza assoluta di flusso fra bilineare e deposito filtrato arriva all’1,653%, rispetto allo 0,489% con tutti gli ingressi e all’1,306% nel controllo. Per il raggio RMS arriva allo 0,645%, rispetto allo 0,292% e all’1,126%. Sono confronti entro lo stesso supporto e fra metodi, con calibrazione provvisoria. Il controllo riduce la confusione col numero di pose ma non rende indipendenti i campioni. Il taglio non dà un vantaggio uniforme tra nuclei o kernel.

Due esecuzioni hanno prodotto lo stesso rapporto. Per riprodurre usare verifica.py con gli argomenti del replay originale, sostituendo l’ultimo output con il rapporto delle due parità e un nuovo output. I risultati provengono dal replay Python, con zero avvii di PixInsight e zero chiusure scientifiche. [Copertura prima della ricostruzione](../cfa-ic1805-copertura-parita-20261203/README.md)
