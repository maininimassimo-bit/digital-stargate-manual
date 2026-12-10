# BKL-046 — Posa F606W da un secondo per le scie GO9433

Il controllo geometrico v470 è stato riprodotto dai FITS su H e K. Le coordinate dei 24 pixel saturi coincidenti nelle pose da 10 secondi e da 340 secondi sono identiche tra le due riproduzioni.

La ricerca MAST per programma 9433 e 10775 e filtro F606W ha restituito 368 righe. Il FITS `j6mfa8v8q_flt.fits`, della visita A8 del programma 9433, è una terza acquisizione da un secondo. I quattro gruppi di coordinate cadono sui chip attivi. Nelle posizioni previste tutti i pixel hanno DQ zero e nessuna finestra di 7×7 attorno a quei pixel contiene il bit di saturazione 256.

Il confronto usa il WCS dei FITS. Rimangono da eseguire la registrazione su stelle di controllo, la verifica che il nucleo appartenga alla stessa sorgente e la fotometria con incertezza e controllo di contaminazione. I risultati attuali qualificano la posa A8 come candidata per quelle verifiche. La ricerca per posizione terminata per timeout lascia aperta la copertura di programmi ulteriori.

Il risultato del FITS A8 è stato riprodotto dalle due copie fisiche con il medesimo SHA-256 `fd853edb261d5eacc245c9a88776872f9b0681569fea3e673f1b2a63023fd0aa`. Il FITS pesa 168.442.560 byte e rimane nei due archivi, con SHA-256 `3fab4b2901177e6072c656d534f8f5c68677e5b102c3823a84739dc80118399f`.

Dati HST/ACS ottenuti dall'archivio Mikulski Archive for Space Telescopes dello Space Telescope Science Institute. [FITS A8 presso MAST](https://mast.stsci.edu/api/v0.1/Download/file?uri=mast%3AHST%2Fproduct%2Fj6mfa8v8q_flt.fits)
