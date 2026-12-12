# BKL-046 — Propagazione Drizzle della covarianza residua fra pose N11B

Si ricalcola il rapporto F660N sullo stesso supporto e nelle stesse quattro geometrie, mantenendo identica la risposta lineare agli impulsi, la misura e il contributo ERR diagonale. I sei coefficienti per visita e CCD provengono ora dalle differenze in tasso delle due pose. Per questa analisi di sensibilità, il modello di correlazione è uguale nelle due pose e le fluttuazioni tra esposizioni sono trattate come indipendenti. Le due soglie di clipping definiscono scenari, non intervalli di confidenza.

| Sorgente | Visita | ERR diagonale in ingresso | Modello dalle differenze | Modello dalle singole pose |
| --- | --- | ---: | ---: | ---: |
| 4662155977299073920 | 01 | 5,38–5,58 pp | 5,51–5,74 pp | 5,88–6,19 pp |
| 4662155977299073920 | 02 | 6,63–6,83 pp | 6,74–6,94 pp | 7,02–7,28 pp |
| 4662155977262805504 | 01 | 0,66–0,70 pp | 0,68–0,72 pp | 0,72–0,77 pp |
| 4662155977262805504 | 02 | 0,72–0,75 pp | 0,73–0,76 pp | 0,77–0,80 pp |

Per la sorgente bersaglio, il contributo cresce del 2,45–2,98% nella visita 01 e dell'1,55–1,64% nella visita 02 rispetto al riferimento ERR diagonale. L'aumento è più piccolo di quello ottenuto con i coefficienti delle singole pose. La misura osservata resta identica. La differenza fra pose non identifica i termini di covarianza di ciascuna esposizione e annulla eventuali termini condivisi. L'incertezza della centratura e i sistematici di fondo e PSF restano da quantificare. Nessuna inferenza di significatività o qualifica fotometrica.

Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 `5e9ee15f0912155540f423de5aaa89ca7ca96b529712538af64f5ccf9ca0c2bd`. Nessun avvio PixInsight o chiusura scientifica.
