# BKL-046 ? PSF ellittiche con verita' fuori griglia

Il confronto usa 6.144 simulazioni appaiate su 24 scene ellittiche. La posizione, la larghezza, l'aspetto e l'orientamento di ogni profilo vero sono fuori dalla griglia dei modelli. La griglia ellittica comprende la griglia circolare. I due modelli condividono dati, rumore di Poisson e di lettura, pesi, scelta della famiglia, stima di centro, fondo e ampiezza.

| Sorgente | Scene | Centro migliora | Centro peggiora | Flusso migliora | Flusso peggiora |
|---|---:|---:|---:|---:|---:|
| 250 elettroni | 12 | 3 | 6 | 5 | 7 |
| 10.000 elettroni | 12 | 1 | 4 | 9 | 3 |

I conteggi confrontano il 90esimo percentile dell'errore, con parita' assegnata alle differenze entro 10^-12. Per la Moffat larga a 10.000 elettroni, l'errore di flusso al 90esimo percentile scende da circa 22% a circa 5% in tutte e tre le fasi. In questo gruppo la stima del centro resta al medesimo livello per la griglia provata. Il flusso e' l'ampiezza totale del profilo stimato.

Una seconda esecuzione riproduce i risultati byte per byte. La verifica ricostruisce 12.288 stime dagli indici dei candidati e dalle ampiezze archiviate. L'esito resta confinato alle sorgenti sintetiche isolate e alle griglie dichiarate. Rimangono da verificare forme reali indipendenti, errori di riferimento e misure native ammesse. PSF_PIXEL/1, PSF_PIXEL/2 e NOISE_FLUX/1 restano aperti.
