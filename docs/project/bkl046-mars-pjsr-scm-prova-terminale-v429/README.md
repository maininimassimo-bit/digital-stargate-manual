# BKL-046 — Evidenza terminale della sonda del servizio MARS

Il componente v429 collega l'intento di avvio v418, il risultato verificato da v390 e l'osservazione live indipendente v421. Fissa le impronte del risultato e dell'intento, il BootId e l'identità di processo. Confronta gli orari Win32 di creazione e modifica del risultato con la creazione del processo e l'osservazione dell'arresto. L'hash della ricevuta è il valore che l'adattatore dovrà confrontare prima di disabilitare la sonda.

Su DSG-Shared un caso positivo simulato ha prodotto una ricevuta ripetibile. Dieci casi negativi sono stati respinti, inclusi tentativo da un altro boot, assenza della prova live, risultato vecchio o alterato, scrittura tardiva e uscita con errore. Rimane il collegamento al chiamante amministrativo protetto, che deve raccogliere osservazione e rilettura reali, verificare le DACL e conservare la ricevuta con creazione esclusiva. Il componente da solo non autentica i dati ricevuti dal chiamante.

Il servizio MARS non è stato avviato. Prenotazione e gate R4 invariati. Nessun avvio PixInsight né esito scientifico.

