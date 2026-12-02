# BKL-046 — Processo ponte CAL-9560 su pipe Windows

Due repliche associano un testimone Windows come processo originale di R4, poi avviano un endpoint Node separato attraverso pipe reali. Con il padre corretto il canale percorre 356 scambi, il ponte esce con codice zero ed è emesso un solo marcatore terminale. L’impronta del rapporto numerico coincide con il collaudo v778. Un PID padre estraneo causa l’uscita 1 prima dello storage e nessun marcatore.

Il testimone emula le API PixInsight. L’endpoint di prova riceve il contesto dal processo di collaudo e non è il punto di ingresso per la produzione. Il registro R4 è isolato. Restano il ticket autenticato, la consegna nella sessione grafica, la revisione del launcher e l’ammissione canonica.
