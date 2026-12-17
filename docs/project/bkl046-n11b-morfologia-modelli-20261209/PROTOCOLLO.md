# BKL‑046 · Confronto di intensità, spostamento e sfocatura in N11B

Il test usa l'incremento nominale corretto visita 02 meno visita 01 nelle due coppie FLC da 348 e 465 s. Il fit apprende dai tre quadranti di una durata e valuta il quadrante escluso sull'altra durata. Il centro scientifico viene valutato a parte, con fit sull'intero reticolo della durata di addestramento.

Per ciascuna tessera DeMCELS con continuo sottratto, senza sfocatura aggiunta e con 1″ FWHM aggiunto, si rilegge l'intensità alla posizione nominale e a ±0,5″ lungo est e nord. Le differenze finite centrate forniscono i due gradienti e il laplaciano. I modelli predefiniti sono piano, piano più intensità, piano più gradienti, piano più laplaciano, piano più gradienti e laplaciano, piano più tutti i termini. Il modello lineare con i gradienti approssima una piccola traslazione. Il laplaciano approssima una piccola variazione isotropa di varianza della PSF.

Le due bande si valutano separatamente. Si riportano ogni errore di previsione, il caso al centro e i coefficienti; i gradienti non vengono convertiti in astrometria né il laplaciano in una stima della PSF. Il test limita la famiglia di spiegazioni su queste mappe. Le approssimazioni sono locali e i modelli usano una passabanda DeMCELS diversa da quella ACS.
