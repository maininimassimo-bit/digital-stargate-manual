# BKL-046 · Compatibilità geometrica DECam con il limite di campo MGC

Il lato corto del CCD di Orion misura 0,14906°. Nelle due tessere R che coprono tutti i punti, il lato corto di riferimento risulta circa 28,16–28,21°. Lo script AstrometricRegistrationEngine installato calcola la dimensione del campo dal lato corto e dalla risoluzione. Riproducendo questo criterio con i due valori della scala WCS, il rapporto tessera intera su campo di Orion è 188,93–189,24. L'intervallo ammesso dallo script, inclusa la tolleranza, termina a 63,16. Il margine dai bordi è almeno 717 pixel di tessera, oltre i 16 richiesti. Il limite di campo, quindi, è un rischio distinto dalla copertura e dal margine.

La misura usa le tessere intere. Non stabilisce se MGC selezioni o ritagli una regione più piccola in modalità catalogo. Con queste evidenze il CCD singolo di Orion resta un controllo di preflight per copertura geometrica. Il suo impiego come controllo positivo nativo richiede caratterizzazione o un ingresso più ampio. M20 conserva zero punti coperti.

I campi TAN ipotetici con lato corto 0,50°, 0,75°, 1° e 2° mantengono il contrasto. Tutti i 1.089 punti di Orion sono osservabili nel modello geometrico con rapporto e margine conformi per due tessere R. Nessun punto M20 cade nelle tessere. Questi campi sono griglie di coordinate prive di pixel. Il prossimo candidato fisico deve coprire almeno 0,50° sul lato corto in entrambi i campi, con stessa banda e tecnica di composizione, maschere di supporto e provenienza indipendente. Il nuovo materiale dovrà essere vincolato in un descrittore dedicato.

Riproduzione su DSG-Shared con python -I -S -B misura.py DIPENDENZE CARTELLA_ARCHIVI FASCICOLO_VERIFICA_CATALOGO ASTROMETRIC_REGISTRATION_JS NUOVO_JSON. L'analisi usa la metadata XML con impronta congelata, senza decodificare i pixel del catalogo. Nessuna esecuzione nativa o chiusura scientifica.

Evidenza conservata nello storage di progetto come `BKL046-MARS-DECam-limiti-campo-v1.zip`. SHA-256 `c18b3f8e6078d7f28672817c2e018a6d07df2aca5a781d1b295b5df3a70f5bbc`.
