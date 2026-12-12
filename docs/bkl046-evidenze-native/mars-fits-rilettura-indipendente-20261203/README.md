# BKL-046 · Rilettura del testimone FITS riscritto

Astropy ha scritto un nuovo FITS con gli stessi 187 valori float32, le stesse coordinate celesti e checksum ricalcolati. Il verificatore già previsto per MARS ha accettato il prodotto con SHA-256 diverso dall'ingresso. Ha respinto quattro alterazioni isolate. Checksum mancanti, impronta di ricevuta errata, uno spostamento WCS di 0,0001 pixel e un singolo campione alterato di un ULP float32. Le ultime due varianti conservavano checksum FITS validi.

Per ripetere il controllo passare a collauda.py la directory del runtime Astropy, il verificatore verifica.py già fissato nel fascicolo e la directory contenente testimone.fits. Il controllo usa una directory temporanea locale e verifica che l'originale resti identico.

L'esportatore PixInsight dovrà produrre CHECKSUM e DATASUM validi. Il controllo offline dimostra che la soglia è applicata sul prodotto, mentre rimane da misurare il comportamento del writer nativo dopo ammissione R4.
