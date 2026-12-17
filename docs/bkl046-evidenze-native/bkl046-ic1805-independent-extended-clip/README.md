# BKL-046 — Riparazione IC 1805 con una guida da un’altra visita

La prova usa le esposizioni r IGAPS r373929 e r1027138 dello stesso puntamento, acquisite nel 2003 e nel 2013. Si verificano SCI, mappe di confidenza, identità CCD e impronte. Le due esposizioni sono proiettate sulla griglia WCS del mosaico diagnostico. Ogni interpolazione richiede quattro campioni validi, confidenza almeno 80 e codice sotto l’80% del livello di saturazione indicato nell’header. I prodotti riprendono il contrasto su scala estesa tramite mediane 4 × 4 su almeno 12 campioni comuni.

Il banco seleziona otto dei 23 riquadri qualificati lungo l’intervallo di contrasto. Ciascuna esposizione è impiegata a turno come riferimento prima del troncamento e come guida separata. Il guadagno e l’offset sono stimati fuori dalla maschera troncata. Si mantengono due soglie di troncamento e tre spostamenti aggiuntivi della guida.

Senza spostamento aggiuntivo, l’RMS mediano del gradiente al bordo normalizzato è 0,345 per l’immagine troncata, 0,768 per la sostituzione rigida e 0,538 per il raccordo. L’RMS mediano sui campioni troncati è rispettivamente 0,398, 0,781 e 0,586. Questo test non riproduce il miglioramento ottenuto con la guida derivata dallo stesso mosaico. Il confronto non isola PSF, epoca, errore residuo di registrazione e calibrazione.

Le esposizioni sono distinte e condividono il campo. Il troncamento è artificiale. Il banco non misura flussi assoluti, saturazione fisica o soglie operative. L’accettazione scientifica e la prova PixInsight restano aperte per SATURATION_BLEND/4.

Riproduzione. Eseguire independent-clip.py passando lo ZIP del mosaico diagnostico v2, la directory con NumPy 2.3.5 e Astropy 7.2.0, la directory dei FITS IGAPS e quella delle mappe di confidenza.
