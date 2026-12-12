# R4 · Passaggio da MARS BKL-046 a BKL-051 in replica

Il manifesto installato corrisponde ai byte di coordinator.py e original-parent-adapter.cjs. Entrambi coincidono con i membri dello ZIP identificato da CURRENT.json e dalle revisioni ARB e RQ. L’impronta del pacchetto di revisione è distinta dall’impronta dei singoli file.

Su due directory locali separate di DSG-Shared, il codice R4 verificato è stato collaudato con copie dei record MARS e dell’esito amministrativo del precedente laboratorio Qt.

- Con la prenotazione trattenuta, R4 respinge BKL-051 prima dell’inventario dei processi.
- Con la disposizione amministrativa di laboratorio, un processo PixInsight presente nell’inventario simulato continua a impedire l’acquisizione.
- Con disposizione e inventario simulato vuoto, R4 crea una nuova prenotazione BKL-051 e respinge un’acquisizione concorrente. Il nuovo rilascio appartiene alla sola replica. La prenotazione storica conserva i tre record e resta priva di una ricevuta ordinaria di rilascio.

I due rapporti coincidono byte per byte. L’ispezione canonica dell’ingresso MARS ha restituito MARS_LEASE_ELEVATED_VM_REQUIRED con il token corrente. La rilettura in sola lettura ha confermato i tre record canonici invariati e l’assenza di ricevuta di rilascio, ancora e journal. Per la prova reale servono il soggetto operativo esatto, le ricevute e i mandati di recupero, la constatazione dell’uscita dell’istanza originale e la riconciliazione sotto blocco. Il collaudo non ha richiesto un’ammissione e non ha inviato input a PixInsight.

[Riscontro verificato](riscontro.json) · [Verificatore](verifica.py)