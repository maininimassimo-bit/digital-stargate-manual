# BKL-046 · Previsione della varianza tra regioni e tra epoche

Questo controllo di NOISE_FLUX/3 usa le 248 regioni già misurate nelle due coppie di esposizioni IGAPS di IC 1805. Verifica entrambe le impronte del passaggio precedente. Esclude dall'addestramento la fascia di 512 pixel da predire e le due fasce confinanti, anche quando apprende dall'altra epoca. Le fasce sono definite nella coordinata y del CCD di riferimento. Il trasferimento tra epoche riguarda lo stesso campo celeste.

Il modello stima dalle sole regioni di addestramento sia il livello marginale sia la covarianza. Confronta tre stime per la varianza della differenza: mediana della varianza marginale media, la stessa mediana corretta per la covarianza normalizzata, e mediana diretta della varianza delle differenze. Il rapporto dettagliato conserva le fasce utilizzate e le misure trattenute.

| Epoca da predire | Modello addestrato su | Riquadri | Errore mediano 7×7 senza covarianza / con covarianza / differenza diretta |
| --- | --- | ---: | --- |
| 2003 | Stessa epoca, CCD aggregati | 30 | 36% / 17% / 17% |
| 2013 | Stessa epoca, CCD aggregati | 218 | 60% / 15% / 14% |
| 2003 | Altra epoca, CCD aggregati | 30 | 60% / 75% / 75% |
| 2013 | Altra epoca, CCD aggregati | 218 | 429% / 291% / 294% |

Le stime addestrate sullo stesso CCD confermano il divario tra stima entro epoca e trasferimento, con copertura ridotta dove mancano otto riquadri di addestramento. Un errore maggiore del 100% indica una forte sovrastima. I denominatori sono le varianze osservate nelle regioni di verifica, mai usate per calcolare le tre previsioni.

Il risultato sostiene una calibrazione per epoca sulle coppie osservate. Rimangono da verificare la generalizzazione a campi indipendenti e la riproduzione con l'operatore PixInsight nativo. Il criterio NOISE_FLUX/3 resta aperto.
