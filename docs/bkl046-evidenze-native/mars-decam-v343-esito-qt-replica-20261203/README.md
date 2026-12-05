# BKL-046 · Riscontro d’uscita MARS v343 con testimone Qt

Una finestra Qt reale su DSG-Shared è stata identificata, acquisita e chiusa una sola volta. Il supervisore ha osservato la sua uscita a zero dallo stesso handle. Il custode R4 ha rilasciato la prenotazione del registro di replica dopo l’uscita del parent. Node ha riletto la cattura e la ricevuta e ha accettato la prova per l’impronta del descrittore v343.

Il verificatore ha respinto sette alterazioni di PID, tempo di creazione, prova sullo stesso handle, codice o tempo di uscita, descrittore e cattura. L’impronta del record attivo canonico è rimasta uguale. La ricevuta Gaia e il permesso di chiusura sono simulati. La prova attesta il testimone e il registro di replica.

I materiali della prova, inclusi cattura e ricevute, sono conservati su H e O. Per riprodurre, copiare guardian.py e r4-fixture.py della precedente qualifica Qt in una nuova directory su O, indicarla in DSG_MARS_WITNESS_FIXTURE_ROOT e avviare testimone.py. Copiare witness-summary.json nella sottodirectory creata dal test e lanciare collauda.cjs con il percorso della candidata e quello di tale sottodirectory. [Parent e R4 su replica](../mars-decam-v343-r4-replica-20261203/README.md)
