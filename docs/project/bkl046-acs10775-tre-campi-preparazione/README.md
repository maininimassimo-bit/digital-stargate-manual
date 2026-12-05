# BKL-046 — ACS 10775, replica CALACS delle pose brevi di tre campi

Il pacchetto prepara sei pose brevi ACS/WFC F606W, due per campo. NGC4833 usa pose da 10 s, NGC6496 da 30 s e NGC5139 da 4 s. Il manifest registra URL, dimensione e SHA-256 di sei RAW, sei FLT di archivio e 25 riferimenti CRDS. La verifica ha riletto struttura FITS, identità delle pose e riferimenti dichiarati dai sei FLT.

Il seed contiene sei copie RAW con la sola scheda FITS PCTECORR impostata a OMIT, gli esatti riferimenti di archivio e il runtime CALACS offline. Gli SHA-256 delle copie e gli offset delle schede sono in varianti.json. Il seed è lungo 3779868672 byte e ha SHA-256 4f7910f19240bcd14fd09f7b97f6176d51278e37824f92718a0b849d07fbc8f9.

Al momento della custodia CALACS non è stato eseguito sui tre campi. Il verificatore confronterà SCI, ERR e DQ per chip sui risultati della replica e sui FLT di archivio. La valutazione fotometrica richiederà una prova separata.
