# BKL-046 · Incertezza del centro e fase Drizzle in N11B

Il protocollo fissa le due pose F660N già individuate dal confronto N11B, il raggio di 0,25″, la scala di 0,025″ per pixel, pixfrac 0,7 e le fasi 0 e 0,5. Per ciascuna posa usa 1.024 realizzazioni gaussiane dell'ERR FLC sui medesimi pixel. Tre calcoli appaiati propagano il solo centro, i soli pixel con fondo rifittato e il caso con centro e pixel insieme. Il caso congiunto usa la stessa realizzazione per centro, fondo e fotometria. Le maschere DQ e gli anelli restano quelli fissati. [Struttura SCI, ERR e DQ di ACS](https://hst-docs.stsci.edu/acsdhb/chapter-2-acs-data-structure/2-2-acs-file-structure)

L'apertura sui pixel quadrati di uscita usa l'integrale analitico del cerchio. Il controllo verifica l'area totale e confronta i risultati senza perturbazioni con la quadratura del confronto precedente. Il risultato misurato è la variazione dopo nuova ricostruzione meno la variazione spostando soltanto l'apertura sulla griglia fissa.

| Posa | Fase | Intervallo centrale al 95% con centro e pixel, punti percentuali |
| --- | ---: | ---: |
| j8dj01xgq | 0 | −4,404 … −3,763 |
| j8dj01xgq | 0,5 | +3,620 … +4,038 |
| j8dj01xiq | 0 | −4,316 … −3,627 |
| j8dj01xiq | 0,5 | +3,654 … +4,043 |

Le deviazioni standard del centro sono 0,45–0,59 millisecondi d'arco per coordinata. Tutte le realizzazioni hanno supporto e le due esecuzioni hanno prodotto rapporti byte per byte identici. L'inversione di segno resta presente nelle due pose sotto il modello ERR diagonale. Gli intervalli sono condizionati sulle due pose selezionate e non includono la covarianza propria dei FLC, errori sistematici WCS o una popolazione indipendente di sorgenti. Il confronto nativo PixInsight resta soggetto all'ammissione R4.