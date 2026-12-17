# Ingressi dei master flat DECam e trasferimento tra notti

La sezione HISTORY di ciascun master S12 elenca 11 ingressi. I nomi delle 33 esposizioni sono stati riconciliati con i file grezzi pubblici del catalogo. I tre insiemi sono disgiunti. I sei dome flat campionati in v521 fanno tutti parte del master della rispettiva notte. La vicinanza del loro risultato al master in v528 descrive quindi una relazione con ingressi condivisi.

Il nuovo controllo conserva lo stimatore e i fit v528. Per ogni posa aggiunge due predittori, ottenuti dai dome flat delle altre due notti. Gli identificativi di questi grezzi non compaiono fra gli ingressi del master effettivamente citato da InstCal per quella posa.

Nella fascia 16–64 pixel, tutte le 24 valutazioni con dome flat esterni al master migliorano sia il modello costante sia il controllo con il dome ruotato. Il loro P95 è 3,24–4,18% e dista al massimo 0,044 punti percentuali dal P95 del master citato. Le 24 valutazioni riusano tre notti, sei pose e due fit per posa. L'indipendenza qui riguarda l'appartenenza dei grezzi al master. Il rivelatore, il filtro e i passi della pipeline restano condivisi. Restano aperti il bordo più esterno, il contributo causale delle singole calibrazioni e la prova nativa con PixInsight.

Il riscontro sugli ingressi e il controllo tra notti risultano entrambi riproducibili byte per byte.
