# BKL-046 — Contrasti congiunti UVIS1 su GD153 e GRW70

Il confronto usa i residui fotometrici gia corretti per epoca di quattro visite fisiche UVIS1, due per standard. I tre colori di F438W, F606W e F814W sono linearmente dipendenti. Per ciascuna esposizione e apertura si controlla la chiusura x+y=z, poi si misura la norma dei due contrasti ortonormali x/sqrt(2) e (x+2y)/sqrt(6). Si usa la mediana dei punteggi dei dither entro visita e si pesano ugualmente le quattro visite. Il difetto massimo di chiusura e 6,83e-13 mmag.

| Apertura | Risposta nominale | Filtro perturbato | QE perturbata | Entrambe |
| --- | ---: | ---: | ---: | ---: |
| 5 px | 14,05 | 25,33 | 22,81 | 23,04 |
| 10 px | 12,99 | 22,63 | 24,31 | 21,35 |

Punteggi congiunti in mmag, con valori inferiori preferibili. La risposta nominale ottiene il minimo per entrambi gli standard e le due aperture. Ogni ripartizione con una visita esclusa e ogni ripartizione con uno standard escluso seleziona la risposta nominale sul sottoinsieme di addestramento. Questi controlli sono descrittivi e riutilizzano gli stessi quattro gruppi di osservazioni. Restano aperte la generalizzazione ad altri standard, chip ed epoche e la convalida delle curve fisiche. Nessuna prova nativa e nessuna chiusura scientifica.

I due SHA-256 di ingresso sono dichiarati in analizza.py e riscontro.json. Passare alla CLI i due rapporti GD153 e GRW70 di correzione per epoca, in quest'ordine, e il percorso del rapporto di uscita. Due esecuzioni hanno prodotto gli stessi byte.
