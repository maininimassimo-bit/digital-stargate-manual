# BKL-046 · Identità delle tessere MARS per il confronto DECam

Per Orione, in ciascuna delle cinque bande, le stesse due tessere intersecano il reticolo in tutti i 25 scenari fino a cinque arcminuti. Ogni tessera copre singolarmente tutti i 1.089 punti campionati. Per M20, nessuna tessera interseca il reticolo nei medesimi scenari. Il risultato riproduce integralmente i conteggi, i margini e le perdite del controllo di ridondanza precedente.

Il JSON conserva gli UUID e il numero di punti coperti per tessera, banda e scenario. È un riferimento per interpretare eventuali identificativi diagnostici riportati dall'elaborazione nativa. Bordi proiettati, selezione operativa, maschere dei pixel e disponibilità del modello fotometrico sono verifiche distinte. Gli UUID sono quelli del catalogo s08 e non fissano una scelta obbligatoria di MGC.

Eseguire verifica.py con Python 3.12 passando una directory di uscita esistente senza riscontro.json, la radice dell'archivio fisico e la directory con Astropy e NumPy. Lo script verifica le impronte del catalogo, dei FITS e dei riferimenti.