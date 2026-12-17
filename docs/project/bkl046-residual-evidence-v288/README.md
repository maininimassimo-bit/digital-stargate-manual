# BKL-046 — Rendiconto residuo v288

Cinque evidenze sul rumore correlato sono state rilette dai commit immutabili e confrontate byte per byte con le copie locali. L'addendum registra la propagazione della covarianza per una e due interpolazioni bilineari, l'effetto dei pesi sullo stack WCS e il confronto tra stack e fit congiunto sugli stessi pixel originali. Orione fornisce un riscontro su quattro notti distinte dal campione M20, con lo stesso strumento e filtro. Le prime quattro evidenze usano invece lo stesso insieme di esposizioni M20 e supporti selezionati per ciascuna prova.

Il rendiconto collega i riscontri a CFA_DITHER_DRIZZLE/3 per i soli pesi, a NOISE_FLUX/2 e NOISE_FLUX/3 e ai criteri Owner pertinenti. Conserva 4.920 requisiti e 14.521 criteri di tracciabilità. Restano aperti 25 assi in sette famiglie e 19 criteri Owner. Rimangono da verificare la copertura variabile con CFA, il rumore già correlato in ingresso, le prove native e la consegna integrale del file di conoscenza.

Per rigenerare il rendiconto e l'addendum, eseguire `python -I -S -B consolida-v288.py fonti.json fonti NUOVA_DIRECTORY`. L'archivio contiene le sette fonti complete. Due esecuzioni hanno generato risultati identici byte per byte.

