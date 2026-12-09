# BKL-046 MARS · Scambio PJSR dei riscontri Orion

Il lato JavaScript del produttore usa la stessa connessione per chiedere il riscontro SPFC, trasmettere la risposta, verificarne la conferma di pubblicazione e ricevere l'autorizzazione del padre per lo stadio successivo. Ogni scambio è vincolato a operazione, prenotazione, richiesta, sessione, braccio, invocazione e impronte. Il padre richiede un riscontro SPFC per il braccio corrente prima di ricevere la risposta finale e continua a verificare il PID associato alla pipe da Windows.

Su DSG-Shared, un client Qt ha trasmesso i byte prodotti dal codice JavaScript sulla pipe Win32. Il padre ha completato tre stadi e otto conferme. Il collaudo ha anche respinto un riscontro SPFC riferito all'altro braccio, la perdita di ammissione simulata, una conferma di pubblicazione alterata e una conferma di passaggio scaduta.

Il collaudo ha simulato l'ammissione e il controllore degli artefatti. La custodia NTFS è stata collaudata a parte e va collegata a questo server nel launcher candidato. Restano da qualificare il lettore PJSR e l'intero percorso con PixInsight dopo l'ammissione R4. [Custodia NTFS degli artefatti](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/8c111164c8793d57d5b7619fd7b863fdc5045886)
