# BKL-046 MARS/ZTF — piano firmato e terminale nella replica R4

Il risolutore del piano v9 controlla la firma del mandato e richiede l'impronta esatta del descrittore v9 prima di aprire gli ingressi. Il banco verifica il rifiuto di un mandato distinto e correttamente firmato con una chiave Ed25519 di laboratorio. Il rifiuto avviene prima che si acquisisca la custodia degli otto ingressi. La replica usa gli stessi identificatori di richiesta, nonce, descrittore e pipe principale del piano risolto e verifica che prenotazione e sessione coincidano con i record R4 isolati.

La replica usa un processo testimone, input letti da handle Windows reali, artefatti simulati e il registro R4 isolato. I percorsi di output della replica e l'orientamento sono ancora di laboratorio. Restano da collegare e qualificare tutti gli stadi nativi del launcher, incluso il servizio SCM, e da ottenere le revisioni ARB e RQ e l'ammissione R4 per il pacchetto completo.

Lo ZIP contiene l'intera replica. Il commit GitHub pubblica il delta sulla replica descritta dal commit ba4b56cdfa64a1af2511622d644c7f892e8a65cd e i due riscontri riproducibili. Eseguire collauda-piano.py per il banco del risolutore ed esegui-replica.ps1 per il banco integrato su DSG-Shared.
