# BKL-046 MARS · Sorgenti Gaia sulla sagoma ZTF e diagnostica DQ

I 17 coni Gaia DR3 archiviati sono stati deduplicati per sorgente, proiettati sulla WCS delle pose originali Orion e M20 e confrontati con le rispettive maschere DQ. La proiezione usa coordinate ICRS all'epoca della posa con propagazione tangenziale del moto proprio quando disponibile. Le posizioni prive di moto proprio restano all'epoca J2016. Non sono stati modellati parallasse e velocità radiale. La WCS delle maschere coincide con quella scientifica sulla griglia verificata. I coni coprono tutti i 4.225 punti di griglia controllati in ciascun campo. [Gaia DR3](https://irsa.ipac.caltech.edu/data/Gaia/dr3/gaia_dr3_source_colDescriptions.html) · [Convenzioni pixel WCS](https://docs.astropy.org/en/stable/wcs/index.html)

| Campo, Gaia G ≤ 14,91 con entrambi i flag XP | Nei coni | Sul FITS | DQ interamente zero entro 7 px | Maschera ZTF per sorgenti entro 7 px |
| --- | ---: | ---: | ---: | ---: |
| Orion | 664 | 379 | 0 | 314 |
| M20 | 7.912 | 3.242 | 1 | 3.139 |

La differenza nasce principalmente dai flag che marcano il segnale di una sorgente. In Orion tutte le 379 sorgenti sul FITS hanno il bit 1 sul pixel centrale. In M20 lo hanno 3.238 delle 3.242 sorgenti. Il valore 6141 della guida ZTF permette i bit 1 e 11 e continua a scartare i flag di contaminazione documentati. Il banco ha verificato che nei due FITS non compaiano bit superiori non documentati. Il criterio DQ zero resta una selezione conservativa per misure di fondo. Per le misure stellari, il soggetto definitivo deve dichiarare esplicitamente quali bit accetta. [Guida pixel mask ZTF, sezione 10.3](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_explanatory_supplement.pdf#page=78)

I conteggi riguardano il catalogo archivistico, la geometria e la qualità geometrica della stessa posa. La disponibilità degli XPSD locali, l'elenco di calibratori effettivamente scelti da SPFC, il valore fotometrico delle stelle e l'esito nativo MGC restano da verificare. La seconda esecuzione ha prodotto gli stessi byte. Nessuna esecuzione di PixInsight o richiesta R4.
