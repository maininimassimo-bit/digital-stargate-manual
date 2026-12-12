# BKL-046 · Rilettura combinata dei membri v571 da GitHub

Il verificatore ha riletto 46 blob distinti dal commit della PR #659. Ha verificato dimensioni e SHA-256 dei membri storici e ha decodificato anche i sette array contenuti nel file NPZ pubblicato. Le due esecuzioni hanno prodotto lo stesso riscontro.

| Perimetro | Recuperabili dal commit | Ancora da trasferire |
|---|---:|---:|
| Membri diretti della capsula | 22 | 10 |
| Occorrenze annidate | 64 | 5 |

Delle 64 occorrenze annidate, 43 corrispondono a blob Git diretti e 21 a sette array ripetuti in più contenitori storici. La rilettura di un array non prova la disponibilità del contenitore storico originale. Nei 15 residui figurano la conoscenza mista, tre contenitori, due membri ESA e nove membri la cui provenienza di contenuto è in revisione.

La capsula intera non è stata riletta da GitHub. Nessun publisher è stato eseguito. [Commit dei contenuti riletti](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/c0d633dbc6b9f53ffaef489eed1a75285359c05e)
