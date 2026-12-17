# BKL-046 · Custodia CFA con il coordinatore R4 in replica

Il collaudo ha usato una copia byte per byte del coordinatore installato. Il comando esegue il codice con due registri temporanei nuovi e usa l'inventario Windows effettivo. R4 ha emesso due prenotazioni per l'operazione CFA di copertura e ha associato a ciascuna un processo Python creato dopo l'acquisizione.

Con uscita zero R4 ha emesso una ricevuta di rilascio e ha rimosso la prenotazione attiva. Con uscita 37 ha trattenuto il record attivo e non ha emesso ricevuta di rilascio. Nei due casi i record di acquisizione e del processo originale sono rimasti identici alla prima lettura. Il secondo rapporto include i byte originali in Base64, con le impronte ricalcolate dopo l'esecuzione.

Per riprodurre, passare al verificatore il coordinatore con l'impronta fissata e un nuovo percorso di rapporto. Il collaudo ha usato R4 in replica. Il registro di produzione e PixInsight sono rimasti fuori dalla prova.
