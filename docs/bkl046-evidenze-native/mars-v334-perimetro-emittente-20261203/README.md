# BKL-046 · Autorità di firma per il recupero MARS v334

La firma archiviata di Stream34 v15 è valida per il proprio launcher. Il servizio v15 fissa soggetto e ambito nel codice e genera una chiave di iscrizione per esecuzione. La chiave pubblica risulta distinta da quella del recupero MARS v334.

Il verificatore v334 originale accetta la disposizione MARS al suo istante di emissione e la respinge alla data della verifica per scadenza. Fornendo una finestra temporale valida per isolare i controlli, il verificatore respinge il corpo Stream34 per ambito e la firma Stream34 sul corpo MARS per firma. La configurazione riletta di DSGMarsPjsrIssuer coincide con il piano di bootstrap PJSR v506. Quel servizio è fermo al momento del riscontro.

Per applicare la procedura v334 serve una nuova emissione per lo stesso soggetto revisionato, con un emittente attestato per la disposizione MARS, seguita dalla verifica di installazione protetta. Questo riscontro lascia invariati il registro e la prenotazione.
