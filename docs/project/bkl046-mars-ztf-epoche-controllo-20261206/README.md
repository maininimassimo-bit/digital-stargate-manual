# Epoche di controllo ZTF per Orion e M20

Sono state cercate pose r dello stesso campo, CCD 08 e quadrante 1 entro ±45 giorni dalle due immagini di riferimento. La selezione richiede 30 s, INFOBITS di catalogo pari a zero, seeing entro 0,45″ e massa d'aria entro 0,15 dal riferimento. È stata scelta una notte precedente e due successive, a distanza minima, senza riusare la stessa notte. I risultati contano 28 righe per Orion e 279 per M20.

Per le sei pose IRSA ha fornito l'immagine scientifica e la maschera. La proiezione delle coordinate di riferimento ricade all'interno dei dodici FITS. Si usano ritagli da 2400″ per Orion e 1000″ per M20. Per il primo controllo M20 il download integrale e il ritaglio da 2400″ hanno restituito HTTP 503. Il ritaglio più piccolo è stato recuperato per tutte e tre le epoche M20, conservando lo stesso supporto nominale per il confronto.

L'esposizione M20 di riferimento del piano riporta INFOBITS 0 nel FITS e 67108864 nel catalogo corrente. La documentazione IRSA associa il bit 26 a una verifica dello zero fotometrico del quadrante su finestra mobile di dieci giorni. Il rilievo riguarda la qualità fotometrica. L'esposizione resta il controllo negativo di copertura del piano, mentre le tre pose aggiuntive sono controlli separati. La ripetibilità empirica di fondo e flusso deve ancora essere misurata.

I CSV, le query e le impronte delle coppie immagine/maschera permettono di ripetere l'acquisizione. Due riletture locali hanno prodotto gli stessi byte. Nessuna ammissione R4 o esecuzione PixInsight.

    python -B acquisisci.py RADICE_ARCHIVIO DIRECTORY_EPOCHE nuovo-riscontro.json acquire

- [Metadati e prodotti ZTF IRSA](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
- [Nota IRSA sul flag di qualità aggiuntivo](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/dr13/src/dr13.html)
