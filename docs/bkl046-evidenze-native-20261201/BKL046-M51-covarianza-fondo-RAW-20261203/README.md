# BKL-046 · Verifica empirica della covarianza sul fondo di M51

Il controllo usa le tre pose RAW e la similarità già collaudata sui ritagli. La griglia contiene 315 posizioni fissate. Il rumore di ogni posa e canale è stimato con la MAD delle differenze tra campioni contigui della stessa parità, nell'anello esterno 17–23 pixel. Si confrontano i flussi di fondo misurati con le incertezze previste per l'apertura a raggio 6 e l'anello medio 9–13 pixel. Si escludono le posizioni senza margine geometrico o con un campione interno oltre 12 volte la stima del rumore sopra il fondo. Restano 276 aperture rosse e 274 blu.

| Canale | Dispersione robusta con covarianza | Dispersione robusta con sola diagonale | Rapporto mediano fra incertezze previste |
| --- | ---: | ---: | ---: |
| Rosso | 1,16 | 3,07 | 2,63 |
| Blu | 1,02 | 2,64 | 2,64 |

La dispersione è calcolata sui flussi divisi per le rispettive incertezze previste, per cui 1 indica accordo di scala. Il rapporto conserva i flussi, le stime del rumore e le due varianze per ogni posizione ammessa. Il risultato è condizionato alle posizioni selezionate, ai tre RAW e al fondo medio. Restano aperti il comportamento con fondo mediano, il rumore sul segnale stellare e la verifica nel prodotto nativo. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output` e verifica i file di ingresso e il decoder mediante SHA-256.
