# BKL-046 MARS · Produttore candidato per i tre ingressi Orion

Il produttore riusa le funzioni SPFC e MGC della candidata DECam. Controlla l'ingresso di ciascun braccio, la richiesta, l'ammissione e l'identità del prodotto sotto custodia. La risposta lega le impronte del prodotto calibrato, della console e degli altri artefatti all'invocazione attesa. Il braccio successivo può partire solo dopo la conferma autenticata del padre sulla risposta precedente e la rilettura di un modello valida per quel braccio.

Su DSG-Shared, Node ha generato i byte dei tre messaggi usando il codice del produttore. Un testimone Qt ha trasmesso quegli stessi byte sulla pipe Windows e il lettore Python del padre li ha verificati tutti, vincolati allo stesso PID. Nove casi negativi del produttore hanno coperto, fra gli altri, una prova SPFC scambiata, un modello riletto fuori sequenza, una conferma alterata e una pubblicazione incerta.

I callback nativi e l'ammissione erano simulati. Il codice non ha un punto d'avvio autonomo. Restano da collegare le operazioni Windows di pubblicazione e conferma al piano definitivo e da qualificare il codice PJSR nella build di PixInsight ammessa. [Trasporto del padre](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/d2433ee02aa22c19f9a1c9e19021fef05a0cd021)
