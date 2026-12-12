# BKL-046 · Copertura Square M42 con esclusioni sui CR2 originali

Il controllo usa i 16 CR2 con impronta verificata, il decodificatore LibRaw 0.21.4 e le stesse 187 traiettorie stellari. Per ciascun contributo Square, applica una regola di censura esplicita sul valore nativo: il pixel deve essere dentro il sensore, sopra il livello del nero della sua fase Bayer e almeno 16 unità sotto il livello del bianco. La copertura senza censura è stata riprodotta prima del confronto.

| Pixfrac | Intersezioni sotto o al livello del nero | Aperture complete R/G/B | Complete dopo aver omesso una posa qualsiasi |
| --- | ---: | ---: | ---: |
| 0,7 | 20 | 182 / 187 | 161 / 187 |
| 1,0 | 27 | 187 / 187 | 187 / 187 |

Nelle finestre esaminate nessuna intersezione è stata esclusa per saturazione o bordo. Il conteggio delle intersezioni non rappresenta il numero di pixel fisici unici. La soglia influenza poco i pesi di alcune celle ma lascia invariata la copertura. La censura è uno scenario di sensibilità sui valori grezzi. Restano da qualificare maschera DQ, flat, flusso e comportamento PixInsight nativo.

Due esecuzioni hanno prodotto rapporti byte-identici. [Confronto geometrico di partenza](../bkl046-cfa-m42-square-supporto-locale-20261205/riscontro.json)
