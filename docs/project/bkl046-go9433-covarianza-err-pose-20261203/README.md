# BKL-046 — Controllo della covarianza ACS su GO-9433 / NGC 104

Il controllo usa due pose da 10 s e sei pose da 340 s in F606W, nelle visite 01 e 95. Sono immagini ACS/WFC FLT di un campo diverso da N11B. Per ogni visita e CCD, le 32 finestre 64 × 64 a minore dispersione nella posa breve sono confrontate alle stesse coordinate del rivelatore nelle tre pose lunghe. Tutte le 32 finestre sono valide in ciascuna coppia. Detrend, residui standardizzati con ERR e controllo Gaussiano a pixel indipendenti riprendono il protocollo N11B.

Il rapporto è la varianza della somma di quattro residui in blocchi 2 × 2, divisa per la somma delle quattro varianze marginali. La tabella riporta gli intervalli delle mediane delle differenze appaiate (lunga meno breve).

| Clipping | Stesso puntamento nominale, 4 confronti | Con offset, 8 confronti | Controllo indipendente, 12 confronti |
| --- | ---: | ---: | ---: |
| 4 MAD scalate | +0,331–+0,654 | +0,355–+0,734 | −0,009–+0,022 |
| 6 MAD scalate | +0,361–+0,898 | +0,431–+0,893 | −0,011–+0,022 |

La crescita compare in entrambe le visite e nei due CCD, anche a uguale puntamento nominale. L'aumento delle correlazioni immediate orizzontali e verticali è coerente con quello della varianza aggregata. La misura include segnale residuo di un campo affollato e possibili effetti della calibrazione. Durata, struttura e regime di rumore non sono separati causalmente. Questi coefficienti non sono trasferibili a N11B senza una verifica locale.

Due esecuzioni hanno prodotto rapporti completi identici su H:. SHA-256 `6c90d307b1144400be81eac7c38926a0d41d6cf8ff7b2609db43acdfb9748113`. Nessuna esecuzione PixInsight o chiusura scientifica.
