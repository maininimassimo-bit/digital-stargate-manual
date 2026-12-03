# BKL-046 · Copertura geometrica MARS DR2 in cinque bande

Il controllo rilegge il catalogo s08 e i due FITS pilota con le impronte già fissate. Riproduce il risultato sul reticolo rosso originale e proietta un nuovo reticolo di 129 × 129 punti, inclusi i bordi, nelle 363 tessere TAN di B, G, Hα, O III e R.

Per IC 1805 tutti i 16.641 punti campionati ricadono nell’intersezione delle cinque bande. B, G, Hα e R hanno quattro tessere che coprono da sole tutto il reticolo. O III ne ha tre e una quarta che copre una parte. Nel punto campionato più sfavorevole, la migliore tessera disponibile mantiene almeno 1.616 pixel di margine interno in ciascuna banda.

Per M20 nessun punto campionato risulta coperto in alcuna delle cinque bande di questo file. È una misura geometrica sui metadati lineari del file s08. Restano da verificare la selezione delle tessere, la copertura effettiva dei pixel e la risposta MGC in PixInsight. Il controllo non decodifica i pixel del catalogo, non avvia PixInsight e non richiede l’ammissione R4.

Per riprodurre usare verifica.py con il verificatore geometrico precedente, il catalogo s08, il percorso delle dipendenze Python e un percorso di output assente. I due FITS pilota sono quelli già fissati nel verificatore precedente.
