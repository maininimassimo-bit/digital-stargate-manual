# BKL-046. Stabilità degli errori nelle ali PSF F606W

Usiamo le 16 sorgenti qualificate nella posa breve di 47 Tuc e le sei della Grande Nube di Magellano. Il controllo senza perturbazioni riproduce le scelte di griglia e gli errori pubblicati. Per ogni sorgente e per ciascuna delle cinque stime del fondo, aggiungiamo 512 perturbazioni gaussiane con deviazione standard ricavata dagli ERR corretti per l'area dei pixel. Usiamo la stessa perturbazione per entrambi i modelli e per tutti i fondi. A ogni ripetizione ricalcoliamo ampiezza e scelta nella griglia sul nucleo. Il centro, la maschera, le griglie candidate e la selezione delle sorgenti sono quelli già verificati.

| Campo | Esito discordante sul dato originale | Almeno 487/512 con il fondo globale | Almeno 487/512 simultaneamente con tutti i fondi |
|---|---:|---:|---:|
| 47 Tuc | 16/16 | 11/16 | 11/16 |
| Grande Nube di Magellano | 5/6 | 5/6 | 4/6 |

Per una sorgente della Grande Nube il modello a fuoco variabile migliora ambedue le metriche in almeno 487 simulazioni in ognuno dei cinque casi considerati separatamente. Per le altre sorgenti il rapporto conserva i segni congiunti, i quantili delle differenze e il numero di modelli selezionati. Le due esecuzioni hanno dato gli stessi byte.

Le percentuali misurano la stabilità sotto le ipotesi di questo test. Il modello diagonale degli ERR e le cinque stime discrete del fondo lasciano aperte covarianza spaziale, incertezze sistematiche, stima del centro, selezione del campione e variabilità fra visite. Non è stato eseguito PixInsight. Per l'origine degli ERR si veda HST WFC3 Data Handbook, sezione 2.2.3, https://hst-docs.stsci.edu/wfc3dhb/chapter-2-wfc3-data-structure/2-2-wfc3-file-structure.

Riproduzione con Python 3.12, NumPy 2.3.5 e Astropy 7.2.0 su DSG-Shared, OPENBLAS_NUM_THREADS=1. Passare a misura.py, nell'ordine, protocollo.json, la directory degli archivi su H, la directory BKL046-WFC3-EE-ammassi-v1, la directory BKL046-WFC3-LMC-F606W-PSF-v1, le dipendenze BKL046-ACS-WFC-runtime-7.2.0 e un nuovo percorso di rapporto. Passare a consolida.py la directory contenente i due rapporti riscontro-1.json e riscontro-2.json.
