# BKL-046 · NGC 1850 · Geometria del recupero CTE sui RAW

Per le tre pose del 2010 è verificata una collocazione identica nel chip UVIS2 di un RAW bias a pieno formato. Le coordinate FITS, inclusive e a base uno, sono **X 1045–2068, Y 1028–2051**. La traslazione usa LTM/LTV letti nei FITS effettivi. Le colonne 1045–2068 rimangono nel segmento C definito da OSCNTAB, prima dell'overscan centrale. Il riferimento CRDS di bias e i due RAW bias condividono la geometria a pieno formato.

La procedura storica STAN 18 per subarray senza overscan descrive l'inserimento in un RAW bias completo. STScI la segnala come datata. Nei RAW GO-11923 l'header riporta APERTURE=UVIS2 e PROPAPER vuoto. La posizione del riquadro è stata quindi derivata dal WCS fisico dei file stessi. In particolare, la prima coordinata X effettiva è 1045, quattro pixel prima del primo intervallo numerico del caso 1024 × 1024 tabulato nello STAN. Il test esclude l'uso diretto di quel valore per questi FITS.

La query MAST di giugno–luglio 2010 ha restituito 68 righe di calibrazione. I due RAW bias singoli più recenti nella selezione hanno amplificatori ABCD, gain 1,5, esposizione nulla e la stessa OSCNTAB del RAW scientifico. Il primo risale a circa 30 ore prima delle pose. Gli altri record dell'archivio includono associazioni.

Per ciascuna delle tre pose e ciascuno dei due bias, il test inserisce in memoria e rilegge esattamente **1.048.576 pixel**. Tutti i pixel esterni al riquadro, compreso l'overscan, rimangono identici. Due esecuzioni danno lo stesso JSON. Gli originali MAST e CRDS sono archiviati su H con SHA-256. Il replay non scrive un FITS ibrido e non esegue CTE.

Per arrivare a una misura quantitativa occorrono ancora una calibrazione coerente del segnale RAW tra lettura a singolo amplificatore e bias ABCD, l'isolamento dell'effetto del bias esterno e una verifica indipendente della ricetta di ricalibrazione. La geometria dimostra che l'incastro è possibile. Nessun criterio scientifico chiuso.

[Procedura storica STAN 18](https://www.stsci.edu/contents/news/wfc3-stans/wfc3-stan-issue-18-july-2014.html#h3-CK-ef280404-ae21-4673-9801-573f70e82f50) · [Dati e calibrazioni MAST](https://archive.stsci.edu/missions-and-data/hst)
