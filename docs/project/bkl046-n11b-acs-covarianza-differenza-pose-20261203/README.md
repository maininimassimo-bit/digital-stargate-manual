# BKL-046 — N11B ACS, differenze tra pose della stessa visita

Due coppie per filtro, una da 348 s e una da 465 s per visita. Si confrontano i tassi ai medesimi pixel, senza interpolazione, dopo verifica degli offset WCS. Si mantengono le 32 finestre a dispersione minore della prima posa per ogni combinazione visita, filtro, CCD e soglia di clipping. Gli offset WCS mediani vanno da 0,022 a 0,086 pixel. La differenza è normalizzata con ERR in tasso sommati in quadratura e misurata sulla stessa maschera delle singole pose e del controllo simulato.

| Filtro | Rapporto di varianza 2 × 2 nelle singole pose | Nelle differenze | Controllo indipendente | Dispersione robusta della differenza normalizzata |
| --- | ---: | ---: | ---: | ---: |
| F658N | 1,058–1,327 | 0,994–1,005 | 0,985–1,006 | 1,001–1,037 |
| F660N | 1,013–1,078 | 0,994–1,013 | 0,985–1,016 | 0,979–1,005 |

La differenza sopprime gran parte della struttura correlata osservata nelle singole pose. I coefficienti misurati nelle singole esposizioni e propagati nel riscontro precedente restano quindi uno scenario di sensibilità. Trattarli come pura covarianza casuale in ingresso può trasferire al rumore una parte della struttura condivisa. La sottrazione annulla anche eventuali errori di calibrazione condivisi, quindi non consente di convalidare gli ERR per ogni posa, né il bilancio di errore nelle aperture stellari.

Due esecuzioni hanno prodotto rapporti completi identici su H:. SHA-256 `3fa74c69c9022c9fcc218b4bf14de2b6e9cc7c609ba51b3e57414afae0282249`. Nessuna esecuzione PixInsight o chiusura scientifica.
