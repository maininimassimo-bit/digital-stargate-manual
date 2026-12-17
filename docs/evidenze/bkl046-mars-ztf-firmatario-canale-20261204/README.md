# BKL-046 MARS · Firmatario Orion/M20 e custodia DPAPI

La candidata verifica il consenso e la conferma terminale M20 prima di firmare il permesso di chiusura. Rilegge le stesse impronte immediatamente prima e dopo la firma. Se la trascrizione cambia durante DPAPI, la firma non viene consegnata e il tentativo resta consumato. Emittente e verificatore usano la stessa verifica di trust, firme, soggetto e iscrizione.

Due esecuzioni su DSG-Shared hanno riprodotto nove esiti. La firma usa davvero DPAPI CurrentUser e una chiave Ed25519 temporanea sotto il token interattivo. Le osservazioni di avvio e chiusura sono fixture. Il token del servizio non è stato usato per il collaudo.

Il servizio installato DSGMarsPjsrIssuer risulta fermo e ad avvio manuale. Il suo carico verificato inizializza una chiave di bootstrap e termina. Serve un carico operativo revisionato che riceva la trascrizione del padre, applichi questi controlli ed emetta permessi sotto il token del servizio. Nessuna modifica SCM, ammissione canonica o esecuzione PixInsight.