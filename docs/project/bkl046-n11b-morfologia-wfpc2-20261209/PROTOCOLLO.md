# BKL‑046 · Riferimento morfologico indipendente WFPC2 F656N

Si campionano le due pose WFPC2 della visita 6698 sullo stesso reticolo delle differenze ACS, usando WF3 e celle con DQ zero, errore positivo e valori finiti. La proiezione usa il WCS dei singoli FITS. Si valutano le pose separatamente, senza sfocatura e con 1″ FWHM aggiuntivo. La sfocatura rinormalizza per il peso valido e mantiene i punti con almeno l'80% di tale peso. I punti sono poi intersecati tra le due pose e le due risoluzioni. L'apertura entra con almeno l'80% dei campioni comuni.

Su questa intersezione si confrontano assegnazione spaziale tra pose, correlazione con le differenze ACS, e trasferimento del modello da tre quadranti di una coppia ACS al quarto quadrante sull'altra coppia. Si riporta il confronto piano contro piano più immagine WFPC2 in entrambe le bande ACS. Se un quadrante ha meno di otto aperture, i fit vengono omessi e si pubblica la geometria. Il centro scientifico viene previsto separatamente quando coperto.

WFPC2 e ACS usano passabande, epoche e strumenti differenti. Due pose WFPC2 della stessa visita verificano la ripetibilità del riferimento; costituiscono una sola visita di confronto con ACS. Il modello non calibra i flussi assoluti né assegna una causa allo scarto.
