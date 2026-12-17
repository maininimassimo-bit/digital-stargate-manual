# BKL-046 · Ingressi per il confronto fotometrico nativo

Il manifest vincola 14 visite ZTF e 28 file FITS immagine/maschera di Orione e M20, due cataloghi e gli elenchi delle stelle per le partizioni a semipiani e intercalate. Per Orione usa 79 stelle e due coppie, per M20 30 stelle e cinque coppie. I file FITS occupano 559.543.680 byte dopo decompressione. Le impronte distinguono il file archivistico dai byte FITS da fornire al lettore. Le impronte vengono ricostruite leggendo integralmente le fonti archiviate. Il caso con promozione alterata è stato respinto.

La verifica usa python -I -S -B fissa-ingressi.py <radice-fonti> manifest.json --verify. La radice contiene le directory degli archivi scientifici già disponibili. Questo ZIP contiene il manifest e il verificatore; le fonti FITS rimangono nei rispettivi archivi. I riferimenti sono relativi alla radice degli archivi scientifici.

Il manifest riguarda gli ingressi. Restano da fissare modelli PSF, parametri del processo nativo, schema di output e soglie motivate, poi da revisionare il descrittore dedicato. L'ammissione R4 riguarda l'eventuale avvio e rimane da richiedere.