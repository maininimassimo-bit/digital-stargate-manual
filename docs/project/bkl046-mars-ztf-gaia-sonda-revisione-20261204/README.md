# BKL-046 MARS · Sonda Gaia per la revisione della prova nativa

La sonda è una funzione da integrare nel launcher revisionato di PixInsight. Non ha un avvio automatico. Riceve il riferimento dei 17 coni e i quattro percorsi XPSD già verificati dal chiamante. Interroga Gaia DR3/SP prima e dopo le ricerche, controlla il profilo dei file e la griglia 336–1020 nm a passo 2 nm. Per ogni cono conserva coordinate, magnitudine G e presenza di un vettore finito e non identicamente nullo. Non esporta i valori degli spettri.

Il collaudo esegue in Node i 17 coni reali con un oggetto Gaia simulato. Verifica il rifiuto di profilo non valido, dati spettrali mancanti, percorsi diversi o cambiati, griglia errata, ricerca fallita, cono vuoto, raggiungimento del limite, sorgente fuori cono e spettri non finiti o tutti nulli. Due esecuzioni hanno prodotto lo stesso riscontro.

Il launcher dovrà vincolare le impronte del riferimento e dei quattro XPSD, conservare l'esito con la prenotazione R4 e associare le sorgenti locali al riferimento astrometrico e al campione effettivamente usato da SPFC. La verifica del vettore indica disponibilità, non validità fotometrica. Il ramo nativo della sonda deve ancora essere collaudato. Nessuna modifica all'installazione di PixInsight o richiesta R4. [Riferimento Gaia dei 17 coni](../bkl046-mars-ztf-gaia-controllo-coni-20261204/README.md)
