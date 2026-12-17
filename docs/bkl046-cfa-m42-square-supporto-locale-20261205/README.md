# BKL-046 · Copertura Square sui dither misurati di M42

Le traiettorie Gaia di 187 stelle nelle 16 pose misurate forniscono traslazioni locali per un modello geometrico Square. Il modello usa RGGB, una griglia 8 × 8 a mezzo pixel nativo e peso uguale per posa. I controlli sintetici hanno riprodotto sia la copertura 25%/50%/25% delle pose coincidenti sia quella completa delle quattro fasi. A pixfrac 1 la somma sulle tre bande coincide con l'area della cella.

| Pixfrac | Aperture complete in R, G e B | Complete omettendo una posa qualsiasi | Pose effettive mediane R/B e G |
| --- | ---: | ---: | ---: |
| 0,7 | 182 / 187 | 161 / 187 | 3,61 e 7,00 |
| 1,0 | 187 / 187 | 187 / 187 | 5,87 e 11,31 |

La numerosità effettiva dei contributi usa il quadrato della somma dei pesi di sovrapposizione diviso per la somma dei quadrati. A pixfrac 0,7 la perdita di una posa rivela la minore ridondanza nelle bande R/B. Il calcolo usa traslazioni in una piccola finestra centrata su ciascuna stella, senza deformazione affine locale o DQ del rivelatore. Non misura il flusso e non sostituisce una verifica di Drizzle in PixInsight.

Due esecuzioni hanno prodotto rapporti byte-identici. [Traiettorie Gaia e fasi CFA](../bkl046-cfa-m42-fasi-misurate-20261205/riscontro.json)
