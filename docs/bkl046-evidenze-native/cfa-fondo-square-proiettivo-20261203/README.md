# BKL-046 · Controllo sintetico CFA con fondo spaziale e geometria proiettiva Square

Il protocollo riguarda DIFFUSE_BACKGROUND/2 e riusa l’oracolo geometrico proiettivo già congelato. Calcola in aritmetica razionale le intersezioni Square tra pixel di ingresso e 25 pixel di uscita a scala 2, per quattro pose e quattro disposizioni Bayer. Ogni colore usa soltanto i campioni CFA corrispondenti. Sono state verificate esattamente le 100 partizioni d’area prima della separazione CFA.

Il riferimento è la stessa combinazione senza fondo additivo. Con uguale supporto, sottrarre il fondo noto prima della combinazione recupera esattamente il riferimento. Sottrarre il modello valutato al centro del pixel di uscita lascia scarti massimi tra 0,00104 e 0,00397 in unità di campione, secondo colore e pattern. La varianza della somma di apertura, propagando anche i termini fuori diagonale dovuti al riuso dei campioni raw, vale 4,47–4,89 volte la stima che usa solo le varianze dei pixel di uscita.

I quattro pattern riusano la stessa geometria sintetica e le stesse leggi di fondo e di rumore. Il risultato riguarda modelli forniti, kernel Square e varianza prescritta. Restano aperti la stima del fondo da dati reali, il rumore empirico, il confronto Variable15 e il riscontro nativo. Il rapporto è stato rigenerato e verificato byte per byte.

Per riprodurre usare verifica.py con la cartella dell’oracolo archiviato, protocollo.json e un nuovo output. Lo script verifica le impronte del programma e del protocollo geometrico precedenti. Nessuna prova PixInsight è stata eseguita.
