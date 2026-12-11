# BKL-046 MARS · Replica integrata del padre differenziale Orion

Il padre candidato lega il piano congelato alla sessione e coordina la verifica SPFC, la custodia degli artefatti, la pubblicazione su NTFS e la conferma sulla pipe del processo originale. Conserva gli handle dei file finché il chiamante verifica l'uscita del processo. Il controllo sulle coordinate WCS tratta le rappresentazioni JSON numeriche equivalenti come `0` e `0.0` allo stesso modo e continua a respingere un valore diverso o di tipo booleano.

Su DSG-Shared, la replica ha usato i tre FITS congelati e un processo Qt distinto. Il codice JavaScript del produttore ha composto i messaggi, il padre ha verificato i pixel e la WCS, pubblicato tre risposte e inviato otto conferme. Dodici artefatti sono rimasti sotto i lock Windows fino all'uscita effettiva del processo Qt, verificata sullo stesso handle. Il rilascio anticipato è stato respinto.

PixInsight è rimasto chiuso. L'ammissione e la produzione degli XISF erano simulate. La candidata resta da integrare col mandato di lancio, sottoporre a revisione e qualificare in PixInsight. [Piano differenziale](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b3027d6a55634af71e24f41562f85ca45d97b699)
