# BKL-046 — Astensione sulla coppia NGC5128 v408

Sono stati acquisiti e archiviati i quattro estratti InstCal originali di v407, due SCI e due DQ. Gli SHA-256, le identità delle pose e le estensioni FITS sono registrati nel riscontro. Le coppie interne SCI/DQ concordano in g e in r. La griglia WCS del bordo interno verifica l'intersezione dei riquadri per N4, N12, S4 e S12.

Il risultato è NO_COMMON_WCS_BOX su tutti e quattro i CCD. I puntamenti sono separati di circa 0,67 gradi. Ogni riquadro di intersezione è vuoto in entrambe le coordinate. La selezione v407 fissava la coppia in base a programma, data, tempo di posa e separazione temporale. L'esito mostra che occorre includere la sovrapposizione WCS nella selezione prospettica del prossimo controllo.

Il programma iniziale si fermava all'asserzione del client di catalogo su un riquadro vuoto. La versione archiviata registra esplicitamente l'astensione e conserva i limiti disgiunti, senza interrogare SkyMapper su quelle aree. Nessuna stella misurata e nessun confronto RMS. La replica dagli stessi FITS è identica byte per byte. Zero chiusure scientifiche.
