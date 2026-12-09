# BKL-046 MARS/ZTF v9 e il nuovo coordinatore R4

Il launcher di orientamento BKL-046 legge e confronta le impronte di CURRENT, MANIFEST-R4, coordinator.py e original-parent-adapter. La funzione effettiva di verifica ha confermato i quattro file attualmente installati in sola lettura. Tutti e quattro cambiano nel pacchetto comune candidato. Il soggetto MARS/ZTF v9 attuale fissa inoltre l'impronta del manifest storico.

Il parser effettivo del nuovo guardiano respinge il comando storico prima di consultare il Registro di sistema, perché manca --registry-current-sha256. Con l'impronta fornita nel banco, la richiesta BKL-046 di orientamento raggiunge il testimone di ammissione senza la modalità di custodia archivio BKL-051. L'aggiunta delle opzioni archivio BKL-051 viene respinta prima di raggiungere quel testimone. La prova sostituisce solo il lettore della configurazione e la chiamata di ammissione con testimoni in memoria. Sulla VM la configurazione RegistryIdentity è ancora assente.

La migrazione del client richiede un nuovo soggetto che leghi i byte definitivi del coordinatore e il comando di orientamento al CURRENT firmato. Le firme del soggetto precedente non sono trasferibili a quello nuovo. I FITS congelati e il binario PixInsight non sono stati modificati. Nessuna ammissione è stata richiesta.
