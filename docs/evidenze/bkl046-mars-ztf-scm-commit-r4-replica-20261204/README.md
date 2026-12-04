# BKL-046 MARS · Permessi vincolati ai record di una replica R4

Su DSG-Shared il banco ha collegato la conferma finale dei permessi Orion/M20 al lettore dei tre record del coordinatore. Ha eseguito il codice installato del coordinatore in una directory isolata, usando un processo testimone distinto, una pipe Win32 e chiavi temporanee protette con DPAPI CurrentUser. Il lettore ha verificato la prenotazione, le impronte e gli handle del custode e del processo originale.

Nel caso nominale il testimone ha consumato i due permessi. R4 ha scritto la ricevuta di rilascio dopo aver osservato l'uscita a zero del testimone. Nelle altre due prove il banco ha alterato il record di acquisizione nella replica dopo l'ACK, una volta per il permesso di avvio e una volta per quello di chiusura. In entrambi i casi la nuova lettura ha respinto l'impronta e impedito il consumo del permesso corrente. Entrambe le prenotazioni sono rimaste trattenute senza ricevuta di rilascio.

Una seconda esecuzione da sorgenti riassemblati ha riprodotto i risultati. Il collaudo ha usato il registro e gli handle reali della replica con inventario PixInsight simulato. Il servizio Windows installato e il registro canonico sono rimasti intatti. Restano da qualificare il token SCM e il launcher operativo prima della richiesta di ammissione canonica.
