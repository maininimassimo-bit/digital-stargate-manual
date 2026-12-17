# BKL-046 — Bias e flat incrociati sui residui spaziali ZTF

Il banco estende da quattro a sedici le combinazioni delle mappe bias e flat già identificate per ogni campo. Le quattro combinazioni della stessa posa riproducono esattamente il rapporto precedente. Le dodici incrociate sono controlli controfattuali, ottenuti applicando la stessa combinazione alle due notti di ciascun confronto. Le celle, i pixel DQ ammessi e la geometria restano comuni. Per ogni confronto si cambia inoltre una sola mappa per volta, tenendo fissa l'altra, per 24 confronti appaiati per componente.

| Campo | Celle comuni | Intervallo dei massimi P90 al variare del bias, DN | Al variare del flat, DN |
| --- | ---: | ---: | ---: |
| M20 | 60 | 0,186–0,204 | 0,110–0,220 |
| Orion | 1188 | 0,162–0,283 | 1,573–4,189 |

Il residuo misura la mappa di contrasto fra notti dopo averne sottratto la mediana. Per Orion il massimo cambiamento associato al flat supera quello del bias in tutte e tre le coppie. Per M20, due coppie sono più sensibili al bias nel campione. Il massimo cambiamento del P90 rispetto al residuo di partenza passa dal 34,71% al 34,81% in Orion e rimane al 33,75% in M20. Il massimo cambiamento della mediana appaiata fra notti è 1,354 DN in Orion e 0,790 DN in M20.

L'isolamento è computazionale e riguarda la sostituzione lineare dello stadio ad alta frequenza. Le mappe di una componente variano condizionatamente all'altra e i casi non sono osservazioni indipendenti. Restano da qualificare starflat, contributi successivi della pipeline, dose ottica e prova nativa. Nessuna chiusura scientifica.

Per riprodurre da DSG-Shared, eseguire misura.py con Python 3.12 e il percorso di uscita. I dati e i rapporti precedenti sono verificati per SHA-256. Due esecuzioni hanno prodotto gli stessi byte. [Rapporto spaziale precedente](../bkl046-ztf-calibration-centered-spatial-20261207/riscontro.json)
