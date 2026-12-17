# BKL-046 · Covarianza dei residui ricampionati in N11B

Confronto fra le visite HST ACS sullo stesso reticolo, dopo la [traslazione congelata](../n11b-acs-allineamento-visite-20261203/). Per ogni banda il confronto usa la stessa maschera per le due interpolazioni. Esclude il 5% dei pixel con dettaglio più forte nella media delle visite e rimuove un piano locale in ciascun blocco disgiunto da 32 × 32 pixel.

| Banda | Blocchi | Correlazione mediana fra vicini lungo X, più vicino → bilineare | Varianza mediana delle somme 4 × 4 rispetto al modello di pixel indipendenti |
| --- | ---: | ---: | ---: |
| F550M | 120 | 0,22 → 0,32 | 1,63 → 1,66 |
| F658N | 117 | 0,36 → 0,45 | 2,82 → 3,38 |
| F660N | 115 | 0,28 → 0,39 | 1,94 → 2,54 |
| F814W | 120 | 0,12 → 0,35 | 1,04 → 1,36 |

Il rapporto conserva anche le misure lungo Y e gli intervalli interquartili. I residui includono struttura astronomica, differenze di PSF e difetti di registrazione oltre al rumore. Il confronto isola la scelta dell'interpolazione nella rianalisi degli stessi ritagli, senza stimare il rumore puro del rivelatore o la varianza del flusso assoluto.

Riproduzione con directory di uscita, runtime Astropy/NumPy, directory SciPy e radice dell'archivio fisico. Nessuna esecuzione nativa.
