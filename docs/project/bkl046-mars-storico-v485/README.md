# Verifica degli eventi MARS prima del riavvio

Su DSG-Shared, nell'intervallo dalle 06:50:35 alle 08:04:24 UTC del 2 dicembre 2026, il registro System contiene due eventi pertinenti al servizio MARS. L'evento 7045 documenta la registrazione. L'evento 7040 documenta un cambio del tipo di avvio. La ricerca nel registro Security non ha restituito eventi per gli ID interrogati e il canale Sysmon era assente.

La catena revisionata pubblica e rilegge il marker protetto prima della chiamata a SCM. L'ispezione v484 ha rilevato l'assenza del marker, del terminale e del risultato. Questo circoscrive l'evidenza al percorso protetto e allo stato osservato. Rimane possibile un avvio privilegiato fuori dal launcher senza evidenza nei canali consultati.

La decisione da sottoporre a revisione è se qualificare un nuovo tentativo con una nuova identità, preservando la vecchia e indicando esplicitamente l'incertezza storica. L'esecuzione deve richiedere un nuovo vincolo sul boot e sullo stato SCM, un marker univoco durevole prima della chiamata, una verifica esclusiva della prenotazione R4 e un esito verificabile. L'osservazione storica non autorizza quel tentativo.

La prenotazione BKL-046 è rimasta trattenuta durante l'indagine. Nessun avvio SCM o PixInsight.

SHA-256 della ricevuta: 834db82e4af6435e4903ddb6f39a29a213d13ca06a70fb275ca46dcdcf44947e